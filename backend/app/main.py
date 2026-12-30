import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.models import article_model, cache_model, source_model, user_model  # noqa: F401  (adds the tables to Base)
from app.models.database import Base, SessionLocal, engine
from app.routes import analyze, auth, sources
from app.services.known_sources import add_known_sources
from app.services.nlp_pipeline import NLPipeline
from app.utils.validators import InputError

logging.basicConfig(level=settings.log_level, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        add_known_sources(db)
    app.state.nlp_pipeline = NLPipeline()
    await app.state.nlp_pipeline.initialize()
    yield


app = FastAPI(
    title=settings.app_name,
    description="Marks loaded wording, clickbait and unnamed sources in news articles, and rates how an article is written.",
    version=settings.version,
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware, allow_origins=settings.allowed_origins, allow_methods=["*"], allow_headers=["Authorization", "Content-Type"]
)
app.include_router(auth.router, prefix="/auth", tags=["Accounts"])
app.include_router(analyze.router, prefix="/analyze", tags=["Checks"])
app.include_router(sources.router, prefix="/sources", tags=["Sources"])


@app.exception_handler(InputError)
async def input_error(request, error):
    return JSONResponse({"detail": str(error)}, status_code=400)


@app.exception_handler(Exception)
async def unexpected_error(request, error):
    logger.error("%s %s failed", request.method, request.url.path, exc_info=error)
    return JSONResponse({"detail": "Something went wrong on the server. Try again."}, status_code=500)


@app.get("/health")
def health():
    return {"status": "healthy", "app_name": settings.app_name, "version": settings.version}


@app.get("/")
def root():
    return {"message": settings.app_name, "docs": "/docs", "health": "/health"}
