import type { ReactNode } from 'react';
import { AlertCircle, CheckCircle2, Info, AlertTriangle } from 'lucide-react';
import { cn } from '@/utils/formatters';

export type AlertVariant = 'info' | 'success' | 'warning' | 'error';

const styles: Record<AlertVariant, { box: string; icon: string }> = {
  info: { box: 'border-indigo-200 bg-indigo-50/70 text-indigo-900', icon: 'text-indigo-600' },
  success: { box: 'border-emerald-200 bg-emerald-50/70 text-emerald-900', icon: 'text-emerald-600' },
  warning: { box: 'border-amber-200 bg-amber-50/80 text-amber-900', icon: 'text-amber-600' },
  error: { box: 'border-rose-200 bg-rose-50/80 text-rose-900', icon: 'text-rose-600' },
};

export function Alert({
  variant = 'info',
  title,
  children,
  action,
  className,
}: {
  variant?: AlertVariant;
  title?: string;
  children: ReactNode;
  action?: ReactNode;
  className?: string;
}) {
  const Icon =
    variant === 'error'
      ? AlertCircle
      : variant === 'warning'
        ? AlertTriangle
        : variant === 'success'
          ? CheckCircle2
          : Info;

  return (
    <div
      role={variant === 'error' ? 'alert' : 'status'}
      className={cn(
        'flex flex-wrap items-start gap-3 rounded-xl border px-4 py-3 text-sm',
        styles[variant].box,
        className,
      )}
    >
      <Icon className={cn('mt-0.5 h-4.5 w-4.5 shrink-0', styles[variant].icon)} />
      <div className="min-w-0 flex-1">
        {title && <p className="font-semibold">{title}</p>}
        <div className={cn(title && 'mt-0.5 opacity-90')}>{children}</div>
      </div>
      {action && <div className="shrink-0">{action}</div>}
    </div>
  );
}
