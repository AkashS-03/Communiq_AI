import { Mic, Square, RotateCcw, Send, AlertCircle, Loader2, Volume2 } from 'lucide-react';
import { useAudioRecorder } from '@/hooks/useAudioRecorder';
import type { AudioUploadPayload } from '@/types';
import { Button, Badge } from '@/components/ui';
import { cn, formatDuration } from '@/utils/formatters';

interface AudioRecorderProps {
  onSubmit: (payload: AudioUploadPayload) => Promise<void> | void;
  isSubmitting?: boolean;
  submitLabel?: string;
  deviceId?: string;
  maxDurationSeconds?: number;
  uploadPrefix?: string;
  disabled?: boolean;
  compact?: boolean;
  helperText?: string;
}

export function AudioRecorder({
  onSubmit,
  isSubmitting = false,
  submitLabel = 'Send Recording',
  deviceId,
  maxDurationSeconds = 300,
  uploadPrefix = 'speech',
  disabled = false,
  compact = false,
  helperText,
}: AudioRecorderProps) {
  const {
    status,
    durationSeconds,
    audioUrl,
    error,
    levels,
    isSupported,
    startRecording,
    stopRecording,
    resetRecording,
    getUploadPayload,
  } = useAudioRecorder({ deviceId, maxDurationSeconds });

  const handleSend = async () => {
    const payload = getUploadPayload(uploadPrefix);
    if (!payload) return;
    await onSubmit(payload);
    resetRecording();
  };

  const statusMeta = {
    idle: { label: 'Ready to record', badge: 'default' as const },
    requesting: { label: 'Requesting microphone...', badge: 'info' as const },
    recording: { label: 'Recording live', badge: 'danger' as const },
    recorded: { label: 'Ready to submit', badge: 'success' as const },
    error: { label: 'Microphone issue', badge: 'danger' as const },
  }[status];

  return (
    <div
      className={cn(
        'rounded-2xl border bg-slate-50/80 transition-colors',
        status === 'recording' ? 'border-rose-300 bg-rose-50/40' : 'border-slate-200',
        compact ? 'p-4' : 'p-5 sm:p-6',
      )}
    >
      {/* Status header */}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2.5">
          <Badge variant={statusMeta.badge}>
            {status === 'recording' && (
              <span className="h-2 w-2 animate-pulse rounded-full bg-rose-600" />
            )}
            {statusMeta.label}
          </Badge>
          {(status === 'recording' || status === 'recorded') && (
            <span className="text-sm font-semibold text-slate-800 tabular-nums">
              {formatDuration(durationSeconds)}
              {status === 'recording' && (
                <span className="font-normal text-slate-400">
                  {' '}
                  / {formatDuration(maxDurationSeconds)}
                </span>
              )}
            </span>
          )}
        </div>
        {helperText && status === 'idle' && (
          <p className="text-xs text-slate-500">{helperText}</p>
        )}
      </div>

      {/* Unsupported / error banner */}
      {(!isSupported || error) && (
        <div
          role="alert"
          className="mt-3 flex items-start gap-2.5 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs text-rose-800"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
          <span>
            {error ??
              'Microphone recording is not supported in this browser. Try Chrome, Edge, or Firefox.'}
          </span>
        </div>
      )}

      {/* Waveform visualizer */}
      {(status === 'idle' || status === 'requesting' || status === 'recording') && (
        <div
          className={cn(
            'mt-4 flex items-center justify-center gap-1 rounded-xl bg-white/80 px-4 ring-1 ring-slate-200/70',
            compact ? 'h-14' : 'h-20',
          )}
          aria-hidden="true"
        >
          {levels.map((level, idx) => (
            <div
              key={idx}
              className={cn(
                'w-1.5 rounded-full transition-all duration-100',
                status === 'recording'
                  ? 'bg-gradient-to-t from-rose-500 to-indigo-500'
                  : 'bg-slate-200',
              )}
              style={{
                height: `${Math.max(12, Math.round(level * 100))}%`,
              }}
            />
          ))}
        </div>
      )}

      {/* Playback preview when recorded */}
      {status === 'recorded' && audioUrl && (
        <div className="mt-4 rounded-xl border border-slate-200 bg-white p-3.5">
          <div className="mb-2 flex items-center justify-between text-xs font-medium text-slate-600">
            <span className="inline-flex items-center gap-1.5">
              <Volume2 className="h-3.5 w-3.5 text-indigo-600" />
              Preview your recorded answer
            </span>
            <span className="tabular-nums text-slate-500">
              {formatDuration(durationSeconds)}
            </span>
          </div>
          <audio
            src={audioUrl}
            controls
            className="h-9 w-full"
            aria-label="Recorded audio playback preview"
          />
        </div>
      )}

      {/* Controls */}
      <div className="mt-4 flex flex-wrap items-center justify-center gap-3 sm:justify-between">
        <div className="flex items-center gap-2.5">
          {(status === 'idle' || status === 'error') && (
            <button
              type="button"
              onClick={startRecording}
              disabled={disabled || isSubmitting || !isSupported}
              className="group relative inline-flex h-11 items-center gap-2.5 rounded-xl bg-indigo-600 px-5 text-sm font-semibold text-white shadow-sm transition-all hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
              aria-label="Start microphone recording"
            >
              <Mic className="h-4.5 w-4.5" />
              Start Recording
            </button>
          )}

          {status === 'requesting' && (
            <Button disabled isLoading loadingText="Allow microphone...">
              Allow microphone...
            </Button>
          )}

          {status === 'recording' && (
            <button
              type="button"
              onClick={stopRecording}
              className="relative inline-flex h-11 items-center gap-2.5 rounded-xl bg-rose-600 px-5 text-sm font-semibold text-white shadow-sm transition-colors hover:bg-rose-700"
              aria-label="Stop microphone recording"
            >
              <span
                aria-hidden="true"
                className="animate-pulse-ring absolute inset-0 rounded-xl bg-rose-500"
              />
              <Square className="relative h-4 w-4 fill-current" />
              <span className="relative">Stop Recording</span>
            </button>
          )}

          {status === 'recorded' && (
            <>
              <Button
                variant="outline"
                onClick={resetRecording}
                disabled={isSubmitting}
                leftIcon={<RotateCcw className="h-4 w-4" />}
              >
                Re-record
              </Button>
              <Button
                variant="primary"
                onClick={handleSend}
                isLoading={isSubmitting}
                loadingText="Uploading & transcribing..."
                leftIcon={<Send className="h-4 w-4" />}
              >
                {submitLabel}
              </Button>
            </>
          )}
        </div>

        {isSubmitting && (
          <div className="flex items-center gap-2 text-xs font-medium text-indigo-700">
            <Loader2 className="h-3.5 w-3.5 animate-spin" />
            Sending audio to backend service...
          </div>
        )}

        {status === 'idle' && !isSubmitting && (
          <span className="text-xs text-slate-400">
            Audio is sent to the backend for transcription & feedback.
          </span>
        )}
      </div>
    </div>
  );
}
