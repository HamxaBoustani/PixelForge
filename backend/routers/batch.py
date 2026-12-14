from __future__ import annotations

import asyncio
import json

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, StreamingResponse

from ..dependencies import batch_manager
from ..schemas import BatchJobCreateResponse, BatchJobStatusResponse, PipelineConfigSchema

router = APIRouter(prefix="/api/batch", tags=["batch"])


@router.post("/jobs", response_model=BatchJobCreateResponse)
async def create_batch_job(
    files: list[UploadFile] = File(...),
    config_json: str = Form(default="{}"),
) -> BatchJobCreateResponse:
    if not files:
        raise HTTPException(status_code=400, detail="At least one image file is required.")

    try:
        parsed = json.loads(config_json) if config_json.strip() else {}
        config = PipelineConfigSchema(**parsed).to_pipeline_config()
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Invalid config JSON: {exc}")

    file_payloads: list[tuple[str, bytes]] = []
    for f in files:
        content = await f.read()
        if content:
            file_payloads.append((f.filename or "image.bin", content))

    if not file_payloads:
        raise HTTPException(status_code=400, detail="All uploaded files were empty.")

    job = batch_manager.create_job(file_payloads, config)
    return BatchJobCreateResponse(
        job_id=job.job_id,
        status=job.status,
        total=job.total,
        events_url=f"/api/batch/jobs/{job.job_id}/events",
        download_url=f"/api/batch/jobs/{job.job_id}/download",
    )


@router.get("/jobs/{job_id}", response_model=BatchJobStatusResponse)
def get_batch_job(job_id: str) -> BatchJobStatusResponse:
    snapshot = batch_manager.get_job_snapshot(job_id)
    if snapshot is None:
        raise HTTPException(status_code=404, detail="Batch job not found.")
    return BatchJobStatusResponse(**snapshot)


@router.get("/jobs/{job_id}/events")
async def stream_batch_events(job_id: str) -> StreamingResponse:
    if batch_manager.get_job_snapshot(job_id) is None:
        raise HTTPException(status_code=404, detail="Batch job not found.")

    async def event_generator():
        last_signature = None
        while True:
            snapshot = batch_manager.get_job_snapshot(job_id)
            if snapshot is None:
                yield f"event: error\ndata: {json.dumps({'detail': 'Job removed'})}\n\n"
                break

            signature = (snapshot["status"], snapshot["processed"])
            if signature != last_signature:
                last_signature = signature
                yield f"event: progress\ndata: {json.dumps(snapshot, ensure_ascii=False)}\n\n"

            if snapshot["status"] in {"completed", "failed"}:
                yield f"event: done\ndata: {json.dumps(snapshot, ensure_ascii=False)}\n\n"
                break

            await asyncio.sleep(0.15)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/jobs/{job_id}/download")
def download_batch_zip(job_id: str) -> FileResponse:
    zip_path = batch_manager.get_zip_path(job_id)
    if zip_path is None:
        raise HTTPException(status_code=404, detail="Batch archive is not ready or job not found.")
    return FileResponse(
        path=zip_path,
        media_type="application/zip",
        filename=zip_path.name,
    )


@router.delete("/jobs/{job_id}")
def delete_batch_job(job_id: str) -> dict:
    deleted = batch_manager.delete_job(job_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Batch job not found.")
    return {"deleted": True, "job_id": job_id}