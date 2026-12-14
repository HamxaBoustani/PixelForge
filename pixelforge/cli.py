from __future__ import annotations

import argparse
from pathlib import Path

from .batch import BatchItemResult, list_supported_images, run_batch
from .config import PipelineConfig
from .pipeline import ImageProcessor


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pixelforge",
        description="PixelForge - ابزار هوشمند استانداردسازی و پردازش دسته‌ای تصاویر محصول",
    )
    parser.add_argument("-i", "--input", type=Path, default=Path("input_images"), help="پوشه تصاویر ورودی")
    parser.add_argument("-o", "--output", type=Path, default=Path("output_1280"), help="پوشه ذخیره خروجی‌ها")
    parser.add_argument("-c", "--config", type=Path, default=None, help="مسیر فایل تنظیمات JSON")
    parser.add_argument("--size", type=int, default=None, help="ابعاد مربعی خروجی (پیکسل)")
    parser.add_argument("--width", type=int, default=None, help="عرض خروجی (پیکسل)")
    parser.add_argument("--height", type=int, default=None, help="ارتفاع خروجی (پیکسل)")
    parser.add_argument("--format", choices=["webp", "png", "jpg", "jpeg"], default=None, help="فرمت خروجی")
    parser.add_argument("--model", type=str, default=None, help="نام مدل هوش مصنوعی (مثلاً silueta یا u2net)")
    parser.add_argument("--no-bg-remove", action="store_true", help="حفظ پس‌زمینه اصلی و صرفاً مرکزچینی سوژه")
    parser.add_argument("--transparent", action="store_true", help="خروجی با پس‌زمینه شفاف")
    parser.add_argument("--shadow", action="store_true", help="فعال‌سازی سایه هوشمند")
    parser.add_argument("--watermark-svg", type=Path, default=None, help="مسیر فایل SVG واترمارک")
    parser.add_argument("--no-watermark", action="store_true", help="غیرفعال‌سازی واترمارک")
    parser.add_argument("--dump-default-config", type=Path, default=None, help="ذخیره فایل کانفیگ پیش‌فرض JSON و خروج")
    return parser


def _print_progress(item: BatchItemResult) -> None:
    if item.success and item.output_path is not None:
        ms = item.metadata.timings_ms.get("total", 0) if item.metadata else 0
        print(f"[{item.index}/{item.total}] انجام شد: {item.output_path.name} ({ms:.0f}ms)")
    else:
        print(f"[{item.index}/{item.total}] خطا در پردازش {item.input_path.name}: {item.error}")


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.dump_default_config is not None:
        PipelineConfig().to_json_file(args.dump_default_config)
        print(f"فایل تنظیمات پیش‌فرض در '{args.dump_default_config}' ذخیره شد.")
        return 0

    config = PipelineConfig.from_json_file(args.config) if args.config else PipelineConfig()

    if args.size is not None:
        config.output.target_width = args.size
        config.output.target_height = args.size
    if args.width is not None:
        config.output.target_width = args.width
    if args.height is not None:
        config.output.target_height = args.height
    if args.format is not None:
        config.output.output_format = args.format
    if args.model is not None:
        config.model.name = args.model
    if args.no_bg_remove:
        config.output.remove_background = False
    if args.transparent:
        config.output.transparent_bg = True
    if args.shadow:
        config.shadow.enabled = True
    if args.watermark_svg is not None:
        config.watermark.svg_path = str(args.watermark_svg)
        config.watermark.enabled = True
    if args.no_watermark:
        config.watermark.enabled = False

    # اعتبارسنجی مجدد پس از اعمال فلگ‌های CLI
    config = PipelineConfig.from_dict(config.to_dict())

    if not args.input.exists():
        args.input.mkdir(parents=True, exist_ok=True)
        print(f"پوشه '{args.input}' ساخته شد. عکس‌های خود را داخل آن بریزید و دوباره اجرا کنید.")
        return 0

    files = list_supported_images(args.input)
    if not files:
        print(f"هیچ فایل عکسی در پوشه '{args.input}' پیدا نشد.")
        return 0

    print(f"تعداد {len(files)} عکس پیدا شد. در حال بارگذاری مدل '{config.model.name}'...")
    processor = ImageProcessor()
    summary = run_batch(
        processor=processor,
        input_dir=args.input,
        output_dir=args.output,
        config=config,
        on_progress=_print_progress,
    )
    print(f"\nپایان پردازش | موفق: {summary.succeeded} | خطا: {summary.failed}")
    return 0 if summary.failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())