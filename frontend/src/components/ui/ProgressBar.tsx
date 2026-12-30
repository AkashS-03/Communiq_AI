import { cn, getScoreColorClasses } from '@/utils/formatters';

interface ProgressBarProps {
  label: string;
  value: number;
  max?: number;
  suffix?: string;
  sublabel?: string;
  autoColor?: boolean;
  colorClass?: string;
}

export function ProgressBar({
  label,
  value,
  max = 100,
  suffix = '/100',
  sublabel,
  autoColor = true,
  colorClass,
}: ProgressBarProps) {
  const pct = Math.max(0, Math.min(100, (value / max) * 100));
  const barColor =
    colorClass ?? (autoColor ? getScoreColorClasses(pct).bar : 'bg-indigo-600');

  return (
    <div className="space-y-1.5">
      <div className="flex items-baseline justify-between gap-2">
        <div>
          <span className="text-sm font-semibold text-slate-800">{label}</span>
          {sublabel && <span className="ml-2 text-xs text-slate-500">{sublabel}</span>}
        </div>
        <span className="text-sm font-bold text-slate-900 tabular-nums">
          {Math.round(value)}
          <span className="font-normal text-slate-400">{suffix}</span>
        </span>
      </div>
      <div
        className="h-2.5 w-full overflow-hidden rounded-full bg-slate-100"
        role="progressbar"
        aria-valuenow={Math.round(value)}
        aria-valuemin={0}
        aria-valuemax={max}
        aria-label={label}
      >
        <div
          className={cn('h-full rounded-full transition-all duration-500 ease-out', barColor)}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}
