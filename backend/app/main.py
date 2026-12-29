import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import router
from app.config import settings
from app.database import init_db

logger = logging.getLogger("redblue")


@asynccontextmanager
async def lifespan(_app):
    init_db()
    yield


app = FastAPI(title="RED-BLUE AI LAB API", version="0.1.0",
              description="Closed-loop adversarial testing and verification for generative AI.",
              lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_methods=["*"], allow_headers=["*"])
app.include_router(router)


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s", request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error. See server logs."})
