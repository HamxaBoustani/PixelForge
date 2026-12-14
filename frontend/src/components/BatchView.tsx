import React, { useEffect, useRef, useState } from 'react';
import {
  CheckCircle2,
  Download,
  FolderArchive,
  Loader2,
  Play,
  Trash2,
  UploadCloud,
  XCircle,
} from 'lucide-react';
import { startBatchJob, subscribeBatchEvents } from '../api/client';
import type { TranslationDict } from '../i18n/translations';
import type { BatchJobStatus, PipelineConfig } from '../types/config';

interface Props {
  t: TranslationDict;
  config: PipelineConfig;
}

export const BatchView: React.FC<Props> = ({ t, config }) => {
  const [files, setFiles] = useState<File[]>([]);
  const [jobStatus, setJobStatus] = useState<BatchJobStatus | null>(null);
  const [downloadUrl, setDownloadUrl] = useState<string | null>(null);
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const unsubRef = useRef<(() => void) | null>(null);

  useEffect(() => {
    return () => {
      unsubRef.current?.();
    };
  }, []);

  const addFiles = (incoming: FileList | null) => {
    if (!incoming) return;
    setFiles((prev) => [...prev, ...Array.from(incoming)]);
    setError(null);
  };

  const handleStart = async () => {
    if (files.length === 0) return;
    unsubRef.current?.();
    setStarting(true);
    setError(null);
    setDownloadUrl(null);
    setJobStatus(null);

    try {
      const created = await startBatchJob(files, config);
      setDownloadUrl(created.download_url);
      setJobStatus({
        job_id: created.job_id,
        status: 'queued',
        total: created.total,
        processed: 0,
        succeeded: 0,
        failed: 0,
        progress_percent: 0,
        items: [],
        error: null,
      });

      unsubRef.current = subscribeBatchEvents(
        created.job_id,
        (st) => setJobStatus(st),
        (st) => {
          setJobStatus(st);
          setStarting(false);
        },
        (msg) => {
          setError(msg);
          setStarting(false);
        },
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Batch error');
      setStarting(false);
    }
  };

  const isRunning =
    starting || jobStatus?.status === 'queued' || jobStatus?.status === 'running';

  return (
    <div className="flex h-full flex-col gap-4 rounded-2xl border border-zinc-800/80 bg-zinc-900/50 p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="flex items-center gap-2 text-base font-semibold text-zinc-100">
            <FolderArchive className="h-5 w-5 text-indigo-400" />
            {t.batchTitle}
          </h2>
          <p className="mt-1 text-xs text-zinc-400">{t.batchSubtitle}</p>
        </div>

        <div className="flex items-center gap-2">
          {files.length > 0 && !isRunning && (
            <button
              onClick={() => {
                setFiles([]);
                setJobStatus(null);
                setDownloadUrl(null);
              }}
              className="flex items-center gap-1.5 rounded-xl border border-zinc-700 px-3 py-2 text-xs text-zinc-300 hover:bg-zinc-800"
            >
              <Trash2 className="h-3.5 w-3.5" />
              {t.batchClear}
            </button>
          )}
          <button
            onClick={handleStart}
            disabled={files.length === 0 || isRunning}
            className="flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white transition hover:bg-indigo-500 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {isRunning ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Play className="h-4 w-4" />
            )}
            {isRunning ? t.batchProcessing : t.batchStart}
          </button>
        </div>
      </div>

      {/* Drop Zone */}
      <label
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault();
          addFiles(e.dataTransfer.files);
        }}
        className="flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-zinc-700 bg-zinc-950/60 py-8 text-center transition hover:border-indigo-500 hover:bg-indigo-500/5"
      >
        <UploadCloud className="h-9 w-9 text-indigo-400" />
        <p className="mt-2 text-sm font-medium text-zinc-200">{t.batchDropTitle}</p>
        <span className="mt-2 rounded-lg bg-zinc-800 px-3 py-1 text-xs text-zinc-300">
          {t.batchSelectFiles} ({files.length} {t.batchFilesSelected})
        </span>
        <input
          type="file"
          multiple
          accept="image/*,.heic,.heif,.hif,.avif"
          onChange={(e) => {
            addFiles(e.target.files);
            e.target.value = '';
          }}
          className="hidden"
        />
      </label>

      {error && (
        <div className="rounded-xl border border-red-500/40 bg-red-500/10 px-4 py-2.5 text-xs text-red-300">
          {error}
        </div>
      )}

      {/* Progress & Download */}
      {jobStatus && (
        <div className="space-y-3 rounded-2xl border border-zinc-800 bg-zinc-950/80 p-4">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
            <span className="font-semibold text-zinc-200">
              {jobStatus.status === 'queued' && t.batchStatusQueued}
              {jobStatus.status === 'running' && t.batchStatusRunning}
              {jobStatus.status === 'completed' && t.batchStatusCompleted}
              {jobStatus.status === 'failed' && t.batchStatusFailed}
            </span>
            <div className="flex items-center gap-3 font-mono">
              <span className="text-emerald-400">
                {t.batchSucceeded}: {jobStatus.succeeded}
              </span>
              <span className="text-red-400">
                {t.batchFailed}: {jobStatus.failed}
              </span>
              <span className="text-indigo-300">
                {jobStatus.processed}/{jobStatus.total} ({jobStatus.progress_percent}%)
              </span>
            </div>
          </div>

          <div className="h-2.5 w-full overflow-hidden rounded-full bg-zinc-800">
            <div
              className="h-full rounded-full bg-gradient-to-r from-indigo-500 to-emerald-400 transition-all duration-300"
              style={{ width: `${jobStatus.progress_percent}%` }}
            />
          </div>

          {jobStatus.status === 'completed' && downloadUrl && (
            <a
              href={downloadUrl}
              download
              className="inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-semibold text-white transition hover:bg-emerald-500"
            >
              <Download className="h-4 w-4" />
              {t.batchDownloadZip}
            </a>
          )}
        </div>
      )}

      {/* File / Result List */}
      <div className="flex-1 overflow-y-auto rounded-xl border border-zinc-800/80 bg-zinc-950/50 p-3">
        {jobStatus && jobStatus.items.length > 0 ? (
          <div className="space-y-1.5">
            {jobStatus.items.map((item) => (
              <div
                key={item.index}
                className="flex items-center justify-between rounded-lg bg-zinc-900/80 px-3 py-2 text-xs"
              >
                <div className="flex items-center gap-2 truncate">
                  {item.success ? (
                    <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-400" />
                  ) : (
                    <XCircle className="h-4 w-4 shrink-0 text-red-400" />
                  )}
                  <span className="truncate text-zinc-200">{item.input_name}</span>
                  {item.output_name && (
                    <span className="text-zinc-500">→ {item.output_name}</span>
                  )}
                </div>
                <span className="shrink-0 font-mono text-[11px] text-zinc-400">
                  {item.success
                    ? `${Math.round(item.time_ms || 0)} ms`
                    : item.error || 'Error'}
                </span>
              </div>
            ))}
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
            {files.map((f, idx) => (
              <div
                key={`${f.name}-${idx}`}
                className="flex items-center justify-between rounded-lg bg-zinc-900/70 px-3 py-2 text-xs text-zinc-300"
              >
                <span className="truncate">{f.name}</span>
                {!isRunning && (
                  <button
                    onClick={() => setFiles((prev) => prev.filter((_, i) => i !== idx))}
                    className="ms-2 text-zinc-500 hover:text-red-400"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};