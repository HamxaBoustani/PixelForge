from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field

from pixelforge import PipelineConfig


class OutputConfigSchema(BaseModel):
    target_size: int = Field(default=1280, ge=64, le=4096)
    target_width: int | None = Field(default=None, ge=64, le=4096)
    target_height: int | None = Field(default=None, ge=64, le=4096)
    margin_ratio: float = Field(default=0.10, ge=0.0, lt=0.45)
    remove_background: bool = True
    transparent_bg: bool = False
    bg_color: tuple[int, int, int] = (255, 255, 255)
    output_format: Literal["webp", "jpg", "jpeg", "png"] = "webp"
    webp_quality: int = Field(default=90, ge=1, le=100)
    webp_lossless: bool = False
    jpeg_quality: int = Field(default=95, ge=1, le=100)


class CropConfigSchema(BaseModel):
    fit_mode: Literal["contain", "cover"] = "contain"
    zoom: float = Field(default=1.0, ge=0.5, le=2.5)
    manual_box: tuple[float, float, float, float] | None = None


class EdgeConfigSchema(BaseModel):
    offset: int = Field(default=-2, ge=-20, le=20)
    softness: float = Field(default=-0.5, ge=-1.0, le=20.0)


class ShadowConfigSchema(BaseModel):
    enabled: bool = False
    style: Literal["auto", "ground", "drop"] = "auto"
    position: Literal["auto", "bottom", "bottom-right", "bottom-left", "behind"] = "auto"
    color: tuple[int, int, int] = (0, 0, 0)
    opacity: float = Field(default=0.15, ge=0.0, le=1.0)
    blur: int = Field(default=15, ge=0, le=100)
    distance: int = Field(default=22, ge=-200, le=200)


class WatermarkConfigSchema(BaseModel):
    enabled: bool = False
    svg_path: str | None = None
    svg_content: str | None = None
    mode: Literal["corner", "fullscreen", "tiled"] = "tiled"
    opacity: float = Field(default=0.15, ge=0.0, le=1.0)
    corner: Literal["bottom-right", "bottom-left", "top-right", "top-left", "center"] = "bottom-right"
    corner_scale: float = Field(default=0.16, ge=0.02, le=1.0)
    margin: int = Field(default=40, ge=0, le=400)
    fullscreen_scale: float = Field(default=0.80, ge=0.05, le=1.5)
    tile_scale: float = Field(default=0.20, ge=0.03, le=1.0)
    tile_angle: float = Field(default=25.0, ge=-180.0, le=180.0)


class ModelConfigSchema(BaseModel):
    name: str = "u2net"
    use_alpha_matting: bool = False
    alpha_matting_erode_size: int = Field(default=10, ge=0, le=50)


class PipelineConfigSchema(BaseModel):
    output: OutputConfigSchema = Field(default_factory=OutputConfigSchema)
    crop: CropConfigSchema = Field(default_factory=CropConfigSchema)
    edge: EdgeConfigSchema = Field(default_factory=EdgeConfigSchema)
    shadow: ShadowConfigSchema = Field(default_factory=ShadowConfigSchema)
    watermark: WatermarkConfigSchema = Field(default_factory=WatermarkConfigSchema)
    model: ModelConfigSchema = Field(default_factory=ModelConfigSchema)

    def to_pipeline_config(self) -> PipelineConfig:
        return PipelineConfig.from_dict(self.model_dump())


class UploadResponseSchema(BaseModel):
    session_id: str
    filename: str
    width: int
    height: int
    original_url: str


class PresetCreateSchema(BaseModel):
    name_en: str = Field(min_length=1, max_length=80)
    name_fa: str = Field(min_length=1, max_length=80)
    description_en: str = ""
    description_fa: str = ""
    config: PipelineConfigSchema


class PresetSchema(PresetCreateSchema):
    id: str
    builtin: bool = False


class BatchJobCreateResponse(BaseModel):
    job_id: str
    status: str
    total: int
    events_url: str
    download_url: str


class BatchJobStatusResponse(BaseModel):
    job_id: str
    status: str
    total: int
    processed: int
    succeeded: int
    failed: int
    progress_percent: float
    items: list[dict[str, Any]]
    error: str | None = None