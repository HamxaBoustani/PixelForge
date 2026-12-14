from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..dependencies import preset_store
from ..schemas import PresetCreateSchema, PresetSchema

router = APIRouter(prefix="/api/presets", tags=["presets"])


@router.get("", response_model=list[PresetSchema])
def list_presets() -> list[dict]:
    return preset_store.list_all()


@router.post("", response_model=PresetSchema, status_code=201)
def create_preset(payload: PresetCreateSchema) -> dict:
    return preset_store.create(payload.model_dump())


@router.delete("/{preset_id}")
def delete_preset(preset_id: str) -> dict:
    deleted = preset_store.delete(preset_id)
    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Preset not found or cannot delete a built-in preset.",
        )
    return {"deleted": True, "preset_id": preset_id}