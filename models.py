from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class AllFeedback(db.Model):
    __tablename__ = 'all_feedbacks'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    feedback_text = db.Column(db.Text, nullable=False)
    sentiment = db.Column(db.String(20), nullable=False)       # Positive/Negative/Neutral
    star_rating = db.Column(db.Integer, nullable=False)         # 1-5
    category = db.Column(db.String(50), nullable=True)          # stock_issue, price_issue, etc.
    confidence = db.Column(db.Float, nullable=True)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'feedback_text': self.feedback_text,
            'sentiment': self.sentiment,
            'star_rating': self.star_rating,
            'category': self.category,
            'confidence': self.confidence,
            'submitted_at': self.submitted_at.strftime('%Y-%m-%d %H:%M:%S')
        }


class StoreIssue(db.Model):
    __tablename__ = 'store_issues'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    feedback_id = db.Column(db.Integer, db.ForeignKey('all_feedbacks.id'))
    feedback_text = db.Column(db.Text, nullable=False)
    star_rating = db.Column(db.Integer)
    confidence = db.Column(db.Float)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)

    feedback = db.relationship('AllFeedback', backref='store_ref')


class StockIssue(db.Model):
    __tablename__ = 'stock_issues'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    feedback_id = db.Column(db.Integer, db.ForeignKey('all_feedbacks.id'))
    feedback_text = db.Column(db.Text, nullable=False)
    star_rating = db.Column(db.Integer)
    confidence = db.Column(db.Float)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)

    feedback = db.relationship('AllFeedback', backref='stock_ref')


class PriceIssue(db.Model):
    __tablename__ = 'price_issues'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    feedback_id = db.Column(db.Integer, db.ForeignKey('all_feedbacks.id'))
    feedback_text = db.Column(db.Text, nullable=False)
    star_rating = db.Column(db.Integer)
    confidence = db.Column(db.Float)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)

    feedback = db.relationship('AllFeedback', backref='price_ref')


class QualityIssue(db.Model):
    __tablename__ = 'quality_issues'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    feedback_id = db.Column(db.Integer, db.ForeignKey('all_feedbacks.id'))
    feedback_text = db.Column(db.Text, nullable=False)
    star_rating = db.Column(db.Integer)
    confidence = db.Column(db.Float)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)

    feedback = db.relationship('AllFeedback', backref='quality_ref')


class OtherIssue(db.Model):
    __tablename__ = 'other_issues'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    feedback_id = db.Column(db.Integer, db.ForeignKey('all_feedbacks.id'))
    feedback_text = db.Column(db.Text, nullable=False)
    star_rating = db.Column(db.Integer)
    confidence = db.Column(db.Float)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)

    feedback = db.relationship('AllFeedback', backref='other_ref')


class PositiveFeedback(db.Model):
    __tablename__ = 'positive_feedbacks'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    feedback_id = db.Column(db.Integer, db.ForeignKey('all_feedbacks.id'))
    feedback_text = db.Column(db.Text, nullable=False)
    sentiment = db.Column(db.String(20))
    star_rating = db.Column(db.Integer)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)

    feedback = db.relationship('AllFeedback', backref='positive_ref')


CATEGORY_MODEL_MAP = {
    'store_issue': StoreIssue,
    'stock_issue': StockIssue,
    'price_issue': PriceIssue,
    'quality_issue': QualityIssue,
    'others': OtherIssue,
}