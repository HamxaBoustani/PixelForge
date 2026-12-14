from __future__ import annotations

from fastapi import APIRouter

from pixelforge import PipelineConfig
from ..dependencies import processor

router = APIRouter(prefix="/api", tags=["system"])

AVAILABLE_MODELS = [
    {
        "id": "u2netp",
        "name_en": "U2-Net Lite (~150MB RAM - Ultra Fast)",
        "name_fa": "U2-Net Lite (بسیار سبک ~150MB - فوق‌سریع)",
        "recommended": False,
    },
    {
        "id": "silueta",
        "name_en": "Silueta (~300MB RAM - Fast & Clean)",
        "name_fa": "Silueta (سبک و تمیز ~300MB)",
        "recommended": True,
    },
    {
        "id": "u2net",
        "name_en": "U2-Net (~900MB RAM - Balanced)",
        "name_fa": "U2-Net (متعادل ~900MB)",
        "recommended": False,
    },
    {
        "id": "isnet-general-use",
        "name_en": "IS-Net General (~1.5GB RAM - Sharp Edges)",
        "name_fa": "IS-Net General (لبه‌های دقیق ~1.5GB)",
        "recommended": False,
    },
    {
        "id": "birefnet-general",
        "name_en": "BiRefNet General (4GB+ RAM - Heavy)",
        "name_fa": "BiRefNet General (فوق‌دقیق اما سنگین +4GB)",
        "recommended": False,
    },
]


@router.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "service": "PixelForge API",
        "loaded_models": processor.session_manager.loaded_models(),
    }


@router.get("/models")
def list_models() -> dict:
    return {
        "models": AVAILABLE_MODELS,
        "loaded": processor.session_manager.loaded_models(),
    }


@router.get("/default-config")
def get_default_config() -> dict:
    return PipelineConfig().to_dict()