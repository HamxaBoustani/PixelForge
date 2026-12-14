from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import quote

from fastapi import APIRouter, File, HTTPException, Response, UploadFile
from fastapi.concurrency import run_in_threadpool

from pixelforge import PipelineConfig
from pixelforge.io_utils import encode_image, load_image_from_bytes

from ..dependencies import processor, studio_store
from ..schemas import PipelineConfigSchema, UploadResponseSchema

router = APIRouter(prefix="/api/studio", tags=["studio"])

PREVIEW_MAX_SIZE = 768

MIME_TYPES = {
    "webp": "image/webp",
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
}


def _make_preview_config(config: PipelineConfig) -> PipelineConfig:
    """مقیاس هوشمند ابعاد مستطیلی/مربعی به حداکثر 768px با حفظ دقیق نسبت تصویر"""
    w, h = config.output.canvas_size
    max_dim = max(w, h)
    if max_dim <= PREVIEW_MAX_SIZE:
        return config

    ratio = PREVIEW_MAX_SIZE / max_dim
    data = config.to_dict()
    pw = max(64, int(round(w * ratio)))
    ph = max(64, int(round(h * ratio)))
    data["output"]["target_width"] = pw
    data["output"]["target_height"] = ph
    data["output"]["target_size"] = max(pw, ph)
    data["shadow"]["blur"] = max(0, int(round(config.shadow.blur * ratio)))
    data["shadow"]["distance"] = int(round(config.shadow.distance * ratio))
    data["watermark"]["margin"] = max(0, int(round(config.watermark.margin * ratio)))
    return PipelineConfig.from_dict(data)


@router.post("/upload", response_model=UploadResponseSchema)
async def upload_image(file: UploadFile = File(...)) -> UploadResponseSchema:
    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Empty file uploaded.")

    try:
        img = await run_in_threadpool(load_image_from_bytes, raw_bytes)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Unsupported or corrupted image: {exc}")

    filename = Path(file.filename or "image.png").name
    session = studio_store.create(filename=filename, image=img)

    return UploadResponseSchema(
        session_id=session.session_id,
        filename=session.filename,
        width=session.original_width,
        height=session.original_height,
        original_url=f"/api/studio/{session.session_id}/original",
    )


@router.get("/{session_id}/original")
async def get_original_image(session_id: str) -> Response:
    data = await run_in_threadpool(studio_store.get_original_webp, session_id)
    if data is None:
        raise HTTPException(status_code=404, detail="Studio session not found.")
    return Response(content=data, media_type="image/webp")


def _render_session(session_id: str, config_schema: PipelineConfigSchema, is_preview: bool):
    session = studio_store.get(session_id)
    if session is None:
        return None

    full_config = config_schema.to_pipeline_config()
    render_config = _make_preview_config(full_config) if is_preview else full_config

    # قفل روی جلسه تا در حرکت سریع اسلایدرها، دو استخراج ماسک هم‌زمان اجرا نشود
    with session.render_lock:
        cached_mask = studio_store.get_mask(
            session_id, render_config.model, render_config.crop.manual_box
        )
        result = processor.process_image(
            img=session.image,
            config=render_config,
            precomputed_mask=cached_mask,
        )
        if cached_mask is None:
            studio_store.set_mask(
                session_id,
                render_config.model,
                result.raw_mask,
                render_config.crop.manual_box,
            )

    encoded, actual_ext = encode_image(result.image, render_config.output, fast=is_preview)
    reported_ext = full_config.output.effective_format()
    return session, encoded, actual_ext, reported_ext, result.metadata


@router.post("/{session_id}/preview")
async def preview_image(session_id: str, config: PipelineConfigSchema) -> Response:
    rendered = await run_in_threadpool(_render_session, session_id, config, True)
    if rendered is None:
        raise HTTPException(status_code=404, detail="Studio session not found.")

    _, encoded, actual_ext, reported_ext, meta = rendered
    headers = {
        "X-Process-Timings": json.dumps(meta.timings_ms),
        "X-Used-Cached-Mask": "true" if meta.used_cached_mask else "false",
        "X-Light-Shift": str(meta.light_shift_x),
        "X-Output-Format": reported_ext,
        "Cache-Control": "no-store",
    }
    return Response(
        content=encoded,
        media_type=MIME_TYPES.get(actual_ext, "image/webp"),
        headers=headers,
    )


@router.post("/{session_id}/export")
async def export_image(session_id: str, config: PipelineConfigSchema) -> Response:
    rendered = await run_in_threadpool(_render_session, session_id, config, False)
    if rendered is None:
        raise HTTPException(status_code=404, detail="Studio session not found.")

    session, encoded, actual_ext, _, _ = rendered
    out_name = f"{Path(session.filename).stem}_pixelforge.{actual_ext}"
    headers = {
        "Content-Disposition": f"attachment; filename*=UTF-8''{quote(out_name)}",
        "X-Output-Format": actual_ext,
    }
    return Response(
        content=encoded,
        media_type=MIME_TYPES.get(actual_ext, "application/octet-stream"),
        headers=headers,
    )


@router.delete("/{session_id}")
def delete_session(session_id: str) -> dict:
    deleted = studio_store.delete(session_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Studio session not found.")
    return {"deleted": True, "session_id": session_id}