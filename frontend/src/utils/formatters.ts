export function formatDuration(totalSeconds: number): string {
  const safe = Math.max(0, Math.round(totalSeconds));
  const mins = Math.floor(safe / 60);
  const secs = safe % 60;
  return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
}

export function formatMinutesLabel(totalSeconds: number): string {
  const mins = Math.round(totalSeconds / 60);
  if (mins < 1) return `${Math.max(1, Math.round(totalSeconds))}s`;
  if (mins < 60) return `${mins} min`;
  const hrs = Math.floor(mins / 60);
  const rem = mins % 60;
  return rem === 0 ? `${hrs}h` : `${hrs}h ${rem}m`;
}

export function formatDate(isoDate: string): string {
  const date = new Date(isoDate);
  if (Number.isNaN(date.getTime())) return isoDate;
  return date.toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  });
}

export function formatShortDate(isoDate: string): string {
  const date = new Date(isoDate);
  if (Number.isNaN(date.getTime())) return isoDate;
  return date.toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
  });
}

export function formatRelativeTime(isoDate: string): string {
  const date = new Date(isoDate);
  const diffMs = Date.now() - date.getTime();
  if (Number.isNaN(diffMs)) return '';
  const diffMins = Math.floor(diffMs / 60000);
  if (diffMins < 1) return 'Just now';
  if (diffMins < 60) return `${diffMins}m ago`;
  const diffHours = Math.floor(diffMins / 60);
  if (diffHours < 24) return `${diffHours}h ago`;
  const diffDays = Math.floor(diffHours / 24);
  if (diffDays === 1) return 'Yesterday';
  if (diffDays < 7) return `${diffDays} days ago`;
  return formatDate(isoDate);
}

export function getInitials(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return 'U';
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
}

export function getScoreLabel(score: number): string {
  if (score >= 90) return 'Excellent';
  if (score >= 80) return 'Strong';
  if (score >= 70) return 'Good';
  if (score >= 60) return 'Developing';
  return 'Needs Practice';
}

export function getScoreColorClasses(score: number): {
  text: string;
  bg: string;
  bar: string;
  ring: string;
  border: string;
} {
  if (score >= 85) {
    return {
      text: 'text-emerald-700',
      bg: 'bg-emerald-50',
      bar: 'bg-emerald-500',
      ring: '#10b981',
      border: 'border-emerald-200',
    };
  }
  if (score >= 75) {
    return {
      text: 'text-indigo-700',
      bg: 'bg-indigo-50',
      bar: 'bg-indigo-500',
      ring: '#4f46e5',
      border: 'border-indigo-200',
    };
  }
  if (score >= 65) {
    return {
      text: 'text-amber-700',
      bg: 'bg-amber-50',
      bar: 'bg-amber-500',
      ring: '#f59e0b',
      border: 'border-amber-200',
    };
  }
  return {
    text: 'text-rose-700',
    bg: 'bg-rose-50',
    bar: 'bg-rose-500',
    ring: '#f43f5e',
    border: 'border-rose-200',
  };
}

export function formatSignedDelta(delta: number, suffix = ''): string {
  if (delta > 0) return `+${delta}${suffix}`;
  if (delta < 0) return `${delta}${suffix}`;
  return `0${suffix}`;
}

export function cn(...classes: Array<string | false | null | undefined>): string {
  return classes.filter(Boolean).join(' ');
}
