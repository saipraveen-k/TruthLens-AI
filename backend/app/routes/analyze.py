import asyncio
import hashlib
import io
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, Response, UploadFile
from pydantic import BaseModel
from pypdf import PdfReader
from pypdf.errors import PyPdfError
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.models.article_model import Article
from app.models.cache_model import AnalysisCache
from app.models.database import get_db
from app.models.user_model import User
from app.routes.auth import get_current_user, get_optional_user
from app.services.known_sources import find_source
from app.services.web_scraper import extract_article
from app.utils.validators import InputError, clean_text

router = APIRouter()


class TextAnalysisRequest(BaseModel):
    text: str
    title: Optional[str] = None
    language: Optional[str] = None


class URLAnalysisRequest(BaseModel):
    url: str


class AnalysisResponse(BaseModel):
    article_id: Optional[str]  # None when it wasn't saved, because nobody is signed in
    credibility_score: float
    fake_probability: float
    credibility_level: str
    bias_score: str
    emotional_manipulation: str
    source_reliability: str
    risk_factors: List[str]
    recommendations: List[str]
    analysis: Dict[str, Any]
    explanation: Dict[str, Any]
    source_info: Dict[str, Any]
    metadata: Dict[str, Any]


def read_cache(key: str, db: Session) -> Optional[Dict[str, Any]]:
    entry = (
        db.query(AnalysisCache)
        .filter(AnalysisCache.content_hash == key, AnalysisCache.expires_at > datetime.now(timezone.utc))
        .first()
    )
    return entry.analysis_result if entry else None


def write_cache(key: str, result: Dict[str, Any], db: Session) -> None:
    now = datetime.now(timezone.utc)
    db.query(AnalysisCache).filter(
        (AnalysisCache.expires_at <= now) | AnalysisCache.expires_at.is_(None) | (AnalysisCache.content_hash == key)
    ).delete()
    db.add(AnalysisCache(
        content_hash=key,
        analysis_result=result,
        language=result["metadata"]["language"],
        expires_at=now + timedelta(seconds=settings.cache_ttl),
    ))
    try:
        db.commit()
    except IntegrityError:  # someone else checked the same text at the same moment
        db.rollback()


async def analyze(
    request: Request, db: Session, user: Optional[User], text: str, source_info: Dict[str, Any], language: Optional[str] = None
) -> Dict[str, Any]:
    text = clean_text(text)
    domain, reliability = source_info.get("domain"), None
    if domain and (source := find_source(domain, db)):
        reliability = source.reliability_score
        source.analysis_count = (source.analysis_count or 0) + 1
        for field in ("reliability_score", "bias_rating", "factual_reporting", "category", "notes"):
            source_info[field] = getattr(source, field)

    key = hashlib.sha256(f"{language}|{reliability}|{text}".encode()).hexdigest()
    result = read_cache(key, db)
    if result is None:
        result = await request.app.state.nlp_pipeline.analyze_text(text, language, reliability)
        write_cache(key, result, db)

    article_id = None
    if user:
        article_id = str(uuid.uuid4())
        db.add(Article(
            article_id=article_id,
            user_id=user.user_id,
            title=(source_info.get("title") or text.split("\n")[0])[:200],
            content=text,
            url=(source_info.get("url") or "")[:1000] or None,
            credibility_score=result["credibility_score"],
            fake_probability=result["fake_probability"],
            bias_score=result["bias_score"],
            emotional_manipulation=result["emotional_manipulation"],
            source_reliability=result["source_reliability"],
            analysis_result={**result, "source_info": source_info},
            language=result["metadata"]["language"],
            word_count=result["metadata"]["word_count"],
            processing_time=result["metadata"]["processing_time"],
        ))
    db.commit()
    return {**result, "article_id": article_id, "source_info": source_info}


@router.post("/text", response_model=AnalysisResponse)
async def analyze_text(
    data: TextAnalysisRequest,
    request: Request,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    language = data.language if data.language in settings.supported_languages else None
    return await analyze(request, db, user, data.text, {"title": data.title}, language)


@router.post("/url", response_model=AnalysisResponse)
async def analyze_url(
    data: URLAnalysisRequest,
    request: Request,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    article = await extract_article(data.url)
    return await analyze(request, db, user, article.pop("content")[: settings.max_text_length], article)


def read_pdf(content: bytes) -> str:
    try:
        reader = PdfReader(io.BytesIO(content))
        if reader.is_encrypted:
            raise InputError("That PDF is locked with a password. Save an unlocked copy first.")
        text = ""
        for page in reader.pages:
            text += (page.extract_text() or "") + "\n"
            if len(text) > settings.max_text_length:
                break
    except (PyPdfError, ValueError, KeyError, TypeError, AttributeError) as error:
        if isinstance(error, InputError):
            raise
        raise InputError("That PDF couldn't be read. It may be damaged.")
    if not text.strip():
        raise InputError("That PDF has no text in it. It may be a scan.")
    return text[: settings.max_text_length]


@router.post("/pdf", response_model=AnalysisResponse)
async def analyze_pdf(
    request: Request,
    file: UploadFile = File(...),
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    content = await file.read(settings.max_file_size + 1)
    if len(content) > settings.max_file_size:
        raise InputError(f"That file is too large. The limit is {settings.max_file_size // 1024 // 1024} MB.")
    if not content.startswith(b"%PDF-"):
        raise InputError("That isn't a PDF.")
    text = await asyncio.to_thread(read_pdf, content)
    return await analyze(request, db, user, text, {"title": (file.filename or "").removesuffix(".pdf") or None})


@router.get("/history")
def history(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    mine = db.query(Article).filter(Article.user_id == user.user_id)
    fields = ("article_id", "title", "url", "credibility_score", "bias_score", "created_at", "word_count")
    return {
        "articles": [
            {field: getattr(article, field) for field in fields}
            for article in mine.order_by(Article.created_at.desc()).offset(offset).limit(limit)
        ],
        "total": mine.with_entities(func.count(Article.article_id)).scalar(),
    }


def my_article(article_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> Article:
    article = db.query(Article).filter(Article.article_id == article_id, Article.user_id == user.user_id).first()
    if article is None:
        raise HTTPException(404, "That check isn't in your history.")
    return article


@router.get("/article/{article_id}", response_model=AnalysisResponse)
def saved_analysis(article: Article = Depends(my_article)):
    if not article.analysis_result or "metadata" not in article.analysis_result:
        raise HTTPException(404, "That check was saved in an older format and can't be opened.")
    return {**article.analysis_result, "article_id": article.article_id}


@router.delete("/article/{article_id}", status_code=204)
def delete_analysis(article: Article = Depends(my_article), db: Session = Depends(get_db)):
    db.delete(article)
    db.commit()
    return Response(status_code=204)
