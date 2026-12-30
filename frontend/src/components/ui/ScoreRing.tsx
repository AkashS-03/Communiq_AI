import { cn, getScoreColorClasses, getScoreLabel } from '@/utils/formatters';

interface ScoreRingProps {
  score: number;
  size?: number;
  strokeWidth?: number;
  label?: string;
  showTier?: boolean;
}

export function ScoreRing({
  score,
  size = 132,
  strokeWidth = 10,
  label = 'Overall',
  showTier = true,
}: ScoreRingProps) {
  const clamped = Math.max(0, Math.min(100, Math.round(score)));
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (clamped / 100) * circumference;
  const colors = getScoreColorClasses(clamped);

  return (
    <div className="flex flex-col items-center">
      <div className="relative" style={{ width: size, height: size }}>
        <svg width={size} height={size} className="-rotate-90" aria-hidden="true">
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke="#e2e8f0"
            strokeWidth={strokeWidth}
          />
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke={colors.ring}
            strokeWidth={strokeWidth}
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            className="transition-all duration-700 ease-out"
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
          <span
            className="text-3xl font-extrabold text-slate-900 tabular-nums"
            style={{ fontFamily: 'var(--font-display)' }}
          >
            {clamped}
          </span>
          <span className="text-[11px] font-medium tracking-wide text-slate-500 uppercase">
            {label}
          </span>
        </div>
      </div>
      {showTier && (
        <span
          className={cn(
            'mt-2 rounded-full border px-2.5 py-0.5 text-xs font-semibold',
            colors.bg,
            colors.text,
            colors.border,
          )}
        >
          {getScoreLabel(clamped)}
        </span>
      )}
    </div>
  );
}
