from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal

RGBColor = tuple[int, int, int]
OutputFormat = Literal["webp", "jpg", "jpeg", "png"]
FitMode = Literal["contain", "cover"]
NormalizedBox = tuple[float, float, float, float]
ShadowStyle = Literal["auto", "ground", "drop"]
ShadowPosition = Literal["auto", "bottom", "bottom-right", "bottom-left", "behind"]
WatermarkMode = Literal["corner", "fullscreen", "tiled"]
WatermarkCorner = Literal["bottom-right", "bottom-left", "top-right", "top-left", "center"]


def _normalize_rgb(value: Any, default: RGBColor) -> RGBColor:
    if value is None:
        return default
    if isinstance(value, (list, tuple)) and len(value) == 3:
        r, g, b = (int(v) for v in value)
        if all(0 <= c <= 255 for c in (r, g, b)):
            return (r, g, b)
    raise ValueError(f"رنگ RGB نامعتبر است: {value}")


@dataclass
class OutputConfig:
    target_size: int = 1280
    target_width: int | None = None
    target_height: int | None = None
    margin_ratio: float = 0.10
    remove_background: bool = True
    transparent_bg: bool = False
    bg_color: RGBColor = (255, 255, 255)
    output_format: OutputFormat = "webp"
    webp_quality: int = 90
    webp_lossless: bool = False
    jpeg_quality: int = 95

    def __post_init__(self) -> None:
        self.bg_color = _normalize_rgb(self.bg_color, (255, 255, 255))
        self.output_format = self.output_format.lower().strip()  # type: ignore[assignment]

        if self.target_width is None:
            self.target_width = self.target_size
        if self.target_height is None:
            self.target_height = self.target_size
        self.target_size = max(self.target_width, self.target_height)

        if self.target_width < 64 or self.target_height < 64:
            raise ValueError("عرض و ارتفاع خروجی باید حداقل 64 پیکسل باشند.")
        if self.target_width > 4096 or self.target_height > 4096:
            raise ValueError("عرض و ارتفاع خروجی نمی‌توانند بیشتر از 4096 پیکسل باشند.")
        if not (0.0 <= self.margin_ratio < 0.45):
            raise ValueError("margin_ratio باید بین 0.0 و 0.45 باشد.")
        if self.output_format not in {"webp", "jpg", "jpeg", "png"}:
            raise ValueError(f"فرمت خروجی پشتیبانی نمی‌شود: {self.output_format}")
        if not (1 <= self.webp_quality <= 100):
            raise ValueError("webp_quality باید بین 1 تا 100 باشد.")
        if not (1 <= self.jpeg_quality <= 100):
            raise ValueError("jpeg_quality باید بین 1 تا 100 باشد.")

    @property
    def canvas_size(self) -> tuple[int, int]:
        return (
            int(self.target_width or self.target_size),
            int(self.target_height or self.target_size),
        )

    def effective_format(self) -> str:
        """در حالت پس‌زمینه شفاف، فرمت jpg/jpeg به‌طور خودکار به webp تبدیل می‌شود."""
        if self.remove_background and self.transparent_bg and self.output_format in {"jpg", "jpeg"}:
            return "webp"
        return self.output_format


@dataclass
class CropConfig:
    fit_mode: FitMode = "contain"
    zoom: float = 1.0
    manual_box: NormalizedBox | None = None

    def __post_init__(self) -> None:
        self.fit_mode = self.fit_mode.lower().strip()  # type: ignore[assignment]
        if self.fit_mode not in {"contain", "cover"}:
            raise ValueError(f"crop.fit_mode نامعتبر است: {self.fit_mode}")
        if not (0.5 <= self.zoom <= 2.5):
            raise ValueError("crop.zoom باید بین 0.5 و 2.5 باشد.")
        if self.manual_box is not None:
            if not isinstance(self.manual_box, (list, tuple)) or len(self.manual_box) != 4:
                raise ValueError("crop.manual_box باید شامل ۴ عدد [x1, y1, x2, y2] بین 0 و 1 باشد.")
            x1, y1, x2, y2 = (max(0.0, min(1.0, float(v))) for v in self.manual_box)
            if x2 <= x1 or y2 <= y1:
                raise ValueError("مختصات crop.manual_box نامعتبر است.")
            self.manual_box = (round(x1, 4), round(y1, 4), round(x2, 4), round(y2, 4))


@dataclass
class EdgeConfig:
    offset: int = -2
    softness: float = -0.5

    def __post_init__(self) -> None:
        if not (-20 <= self.offset <= 20):
            raise ValueError("edge.offset باید بین -20 و 20 باشد.")
        if not (-1.0 <= self.softness <= 20.0):
            raise ValueError("edge.softness باید بین -1.0 و 20.0 باشد.")


@dataclass
class ShadowConfig:
    enabled: bool = False
    style: ShadowStyle = "auto"
    position: ShadowPosition = "auto"
    color: RGBColor = (0, 0, 0)
    opacity: float = 0.15
    blur: int = 15
    distance: int = 22

    def __post_init__(self) -> None:
        self.color = _normalize_rgb(self.color, (0, 0, 0))
        self.style = self.style.lower().strip()  # type: ignore[assignment]
        self.position = self.position.lower().strip()  # type: ignore[assignment]
        if self.style not in {"auto", "ground", "drop"}:
            raise ValueError(f"shadow.style نامعتبر است: {self.style}")
        if self.position not in {"auto", "bottom", "bottom-right", "bottom-left", "behind"}:
            raise ValueError(f"shadow.position نامعتبر است: {self.position}")
        if not (0.0 <= self.opacity <= 1.0):
            raise ValueError("shadow.opacity باید بین 0.0 و 1.0 باشد.")
        if self.blur < 0:
            raise ValueError("shadow.blur نمی‌تواند منفی باشد.")


@dataclass
class WatermarkConfig:
    enabled: bool = False
    svg_path: str | None = None
    svg_content: str | None = None
    mode: WatermarkMode = "tiled"
    opacity: float = 0.15
    corner: WatermarkCorner = "bottom-right"
    corner_scale: float = 0.16
    margin: int = 40
    fullscreen_scale: float = 0.80
    tile_scale: float = 0.20
    tile_angle: float = 25.0

    def __post_init__(self) -> None:
        self.mode = self.mode.lower().strip()  # type: ignore[assignment]
        self.corner = self.corner.lower().strip()  # type: ignore[assignment]
        if self.mode not in {"corner", "fullscreen", "tiled"}:
            raise ValueError(f"watermark.mode نامعتبر است: {self.mode}")
        if self.corner not in {"bottom-right", "bottom-left", "top-right", "top-left", "center"}:
            raise ValueError(f"watermark.corner نامعتبر است: {self.corner}")
        if not (0.0 <= self.opacity <= 1.0):
            raise ValueError("watermark.opacity باید بین 0.0 و 1.0 باشد.")
        if not (0.02 <= self.corner_scale <= 1.0):
            raise ValueError("watermark.corner_scale باید بین 0.02 و 1.0 باشد.")
        if not (0.05 <= self.fullscreen_scale <= 1.5):
            raise ValueError("watermark.fullscreen_scale باید بین 0.05 و 1.5 باشد.")
        if not (0.03 <= self.tile_scale <= 1.0):
            raise ValueError("watermark.tile_scale باید بین 0.03 و 1.0 باشد.")


@dataclass
class ModelConfig:
    name: str = "u2net"
    use_alpha_matting: bool = False
    alpha_matting_erode_size: int = 10

    def __post_init__(self) -> None:
        self.name = self.name.strip()
        if not self.name:
            raise ValueError("model.name نمی‌تواند خالی باشد.")
        if self.alpha_matting_erode_size < 0:
            raise ValueError("model.alpha_matting_erode_size نمی‌تواند منفی باشد.")


@dataclass
class PipelineConfig:
    output: OutputConfig = field(default_factory=OutputConfig)
    crop: CropConfig = field(default_factory=CropConfig)
    edge: EdgeConfig = field(default_factory=EdgeConfig)
    shadow: ShadowConfig = field(default_factory=ShadowConfig)
    watermark: WatermarkConfig = field(default_factory=WatermarkConfig)
    model: ModelConfig = field(default_factory=ModelConfig)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PipelineConfig:
        return cls(
            output=OutputConfig(**data.get("output", {})),
            crop=CropConfig(**data.get("crop", {})),
            edge=EdgeConfig(**data.get("edge", {})),
            shadow=ShadowConfig(**data.get("shadow", {})),
            watermark=WatermarkConfig(**data.get("watermark", {})),
            model=ModelConfig(**data.get("model", {})),
        )

    @classmethod
    def from_json_file(cls, path: str | Path) -> PipelineConfig:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls.from_dict(raw)

    def to_json_file(self, path: str | Path) -> None:
        Path(path).write_text(
            json.dumps(self.to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )