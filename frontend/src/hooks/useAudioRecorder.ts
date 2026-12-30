import { useCallback, useEffect, useRef, useState } from 'react';
import type { AudioUploadPayload } from '@/types';

export type RecordingStatus =
  | 'idle'
  | 'requesting'
  | 'recording'
  | 'recorded'
  | 'error';

export interface UseAudioRecorderOptions {
  deviceId?: string;
  maxDurationSeconds?: number;
}

export interface UseAudioRecorderReturn {
  status: RecordingStatus;
  durationSeconds: number;
  audioUrl: string | null;
  audioBlob: Blob | null;
  mimeType: string;
  error: string | null;
  levels: number[];
  isSupported: boolean;
  startRecording: () => Promise<void>;
  stopRecording: () => void;
  resetRecording: () => void;
  getUploadPayload: (prefix?: string) => AudioUploadPayload | null;
}

const BAR_COUNT = 24;

function pickSupportedMimeType(): string {
  if (typeof MediaRecorder === 'undefined') return '';
  const candidates = [
    'audio/webm;codecs=opus',
    'audio/webm',
    'audio/mp4',
    'audio/ogg;codecs=opus',
    'audio/ogg',
  ];
  return candidates.find((type) => MediaRecorder.isTypeSupported(type)) ?? '';
}

function getFileExtension(mimeType: string): string {
  if (mimeType.includes('mp4')) return 'm4a';
  if (mimeType.includes('ogg')) return 'ogg';
  if (mimeType.includes('wav')) return 'wav';
  return 'webm';
}

export function useAudioRecorder(
  options: UseAudioRecorderOptions = {},
): UseAudioRecorderReturn {
  const { deviceId, maxDurationSeconds = 300 } = options;

  const isSupported =
    typeof navigator !== 'undefined' &&
    Boolean(navigator.mediaDevices?.getUserMedia) &&
    typeof MediaRecorder !== 'undefined';

  const [status, setStatus] = useState<RecordingStatus>('idle');
  const [durationSeconds, setDurationSeconds] = useState(0);
  const [audioUrl, setAudioUrl] = useState<string | null>(null);
  const [audioBlob, setAudioBlob] = useState<Blob | null>(null);
  const [mimeType, setMimeType] = useState<string>('audio/webm');
  const [error, setError] = useState<string | null>(null);
  const [levels, setLevels] = useState<number[]>(() => Array(BAR_COUNT).fill(0.08));

  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const chunksRef = useRef<BlobPart[]>([]);
  const timerRef = useRef<number | null>(null);
  const audioCtxRef = useRef<AudioContext | null>(null);
  const rafRef = useRef<number | null>(null);
  const startedAtRef = useRef<number>(0);
  const audioUrlRef = useRef<string | null>(null);

  const cleanupMedia = useCallback(() => {
    if (timerRef.current !== null) {
      window.clearInterval(timerRef.current);
      timerRef.current = null;
    }
    if (rafRef.current !== null) {
      window.cancelAnimationFrame(rafRef.current);
      rafRef.current = null;
    }
    if (audioCtxRef.current) {
      audioCtxRef.current.close().catch(() => undefined);
      audioCtxRef.current = null;
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    setLevels(Array(BAR_COUNT).fill(0.08));
  }, []);

  const revokeCurrentUrl = useCallback(() => {
    if (audioUrlRef.current) {
      URL.revokeObjectURL(audioUrlRef.current);
      audioUrlRef.current = null;
    }
  }, []);

  useEffect(() => {
    return () => {
      if (
        mediaRecorderRef.current &&
        mediaRecorderRef.current.state !== 'inactive'
      ) {
        try {
          mediaRecorderRef.current.stop();
        } catch {
          // Ignore teardown error
        }
      }
      cleanupMedia();
      revokeCurrentUrl();
    };
  }, [cleanupMedia, revokeCurrentUrl]);

  const stopRecording = useCallback(() => {
    const recorder = mediaRecorderRef.current;
    if (recorder && recorder.state !== 'inactive') {
      recorder.stop();
    }
  }, []);

  const startRecording = useCallback(async () => {
    if (!isSupported) {
      setError(
        'Your browser does not support microphone recording. Please use a modern browser such as Chrome, Edge, or Firefox.',
      );
      setStatus('error');
      return;
    }

    setError(null);
    revokeCurrentUrl();
    setAudioUrl(null);
    setAudioBlob(null);
    setDurationSeconds(0);
    setStatus('requesting');

    try {
      const constraints: MediaStreamConstraints = {
        audio:
          deviceId && deviceId !== 'default'
            ? { deviceId: { exact: deviceId }, echoCancellation: true, noiseSuppression: true }
            : { echoCancellation: true, noiseSuppression: true },
      };

      const stream = await navigator.mediaDevices.getUserMedia(constraints);
      streamRef.current = stream;

      // Setup live waveform visualizer using Web Audio API
      try {
        const AudioContextClass =
          window.AudioContext ||
          (window as unknown as { webkitAudioContext: typeof AudioContext })
            .webkitAudioContext;
        if (AudioContextClass) {
          const ctx = new AudioContextClass();
          audioCtxRef.current = ctx;
          const source = ctx.createMediaStreamSource(stream);
          const analyser = ctx.createAnalyser();
          analyser.fftSize = 64;
          source.connect(analyser);
          const data = new Uint8Array(analyser.frequencyBinCount);

          const tick = () => {
            analyser.getByteFrequencyData(data);
            const next: number[] = [];
            for (let i = 0; i < BAR_COUNT; i += 1) {
              const idx = Math.floor((i / BAR_COUNT) * data.length);
              const normalized = Math.max(0.1, (data[idx] ?? 0) / 255);
              next.push(normalized);
            }
            setLevels(next);
            rafRef.current = window.requestAnimationFrame(tick);
          };
          tick();
        }
      } catch {
        // Visualizer is progressive enhancement only
      }

      const preferredMime = pickSupportedMimeType();
      const recorder = preferredMime
        ? new MediaRecorder(stream, { mimeType: preferredMime })
        : new MediaRecorder(stream);

      chunksRef.current = [];
      const activeMime = recorder.mimeType || preferredMime || 'audio/webm';
      setMimeType(activeMime);

      recorder.ondataavailable = (event: BlobEvent) => {
        if (event.data && event.data.size > 0) {
          chunksRef.current.push(event.data);
        }
      };

      recorder.onstop = () => {
        const finalDuration = Math.max(
          1,
          Math.round((Date.now() - startedAtRef.current) / 1000),
        );
        const blob = new Blob(chunksRef.current, { type: activeMime });
        const url = URL.createObjectURL(blob);
        audioUrlRef.current = url;
        setAudioBlob(blob);
        setAudioUrl(url);
        setDurationSeconds(finalDuration);
        setStatus('recorded');
        cleanupMedia();
      };

      recorder.onerror = () => {
        setError('An error occurred while recording audio. Please try again.');
        setStatus('error');
        cleanupMedia();
      };

      mediaRecorderRef.current = recorder;
      startedAtRef.current = Date.now();
      recorder.start(200);
      setStatus('recording');

      timerRef.current = window.setInterval(() => {
        const elapsed = Math.floor((Date.now() - startedAtRef.current) / 1000);
        setDurationSeconds(elapsed);
        if (elapsed >= maxDurationSeconds) {
          stopRecording();
        }
      }, 250);
    } catch (err) {
      cleanupMedia();
      setStatus('error');
      if (err instanceof DOMException) {
        if (err.name === 'NotAllowedError' || err.name === 'PermissionDeniedError') {
          setError(
            'Microphone permission was denied. Allow microphone access in your browser address bar and try again.',
          );
          return;
        }
        if (err.name === 'NotFoundError' || err.name === 'DevicesNotFoundError') {
          setError('No microphone detected. Connect a microphone and retry.');
          return;
        }
        if (err.name === 'NotReadableError') {
          setError(
            'Your microphone is currently in use by another application.',
          );
          return;
        }
      }
      setError('Could not access the microphone. Check browser permissions and retry.');
    }
  }, [cleanupMedia, deviceId, isSupported, maxDurationSeconds, revokeCurrentUrl, stopRecording]);

  const resetRecording = useCallback(() => {
    if (
      mediaRecorderRef.current &&
      mediaRecorderRef.current.state !== 'inactive'
    ) {
      try {
        mediaRecorderRef.current.stop();
      } catch {
        // ignore
      }
    }
    cleanupMedia();
    revokeCurrentUrl();
    chunksRef.current = [];
    setAudioBlob(null);
    setAudioUrl(null);
    setDurationSeconds(0);
    setError(null);
    setStatus('idle');
  }, [cleanupMedia, revokeCurrentUrl]);

  const getUploadPayload = useCallback(
    (prefix = 'recording'): AudioUploadPayload | null => {
      if (!audioBlob) return null;
      const ext = getFileExtension(mimeType);
      return {
        audioBlob,
        filename: `${prefix}-${Date.now()}.${ext}`,
        durationSeconds: Math.max(1, durationSeconds),
        mimeType,
      };
    },
    [audioBlob, durationSeconds, mimeType],
  );

  return {
    status,
    durationSeconds,
    audioUrl,
    audioBlob,
    mimeType,
    error,
    levels,
    isSupported,
    startRecording,
    stopRecording,
    resetRecording,
    getUploadPayload,
  };
}
