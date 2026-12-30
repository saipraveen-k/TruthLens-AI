"""Starting ratings for well-known sites.

These are the project authors' own estimates, not measurements or an outside body's ratings.
An admin can change them with POST /sources.
"""
from typing import Optional

from sqlalchemy.orm import Session

from app.models.source_model import Source

FIELDS = ("domain_name", "reliability_score", "bias_rating", "factual_reporting", "country", "category", "notes")
SOURCES = [
    ("reuters.com", 98.5, "center", "high", "UK", "news", "International news agency"),
    ("bbc.com", 96.8, "center-left", "high", "UK", "news", "Public service broadcaster"),
    ("bbc.co.uk", 96.8, "center-left", "high", "UK", "news", "Public service broadcaster"),
    ("ap.org", 95.2, "center", "high", "US", "news", "Associated Press, a nonprofit news agency"),
    ("apnews.com", 95.2, "center", "high", "US", "news", "Associated Press, a nonprofit news agency"),
    ("npr.org", 94.1, "center-left", "high", "US", "news", "National Public Radio, nonprofit media"),
    ("pbs.org", 92.8, "center", "high", "US", "news", "Public Broadcasting Service"),
    ("wsj.com", 92.3, "center-right", "high", "US", "news", "Wall Street Journal, business focused"),
    ("economist.com", 90.5, "center-right", "high", "UK", "news", "The Economist magazine"),
    ("theguardian.com", 89.7, "left", "high", "UK", "news", "Newspaper with a progressive perspective"),
    ("washingtonpost.com", 88.9, "center-left", "high", "US", "news", "Newspaper known for investigative journalism"),
    ("time.com", 87.3, "center-left", "medium", "US", "news", "Time magazine"),
    ("cnn.com", 85.6, "center-left", "medium", "US", "news", "Cable news network"),
    ("foxnews.com", 72.3, "right", "medium", "US", "news", "Cable news network with a conservative perspective"),
    ("dailymail.co.uk", 45.2, "right", "low", "UK", "tabloid", "Tabloid newspaper"),
    ("breitbart.com", 35.7, "far-right", "low", "US", "news", "Right-wing news site"),
    ("naturalnews.com", 28.9, "far-right", "low", "US", "conspiracy", "Health and conspiracy site"),
    ("beforeitsnews.com", 22.1, "mixed", "very-low", "US", "conspiracy", "Reader-written conspiracy site"),
    ("theonion.com", 15.8, "center", "low", "US", "satire", "Satire. Its stories are jokes."),
    ("infowars.com", 12.4, "far-right", "very-low", "US", "conspiracy", "Conspiracy site"),
]


def add_known_sources(db: Session) -> None:
    """Fill an empty table. Ratings an admin has changed are left alone."""
    if db.query(Source.source_id).first() is None:
        db.add_all(Source(**dict(zip(FIELDS, row))) for row in SOURCES)
        db.commit()


def find_source(domain: str, db: Session) -> Optional[Source]:
    """The site's rating, or its parent's: news.bbc.co.uk uses bbc.co.uk"""
    labels = domain.lower().split(".")
    names = [".".join(labels[i:]) for i in range(len(labels) - 1)]
    found = db.query(Source).filter(Source.domain_name.in_(names), Source.is_active).all()
    return max(found, key=lambda s: len(s.domain_name), default=None)
