from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .routers import batch, presets, studio, system

app = FastAPI(
    title="PixelForge Studio API",
    version="0.2.0",
    description="موتور Backend برای استودیوی پردازش هوشمند تصاویر محصول PixelForge",
)

default_origins = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"
cors_origins = [
    origin.strip()
    for origin in os.getenv("PIXELFORGE_CORS_ORIGINS", default_origins).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=[
        "X-Process-Timings",
        "X-Used-Cached-Mask",
        "X-Light-Shift",
        "X-Output-Format",
        "Content-Disposition",
    ],
)

app.include_router(system.router)
app.include_router(studio.router)
app.include_router(batch.router)
app.include_router(presets.router)

# در حالت Production اگر بیلد فرانت‌اند (frontend/dist) وجود داشته باشد، مستقیم سرو می‌شود
FRONTEND_DIST = Path("frontend/dist")
if FRONTEND_DIST.exists() and FRONTEND_DIST.is_dir():
    app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")