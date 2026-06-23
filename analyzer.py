import torch
import re
from transformers import AutoTokenizer, AutoModelForSequenceClassification
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from transformers import pipeline
from sentence_transformers import SentenceTransformer


class FeedbackAnalyzer:
    def __init__(self):
        self.sentiment_tokenizer = AutoTokenizer.from_pretrained(
            'nlptown/bert-base-multilingual-uncased-sentiment'
        )
        self.sentiment_model = AutoModelForSequenceClassification.from_pretrained(
            'nlptown/bert-base-multilingual-uncased-sentiment'
        )
        self.sentiment_model.eval()

        self.zero_shot = pipeline(
            "zero-shot-classification", model="facebook/bart-large-mnli"
        )
        self.sentence_model = SentenceTransformer('all-MiniLM-L6-v2')

        self.categories = {
            'stock_issue': {
                'keywords': [
                    'out of stock', 'no stock', 'not available', 'sold out',
                    'empty shelves', "couldn't find", 'missing item',
                    'limited stock', 'unavailable', 'no size', 'no options',
                    'limited availability', 'no variety', 'ran out',
                    'shortage', 'not in stock', 'not updated',
                    'new arrivals'
                ],
                'patterns': [
                    r"(didn't|did not|couldn't|could not)\s+(find|get|locate)",
                    r"(not|no|never)\s+(available|in stock|found)",
                    r"(out of|sold out|ran out)",
                    r"(limited|no|lack of)\s+(stock|availability|options|variety|sizes?)",
                    r"(empty|bare)\s+(shelves?|racks?)",
                    r"no\s+size\s+(options?|available)",
                    r"(new arrivals?|inventory)\s+.{0,10}(not|never)\s+updated",
                ],
                'entity_keywords': ['stock', 'shelves', 'inventory', 'availability'],
                'description': (
                    "product out of stock, items unavailable or sold out, "
                    "empty shelves, limited stock or size options"
                ),
                'weight': 1.0,
            },
            'price_issue': {
                'keywords': [
                    'expensive', 'costly', 'overpriced', 'high price', 'too much',
                    "can't afford", 'discount', 'misleading', 'better prices',
                    'cheaper', 'not worth', 'overcharged', 'price hike',
                    'pricing', 'not applied', 'deals', 'offers',
                ],
                'patterns': [
                    r"(too|very|so|extremely)\s+(expensive|costly|pricey)",
                    r"(can't|cannot)\s+afford",
                    r"(price|prices|pricing)\s+.{0,15}(high|increased|unreasonable)",
                    r"(discount|offer|deal)s?\s+.{0,10}(misleading|not applied|fake|false|weren't)",
                    r"(better|lower|cheaper)\s+(price|deal|offer)",
                    r"(overpriced|overcharged)",
                    r"not\s+worth",
                    r"(high|higher)\s+(price|cost|rate)",
                ],
                'entity_keywords': [
                    'price', 'cost', 'discount', 'offer', 'deal', 'afford', 'money',
                ],
                'description': (
                    "expensive prices, overpriced products, misleading discounts "
                    "not properly applied, high costs compared to competitors, "
                    "not worth the money"
                ),
                'weight': 1.0,
            },
            'quality_issue': {
                'keywords': [
                    'poor quality', 'bad quality', 'rotten', 'spoiled', 'expired',
                    'not fresh', 'defective', 'broke within', 'broken',
                    'damaged product', 'worn out', 'stopped working', 'torn',
                    'faulty', 'low quality', 'fell apart', 'malfunction',
                    'not working', 'damaged packaging',
                ],
                'patterns': [
                    r"(poor|bad|terrible|low|cheap|inferior)\s+quality",
                    r"(rotten|spoiled|expired|stale|moldy)",
                    r"(damaged|broken|defective|faulty|cracked)",
                    r"(stopped|quit|not)\s+working",
                    r"(broke|worn|fell)\s+(within|out|apart|after|down)",
                    r"packaging\s+(was\s+)?(damaged|torn|broken|crushed)",
                    r"(looked|looks|was|were)\s+(old|worn|faded|used)",
                    r"product\s+(broke|failed|stopped)",
                ],
                'entity_keywords': ['quality', 'defect', 'product broke'],
                'description': (
                    "poor product quality, defective or broken items, "
                    "damaged packaging, product stopped working, worn out or expired"
                ),
                'weight': 1.0,
            },
            # ── THIS IS THE BIGGEST CHANGE ──
            'store_issue': {
                'keywords': [
                    'rude staff', 'unhelpful', 'long queue', 'dirty store',
                    'unorganized', 'crowded', 'hard to navigate',
                    'customer service', 'unprofessional', 'ignored',
                    'slow billing', 'billing process', 'frustrating',
                    'not maintained', 'lighting', 'ambiance', 'not pleasant',
                    'complicated return', 'refund process', 'impolite',
                    'rude', 'waiting time', 'disorganized', 'messy',
                    'unclean', 'navigate', 'store layout', 'overcrowded',
                    'no guidance', 'not helpful',
                ],
                'patterns': [
                    # Staff behaviour
                    r"(staff|employee|worker|cashier|service)\s*.{0,15}"
                    r"(rude|unhelpful|impolite|unprofessional|ignored|bad|poor|terrible)",
                    r"(rude|unhelpful|impolite|unprofessional|arrogant)\s+"
                    r"(staff|employee|worker|cashier|service)?",
                    r"(not|no|never|weren't|weren't)\s+(help|helpful)",
                    r"ignored\s*(customer|us|me|people)?",
                    # Wait / queue
                    r"(long|slow|too much|excessive)\s+(wait|queue|line|billing|checkout|process)",
                    r"waiting\s+time",
                    # Store environment
                    r"(dirty|messy|unclean|filthy|not maintained|poorly maintained)",
                    r"(unorganized|disorganized|hard to navigate|poorly organized|"
                    r"not organized|no organization)",
                    r"(crowded|overcrowded|too many people|packed)",
                    r"(lighting|ambiance|environment|atmosphere)\s*.{0,10}"
                    r"(poor|bad|not pleasant|terrible|unpleasant)",
                    r"store\s+(was|is|looked)\s+(dirty|messy|crowded|unorganized|not)",
                    # Process issues
                    r"(billing|return|refund|checkout|exchange)\s+(process\s*)?"
                    r"(was\s+)?(slow|complicated|frustrating|difficult|confusing|very slow)",
                    r"(complicated|difficult|slow|frustrating)\s+"
                    r"(return|refund|billing|process|exchange)",
                    # Customer service
                    r"customer\s+service\s+(was|is|were)?\s*"
                    r"(rude|terrible|bad|poor|worst|horrible|unprofessional)",
                    # Guidance
                    r"(no|not|lack of|without)\s+(proper\s+)?(guidance|assistance|direction)",
                ],
                'entity_keywords': [
                    'store', 'staff', 'employee', 'service', 'billing',
                    'queue', 'wait', 'navigate', 'lighting', 'ambiance',
                    'return', 'refund', 'cashier', 'checkout',
                ],
                'description': (
                    "rude or unhelpful staff and poor customer service, "
                    "dirty or unorganized store hard to navigate, "
                    "long waiting time or slow billing process, "
                    "unpleasant store environment lighting and ambiance, "
                    "crowded store, complicated return and refund process, "
                    "employees ignoring customers"
                ),
                'weight': 1.1,   # slight boost — was chronically under-detected
            },
            'others': {
                'keywords': [
                    'disappointed', 'terrible experience', 'billing error',
                    'wrong bill', 'dissatisfied', 'product information',
                ],
                'patterns': [
                    r"(disappointed|dissatisfied)",
                    r"(billing|payment)\s+(error|issue|mistake)",
                    r"terrible\s+(overall\s+)?experience",
                    r"(wrong|incorrect)\s+(bill|charge|amount)",
                    r"(no|not|without)\s+(proper\s+)?(product\s+)?information\s+(provided|available|given)",
                ],
                'entity_keywords': [],
                'description': (
                    "general dissatisfaction, billing errors, wrong charges, "
                    "miscellaneous complaints not specifically about "
                    "stock, price, quality, or store experience"
                ),
                'weight': 0.7,   # penalise so it doesn't win by default
            },
        }

        self.prototypes = {
            'stock_issue': [
                "The product was out of stock when I visited",
                "I couldn't find the item I was looking for",
                "The shelves were completely empty",
                "Limited stock availability made shopping difficult",
                "Most items I wanted were sold out",
                "No size options available for the clothing",
                "They ran out of the product I needed",
                "New arrivals were not updated for a long time",
            ],
            'price_issue': [
                "The prices are too high compared to other stores",
                "This item is overpriced for what you get",
                "I cannot afford their expensive products",
                "I found better prices for the same item online",
                "Discounts were misleading and not applied properly at checkout",
                "The products are not worth the price they charge",
                "Everything is too expensive and costly",
                "The promotional offers and deals were misleading",
            ],
            'quality_issue': [
                "The vegetables were rotten and spoiled",
                "Poor quality product that broke within a day",
                "The food items were expired on the shelf",
                "The product stopped working after a few uses",
                "Packaging was damaged when I received the product",
                "Clothes looked old and worn out not worth buying",
                "The item was defective and had manufacturing faults",
                "Product quality was terrible and cheaply made",
            ],
            'store_issue': [
                "The staff was rude and unprofessional to customers",
                "Long waiting time at the checkout counter",
                "The store was dirty and not well maintained",
                "The store was very unorganized and hard to navigate",
                "Staff were not helpful and ignored customers completely",
                "Billing process was extremely slow and frustrating",
                "Customer service was rude and unhelpful",
                "Store lighting and ambiance were not pleasant at all",
                "The store was too crowded and uncomfortable to shop in",
                "Employees were impolite and did not assist anyone",
                "Return and refund process was very complicated and slow",
                "The store environment was messy and unclean",
                "Had to wait in long queues for billing",
                "No proper assistance or guidance from store employees",
                "Store was poorly organized and difficult to navigate",
            ],
            'others': [
                "Wrong billing amount was charged to me",
                "Terrible overall experience at the store",
                "I was generally disappointed with everything",
                "No proper product information or details were provided",
                "The experience was dissatisfying overall",
                "There were billing errors in my receipt",
            ],
        }

        self.prototype_embeddings = {}
        for cat, examples in self.prototypes.items():
            self.prototype_embeddings[cat] = self.sentence_model.encode(
                examples, normalize_embeddings=True
            )  # shape: (N, dim)

        self.weights = {
            'rule_based': 0.25,
            'zero_shot':  0.40,
            'semantic':   0.35,
        }

    def analyze_sentiment(self, text):
        tokens = self.sentiment_tokenizer.encode(
            text, return_tensors='pt', truncation=True, max_length=512
        )
        with torch.no_grad():
            result = self.sentiment_model(tokens)
        score = int(torch.argmax(result.logits)) + 1

        if score <= 2:
            sentiment = 'Negative'
        elif score == 3:
            sentiment = 'Neutral'
        else:
            sentiment = 'Positive'
        return sentiment, score

    def rule_based_score(self, text):
        text_lower = text.lower()
        raw_scores = {}

        for category, data in self.categories.items():
            score = 0.0

            # Pattern matching
            for pattern in data['patterns']:
                matches = re.findall(pattern, text_lower)
                if matches:
                    score += len(matches) * 1.0

            # Keyword matching with multi-word specificity bonus
            for keyword in data['keywords']:
                if keyword in text_lower:
                    count = text_lower.count(keyword)
                    specificity = len(keyword.split()) * 0.3
                    score += count * (1.0 + specificity)

            # Entity keyword boosting (light signal)
            for entity_kw in data.get('entity_keywords', []):
                if entity_kw in text_lower:
                    score += 0.4

            raw_scores[category] = score * data['weight']

        # Sigmoid-like normalisation: raw / (raw + k)
        # Gives 0 when raw=0, ~0.6 when raw=3, ~0.75 when raw=6
        k = 2.0
        return {
            cat: raw / (raw + k) if raw > 0 else 0.0
            for cat, raw in raw_scores.items()
        }

    def zero_shot_score(self, text):
        candidate_labels = [
            data['description'] for data in self.categories.values()
        ]
        result = self.zero_shot(
            text,
            candidate_labels,
            hypothesis_template="The main complaint in this feedback is about {}.",
            multi_label=False,
        )

        scores = {}
        for label, score in zip(result['labels'], result['scores']):
            for cat_name, cat_data in self.categories.items():
                if cat_data['description'] == label:
                    scores[cat_name] = float(score)
                    break
        return scores

    def semantic_score(self, text):
        text_emb = self.sentence_model.encode(
            [text], normalize_embeddings=True
        )[0]
        scores = {}
        for category, proto_embs in self.prototype_embeddings.items():
            sims = cosine_similarity([text_emb], proto_embs)[0]
            scores[category] = float(np.max(sims))
        return scores

    def classify_issue(self, text):
        rule_scores = self.rule_based_score(text)
        zero_scores = self.zero_shot_score(text)
        sem_scores  = self.semantic_score(text)

        final_scores = {}
        for cat in self.categories:
            final_scores[cat] = (
                self.weights['rule_based'] * rule_scores.get(cat, 0)
                + self.weights['zero_shot'] * zero_scores.get(cat, 0)
                + self.weights['semantic']  * sem_scores.get(cat, 0)
            )

        best_cat   = max(final_scores, key=final_scores.get)
        confidence = final_scores[best_cat]

        if confidence < 0.25:
            best_cat = 'others'

        return best_cat, round(confidence, 2)

    def analyze(self, text):
        sentiment, stars = self.analyze_sentiment(text)
        if sentiment == 'Negative':
            issue, conf = self.classify_issue(text)
            return sentiment, stars, issue, conf
        return sentiment, stars, None, None