export type RGBColor = [number, number, number];
export type OutputFormat = 'webp' | 'jpg' | 'jpeg' | 'png';
export type ShadowStyle = 'auto' | 'ground' | 'drop';
export type ShadowPosition = 'auto' | 'bottom' | 'bottom-right' | 'bottom-left' | 'behind';
export type WatermarkMode = 'corner' | 'fullscreen' | 'tiled';
export type WatermarkCorner = 'bottom-right' | 'bottom-left' | 'top-right' | 'top-left' | 'center';

export interface PipelineConfig {
  output: {
    target_size: number;
    margin_ratio: number;
    remove_background: boolean;
    transparent_bg: boolean;
    bg_color: RGBColor;
    output_format: OutputFormat;
    webp_quality: number;
    webp_lossless: boolean;
    jpeg_quality: number;
  };
  edge: {
    offset: number;
    softness: number;
  };
  shadow: {
    enabled: boolean;
    style: ShadowStyle;
    position: ShadowPosition;
    color: RGBColor;
    opacity: number;
    blur: number;
    distance: number;
  };
  watermark: {
    enabled: boolean;
    svg_path: string | null;
    svg_content: string | null;
    mode: WatermarkMode;
    opacity: number;
    corner: WatermarkCorner;
    corner_scale: number;
    margin: number;
    fullscreen_scale: number;
    tile_scale: number;
    tile_angle: number;
  };
  model: {
    name: string;
    use_alpha_matting: boolean;
    alpha_matting_erode_size: number;
  };
}

export interface PresetItem {
  id: string;
  name_en: string;
  name_fa: string;
  description_en: string;
  description_fa: string;
  builtin: boolean;
  config: PipelineConfig;
}

export interface ModelInfo {
  id: string;
  name_en: string;
  name_fa: string;
  recommended: boolean;
}

export interface UploadSession {
  session_id: string;
  filename: string;
  width: number;
  height: number;
  original_url: string;
}

export interface PreviewTelemetry {
  timings: Record<string, number>;
  usedCachedMask: boolean;
  lightShift: number;
  outputFormat: string;
}

export interface BatchJobItem {
  index: number;
  input_name: string;
  output_name: string | null;
  success: boolean;
  error: string | null;
  time_ms: number | null;
}

export interface BatchJobStatus {
  job_id: string;
  status: 'queued' | 'running' | 'completed' | 'failed';
  total: number;
  processed: number;
  succeeded: number;
  failed: number;
  progress_percent: number;
  items: BatchJobItem[];
  error: string | null;
}

export const DEFAULT_CONFIG: PipelineConfig = {
  output: {
    target_size: 1280,
    margin_ratio: 0.1,
    remove_background: true,
    transparent_bg: false,
    bg_color: [255, 255, 255],
    output_format: 'webp',
    webp_quality: 90,
    webp_lossless: false,
    jpeg_quality: 95,
  },
  edge: {
    offset: -2,
    softness: -0.5,
  },
  shadow: {
    enabled: false,
    style: 'auto',
    position: 'auto',
    color: [0, 0, 0],
    opacity: 0.15,
    blur: 15,
    distance: 22,
  },
  watermark: {
    enabled: false,
    svg_path: null,
    svg_content: null,
    mode: 'tiled',
    opacity: 0.15,
    corner: 'bottom-right',
    corner_scale: 0.16,
    margin: 40,
    fullscreen_scale: 0.8,
    tile_scale: 0.2,
    tile_angle: 25,
  },
  model: {
    name: 'u2net',
    use_alpha_matting: false,
    alpha_matting_erode_size: 10,
  },
};

export function rgbToHex([r, g, b]: RGBColor): string {
  return (
    '#' +
    [r, g, b]
      .map((v) => Math.max(0, Math.min(255, v)).toString(16).padStart(2, '0'))
      .join('')
  );
}

export function hexToRgb(hex: string): RGBColor {
  const clean = hex.replace('#', '');
  if (clean.length !== 6) return [255, 255, 255];
  return [
    parseInt(clean.slice(0, 2), 16),
    parseInt(clean.slice(2, 4), 16),
    parseInt(clean.slice(4, 6), 16),
  ];
}