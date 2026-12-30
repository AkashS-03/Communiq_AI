import { Volume2 } from 'lucide-react';
import { formatDuration } from '@/utils/formatters';

interface AudioPlaybackCardProps {
  src: string;
  label?: string;
  durationSeconds?: number;
}

export function AudioPlaybackCard({
  src,
  label = 'Audio playback',
  durationSeconds,
}: AudioPlaybackCardProps) {
  return (
    <div className="mt-2.5 rounded-xl border border-slate-200/80 bg-white/90 p-2.5">
      <div className="mb-1.5 flex items-center justify-between text-[11px] font-medium text-slate-500">
        <span className="inline-flex items-center gap-1">
          <Volume2 className="h-3.5 w-3.5 text-indigo-500" />
          {label}
        </span>
        {durationSeconds !== undefined && (
          <span className="tabular-nums">{formatDuration(durationSeconds)}</span>
        )}
      </div>
      <audio src={src} controls className="h-8 w-full" aria-label={label} />
    </div>
  );
}
