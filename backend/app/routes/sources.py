from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.database import get_db
from app.models.source_model import Source
from app.models.user_model import User
from app.routes.auth import get_current_user
from app.services.known_sources import find_source

router = APIRouter()
Limit = Query(20, ge=1, le=200)


class SourceCreate(BaseModel):
    domain_name: str = Field(min_length=3, max_length=255)
    reliability_score: Optional[float] = Field(None, ge=0, le=100)
    bias_rating: Optional[str] = None
    factual_reporting: Optional[str] = None
    country: Optional[str] = None
    category: Optional[str] = None
    notes: Optional[str] = None


class SourceResponse(SourceCreate):
    model_config = ConfigDict(from_attributes=True)

    source_id: int
    analysis_count: int


def active(db: Session):
    return db.query(Source).filter(Source.is_active)


@router.get("/", response_model=List[SourceResponse])
def list_sources(
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
    search: Optional[str] = None,
    db: Session = Depends(get_db),
):
    sources = active(db)
    if search:
        sources = sources.filter(Source.domain_name.icontains(search, autoescape=True))
    return sources.order_by(Source.reliability_score.desc()).offset(offset).limit(limit).all()


@router.get("/stats/overview")
def overview(db: Session = Depends(get_db)):
    scores = [score for (score,) in active(db).with_entities(Source.reliability_score)]
    by_bias = (
        active(db).filter(Source.bias_rating.isnot(None))
        .with_entities(Source.bias_rating, func.count(Source.source_id)).group_by(Source.bias_rating)
    )
    rated = [s for s in scores if s is not None]
    return {
        "total_sources": len(scores),
        "reliability_distribution": {
            "high": sum(s >= 80 for s in rated),
            "medium": sum(50 <= s < 80 for s in rated),
            "low": sum(s < 50 for s in rated),
        },
        "bias_distribution": {name: count for name, count in by_bias},
    }


@router.get("/top/reliable", response_model=List[SourceResponse])
def most_reliable(limit: int = Limit, db: Session = Depends(get_db)):
    return active(db).filter(Source.reliability_score >= 70).order_by(Source.reliability_score.desc()).limit(limit).all()


@router.get("/top/unreliable", response_model=List[SourceResponse])
def least_reliable(limit: int = Limit, db: Session = Depends(get_db)):
    return active(db).filter(Source.reliability_score <= 30).order_by(Source.reliability_score).limit(limit).all()


@router.get("/{domain_name}", response_model=SourceResponse)
def one_source(domain_name: str, db: Session = Depends(get_db)):
    source = find_source(domain_name, db)
    if source is None:
        raise HTTPException(404, "That site isn't in the list.")
    return source


@router.post("/", response_model=SourceResponse)
def save_source(data: SourceCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Add a site or change its rating. Admins only."""
    if user.role != "admin":
        raise HTTPException(403, "Only admins can change ratings.")
    name = data.domain_name.lower().removeprefix("www.")
    source = db.query(Source).filter(Source.domain_name == name).first()
    if source is None:
        source = Source(domain_name=name)
        db.add(source)
    for field, value in data.model_dump(exclude_unset=True, exclude={"domain_name"}).items():
        setattr(source, field, value)
    db.commit()
    db.refresh(source)
    return source
