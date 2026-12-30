import { MessageSquareText } from 'lucide-react';
import { cn } from '@/utils/formatters';

interface BrandLogoProps {
  size?: 'sm' | 'md' | 'lg';
  tone?: 'dark' | 'light';
  showTagline?: boolean;
}

export function BrandLogo({
  size = 'md',
  tone = 'dark',
  showTagline = false,
}: BrandLogoProps) {
  const iconBox =
    size === 'sm' ? 'h-8 w-8 rounded-lg' : size === 'lg' ? 'h-11 w-11 rounded-2xl' : 'h-9 w-9 rounded-xl';
  const iconSize = size === 'sm' ? 'h-4 w-4' : size === 'lg' ? 'h-6 w-6' : 'h-5 w-5';
  const textSize = size === 'sm' ? 'text-base' : size === 'lg' ? 'text-2xl' : 'text-lg';

  return (
    <div className="flex items-center gap-2.5">
      <div
        className={cn(
          'flex shrink-0 items-center justify-center bg-gradient-to-br from-indigo-600 to-violet-600 text-white shadow-sm',
          iconBox,
        )}
      >
        <MessageSquareText className={iconSize} />
      </div>
      <div className="min-w-0 leading-tight">
        <span
          className={cn(
            'block font-bold tracking-tight',
            textSize,
            tone === 'light' ? 'text-white' : 'text-slate-900',
          )}
          style={{ fontFamily: 'var(--font-display)' }}
        >
          Communiq<span className={tone === 'light' ? 'text-indigo-200' : 'text-indigo-600'}>AI</span>
        </span>
        {showTagline && (
          <span
            className={cn(
              'block text-[11px] font-medium',
              tone === 'light' ? 'text-indigo-200/90' : 'text-slate-500',
            )}
          >
            Communication Coach
          </span>
        )}
      </div>
    </div>
  );
}
