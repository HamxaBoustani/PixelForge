import type {
  BatchJobStatus,
  ModelInfo,
  PipelineConfig,
  PresetItem,
  PreviewTelemetry,
  UploadSession,
} from '../types/config';

export async function fetchHealth(): Promise<{ status: string; loaded_models: string[] }> {
  const res = await fetch('/api/health');
  if (!res.ok) throw new Error('Backend unavailable');
  return res.json();
}

export async function fetchModels(): Promise<{ models: ModelInfo[]; loaded: string[] }> {
  const res = await fetch('/api/models');
  if (!res.ok) throw new Error('Failed to load models');
  return res.json();
}

export async function fetchPresets(): Promise<PresetItem[]> {
  const res = await fetch('/api/presets');
  if (!res.ok) throw new Error('Failed to load presets');
  return res.json();
}

export async function createPreset(payload: {
  name_en: string;
  name_fa: string;
  description_en?: string;
  description_fa?: string;
  config: PipelineConfig;
}): Promise<PresetItem> {
  const res = await fetch('/api/presets', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function deletePreset(presetId: string): Promise<void> {
  const res = await fetch(`/api/presets/${presetId}`, { method: 'DELETE' });
  if (!res.ok) throw new Error('Failed to delete preset');
}

export async function uploadStudioImage(file: File): Promise<UploadSession> {
  const form = new FormData();
  form.append('file', file);
  const res = await fetch('/api/studio/upload', { method: 'POST', body: form });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Upload failed' }));
    throw new Error(err.detail || 'Upload failed');
  }
  return res.json();
}

export async function renderStudioPreview(
  sessionId: string,
  config: PipelineConfig,
  signal?: AbortSignal,
): Promise<{ blob: Blob; telemetry: PreviewTelemetry }> {
  const res = await fetch(`/api/studio/${sessionId}/preview`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(config),
    signal,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Preview failed' }));
    throw new Error(err.detail || 'Preview failed');
  }

  let timings: Record<string, number> = {};
  try {
    timings = JSON.parse(res.headers.get('X-Process-Timings') || '{}');
  } catch {
    timings = {};
  }

  const telemetry: PreviewTelemetry = {
    timings,
    usedCachedMask: res.headers.get('X-Used-Cached-Mask') === 'true',
    lightShift: parseFloat(res.headers.get('X-Light-Shift') || '0') || 0,
    outputFormat: res.headers.get('X-Output-Format') || config.output.output_format,
  };

  const blob = await res.blob();
  return { blob, telemetry };
}

export async function exportStudioImage(
  sessionId: string,
  config: PipelineConfig,
  fallbackName: string,
): Promise<void> {
  const res = await fetch(`/api/studio/${sessionId}/export`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(config),
  });
  if (!res.ok) throw new Error('Export failed');

  const blob = await res.blob();
  const ext = res.headers.get('X-Output-Format') || config.output.output_format;
  const stem = fallbackName.replace(/\.[^.]+$/, '');
  const filename = `${stem}_pixelforge.${ext}`;

  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export async function startBatchJob(
  files: File[],
  config: PipelineConfig,
): Promise<{ job_id: string; events_url: string; download_url: string; total: number }> {
  const form = new FormData();
  for (const file of files) {
    form.append('files', file);
  }
  form.append('config_json', JSON.stringify(config));

  const res = await fetch('/api/batch/jobs', { method: 'POST', body: form });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Batch start failed' }));
    throw new Error(err.detail || 'Batch start failed');
  }
  return res.json();
}

export function subscribeBatchEvents(
  jobId: string,
  onUpdate: (status: BatchJobStatus) => void,
  onDone: (status: BatchJobStatus) => void,
  onError: (msg: string) => void,
): () => void {
  const es = new EventSource(`/api/batch/jobs/${jobId}/events`);

  es.addEventListener('progress', (ev) => {
    try {
      onUpdate(JSON.parse((ev as MessageEvent).data));
    } catch {
      /* ignore parse error */
    }
  });

  es.addEventListener('done', (ev) => {
    try {
      onDone(JSON.parse((ev as MessageEvent).data));
    } finally {
      es.close();
    }
  });

  es.onerror = () => {
    es.close();
    onError('Connection to batch stream interrupted.');
  };

  return () => es.close();
}