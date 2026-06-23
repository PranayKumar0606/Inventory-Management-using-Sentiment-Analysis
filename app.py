from flask import Flask, render_template, request, redirect, url_for, jsonify, flash
from models import (
    db, AllFeedback, StoreIssue, StockIssue,
    PriceIssue, QualityIssue, OtherIssue,
    PositiveFeedback, CATEGORY_MODEL_MAP
)
from analyzer import FeedbackAnalyzer
from datetime import datetime
from collections import Counter

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///feedbacks.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'your-secret-key-here'

db.init_app(app)

# Initialize analyzer (loads models — takes ~30s first time)
print("Loading AI models...")
analyzer = FeedbackAnalyzer()
print("Models loaded successfully!")


# Create all tables on startup
with app.app_context():
    db.create_all()
    print("Database tables created!")

def save_to_category_table(category, feedback_id, text, stars, confidence):
    """Insert into the correct category-specific table."""
    ModelClass = CATEGORY_MODEL_MAP.get(category)
    if ModelClass:
        entry = ModelClass(
            feedback_id=feedback_id,
            feedback_text=text,
            star_rating=stars,
            confidence=confidence
        )
        db.session.add(entry)


def save_feedback(text, sentiment, stars, category=None, confidence=None):
    """Save to master table + segregated table."""

    # 1) Save to master table
    master = AllFeedback(
        feedback_text=text,
        sentiment=sentiment,
        star_rating=stars,
        category=category,
        confidence=confidence
    )
    db.session.add(master)
    db.session.flush()  # get master.id before committing

    # 2) Save to category-specific table
    if sentiment == 'Negative' and category:
        save_to_category_table(category, master.id, text, stars, confidence)
    else:
        # Positive / Neutral → positive_feedbacks table
        pos = PositiveFeedback(
            feedback_id=master.id,
            feedback_text=text,
            sentiment=sentiment,
            star_rating=stars
        )
        db.session.add(pos)

    db.session.commit()
    return master

# ── DASHBOARD ──
@app.route('/')
def dashboard():
    total = AllFeedback.query.count()
    negative = AllFeedback.query.filter_by(sentiment='Negative').count()
    positive = AllFeedback.query.filter_by(sentiment='Positive').count()
    neutral = AllFeedback.query.filter_by(sentiment='Neutral').count()

    # Category counts
    category_counts = {
        'Store Issues': StoreIssue.query.count(),
        'Stock Issues': StockIssue.query.count(),
        'Price Issues': PriceIssue.query.count(),
        'Quality Issues': QualityIssue.query.count(),
        'Other Issues': OtherIssue.query.count(),
    }

    # Recent feedbacks
    recent = AllFeedback.query.order_by(
        AllFeedback.submitted_at.desc()
    ).limit(10).all()

    # Average rating
    from sqlalchemy import func
    avg_rating = db.session.query(
        func.avg(AllFeedback.star_rating)
    ).scalar() or 0

    return render_template('dashboard.html',
        total=total,
        negative=negative,
        positive=positive,
        neutral=neutral,
        category_counts=category_counts,
        recent=recent,
        avg_rating=round(avg_rating, 1)
    )


# ── SUBMIT FEEDBACK ──
@app.route('/submit', methods=['GET', 'POST'])
def submit():
    if request.method == 'POST':
        text = request.form.get('feedback_text', '').strip()

        if not text:
            flash('Please enter feedback text.', 'error')
            return redirect(url_for('submit'))

        # Analyze
        sentiment, stars, category, confidence = analyzer.analyze(text)

        # Save to DB
        entry = save_feedback(text, sentiment, stars, category, confidence)

        return render_template('result.html',
            feedback=text,
            sentiment=sentiment,
            stars=stars,
            category=category,
            confidence=confidence,
            entry_id=entry.id
        )

    return render_template('submit.html')



# ── VIEW BY CATEGORY ──
@app.route('/category/<category_name>')
def view_category(category_name):
    category_map = {
        'store_issue':   {'model': StoreIssue,   'title': 'Store Issues'},
        'stock_issue':   {'model': StockIssue,   'title': 'Stock Issues'},
        'price_issue':   {'model': PriceIssue,   'title': 'Price Issues'},
        'quality_issue': {'model': QualityIssue, 'title': 'Quality Issues'},
        'others':        {'model': OtherIssue,   'title': 'Other Issues'},
        'positive':      {'model': PositiveFeedback, 'title': 'Positive Feedbacks'},
    }

    info = category_map.get(category_name)
    if not info:
        flash('Invalid category', 'error')
        return redirect(url_for('dashboard'))

    feedbacks = info['model'].query.order_by(
        info['model'].submitted_at.desc()
    ).all()

    return render_template('category.html',
        title=info['title'],
        category_name=category_name,
        feedbacks=feedbacks,
        count=len(feedbacks)
    )


# ── ALL FEEDBACKS ──
@app.route('/all')
def all_feedbacks():
    page = request.args.get('page', 1, type=int)
    per_page = 20
    pagination = AllFeedback.query.order_by(
        AllFeedback.submitted_at.desc()
    ).paginate(page=page, per_page=per_page, error_out=False)

    return render_template('all_feedbacks.html',
        feedbacks=pagination.items,
        pagination=pagination
    )


# ── API: Dashboard data (for AJAX charts) ──
@app.route('/api/stats')
def api_stats():
    from sqlalchemy import func

    sentiment_data = db.session.query(
        AllFeedback.sentiment,
        func.count(AllFeedback.id)
    ).group_by(AllFeedback.sentiment).all()

    category_data = db.session.query(
        AllFeedback.category,
        func.count(AllFeedback.id)
    ).filter(
        AllFeedback.category.isnot(None)
    ).group_by(AllFeedback.category).all()

    return jsonify({
        'sentiment': {s: c for s, c in sentiment_data},
        'categories': {c: cnt for c, cnt in category_data if c}
    })


# ── DELETE FEEDBACK ──
@app.route('/delete/<int:feedback_id>', methods=['POST'])
def delete_feedback(feedback_id):
    fb = AllFeedback.query.get_or_404(feedback_id)

    # Delete from category table too
    if fb.category:
        ModelClass = CATEGORY_MODEL_MAP.get(fb.category)
        if ModelClass:
            ModelClass.query.filter_by(feedback_id=fb.id).delete()
    else:
        PositiveFeedback.query.filter_by(feedback_id=fb.id).delete()

    db.session.delete(fb)
    db.session.commit()
    flash('Feedback deleted successfully.', 'success')
    return redirect(url_for('all_feedbacks'))

# ── BULK DELETE ──
@app.route('/bulk_delete', methods=['POST'])
def bulk_delete():
    data = request.get_json()
    feedback_ids = data.get('feedback_ids', [])
    
    for feedback_id in feedback_ids:
        fb = AllFeedback.query.get(feedback_id)
        if fb:
            if fb.category:
                ModelClass = CATEGORY_MODEL_MAP.get(fb.category)
                if ModelClass:
                    ModelClass.query.filter_by(feedback_id=fb.id).delete()
            else:
                PositiveFeedback.query.filter_by(feedback_id=fb.id).delete()
            db.session.delete(fb)
    
    db.session.commit()
    return jsonify({'status': 'success', 'deleted': len(feedback_ids)})


# ── ANALYTICS PAGE ──
@app.route('/analytics')
def analytics():
    return render_template('analytics.html')


# ── API: TRENDS DATA ──
@app.route('/api/trends')
def api_trends():
    from sqlalchemy import func, extract
    import calendar
    from datetime import datetime, timedelta
    
    range_type = request.args.get('range', 'month')
    metric = request.args.get('metric', 'count')
    
    today = datetime.utcnow()
    
    if range_type == 'week':
        start_date = today - timedelta(days=7)
        date_format = '%Y-%m-%d'
        group_by = func.date(AllFeedback.submitted_at)
    elif range_type == 'month':
        start_date = today - timedelta(days=30)
        date_format = '%Y-%m-%d'
        group_by = func.date(AllFeedback.submitted_at)
    else:  # year
        start_date = today - timedelta(days=365)
        date_format = '%Y-%m'
        group_by = func.strftime('%Y-%m', AllFeedback.submitted_at)
    
    feedbacks = AllFeedback.query.filter(
        AllFeedback.submitted_at >= start_date
    ).all()
    
    # Group by date
    from collections import defaultdict
    date_dict = defaultdict(lambda: {'count': 0, 'rating_sum': 0, 'rating_count': 0, 'sentiment_sum': 0})
    
    sentiment_scores = {'Positive': 1, 'Neutral': 0, 'Negative': -1}
    
    for fb in feedbacks:
        if range_type in ['week', 'month']:
            key = fb.submitted_at.strftime(date_format)
        else:
            key = fb.submitted_at.strftime(date_format)
        
        date_dict[key]['count'] += 1
        date_dict[key]['rating_sum'] += fb.star_rating
        date_dict[key]['rating_count'] += 1
        date_dict[key]['sentiment_sum'] += sentiment_scores.get(fb.sentiment, 0)
    
    dates = sorted(date_dict.keys())
    
    if metric == 'count':
        values = [date_dict[d]['count'] for d in dates]
    elif metric == 'rating':
        values = [round(date_dict[d]['rating_sum'] / date_dict[d]['rating_count'], 2) if date_dict[d]['rating_count'] > 0 else 0 for d in dates]
    else:  # sentiment
        values = [round(date_dict[d]['sentiment_sum'] / date_dict[d]['count'], 2) if date_dict[d]['count'] > 0 else 0 for d in dates]
    
    return jsonify({'labels': dates, 'values': values})


# ── API: HOURLY STATS ──
@app.route('/api/hourly_stats')
def api_hourly_stats():
    from sqlalchemy import func, extract
    
    hourly_counts = db.session.query(
        extract('hour', AllFeedback.submitted_at).label('hour'),
        func.count(AllFeedback.id)
    ).group_by('hour').all()
    
    hours = list(range(24))
    counts = [0] * 24
    
    for hour, count in hourly_counts:
        counts[int(hour)] = count
    
    return jsonify({'hours': [f'{h}:00' for h in hours], 'counts': counts})


# ── API: WEEKLY STATS ──
@app.route('/api/weekly_stats')
def api_weekly_stats():
    from sqlalchemy import func, extract
    
    weekly_counts = db.session.query(
        extract('dow', AllFeedback.submitted_at).label('dow'),
        func.count(AllFeedback.id)
    ).group_by('dow').all()
    
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    counts = [0] * 7
    
    for dow, count in weekly_counts:
        # SQLite returns 0-6 where 0=Sunday, adjust to Monday=0
        adjusted = (int(dow) - 1) % 7
        counts[adjusted] = count
    
    return jsonify({'days': days, 'counts': counts})


# ── API: KEYWORDS (simple word frequency) ──
@app.route('/api/keywords')
def api_keywords():
    from collections import Counter
    import re
    
    stopwords = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'was', 'are', 'were', 'i', 'you', 'he', 'she', 'it', 'we', 'they', 'my', 'your', 'his', 'her', 'its', 'our', 'their', 'this', 'that', 'these', 'those', 'very', 'too', 'so', 'not', 'no', 'was', 'were', 'had', 'have', 'has', 'been', 'being', 'do', 'does', 'did', 'doing', 'but', 'so', 'just', 'like', 'would', 'could', 'should', 'will', 'can', 'may', 'might', 'more', 'most', 'some', 'any', 'such', 'both', 'each', 'other', 'another', 'than', 'then', 'now', 'only', 'own', 'same', 'after', 'before', 'up', 'down', 'off', 'over', 'under', 'again', 'further', 'then', 'once', 'here', 'there', 'all', 'any', 'both', 'each', 'few', 'more', 'most', 'other', 'some', 'such', 'no', 'nor', 'not', 'only', 'own', 'same', 'so', 'than', 'that', 'then', 'these', 'those', 'through', 'until', 'unto', 'upon', 'with', 'without'}

    feedbacks = AllFeedback.query.all()
    word_counter = Counter()
    
    for fb in feedbacks:
        words = re.findall(r'\b[a-z]{3,}\b', fb.feedback_text.lower())
        for word in words:
            if word not in stopwords and len(word) > 2:
                word_counter[word] += 1
    
    top_words = word_counter.most_common(20)
    return jsonify({'keywords': [{'word': w, 'count': c} for w, c in top_words]})

if __name__ == '__main__':
    app.run(debug=True, port=5000)

