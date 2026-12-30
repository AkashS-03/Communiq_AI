const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export function isValidEmail(email: string): boolean {
  return EMAIL_REGEX.test(email.trim());
}

export interface PasswordStrength {
  score: number; // 0 to 4
  label: 'Too weak' | 'Weak' | 'Fair' | 'Good' | 'Strong';
  barColor: string;
}

export function getPasswordStrength(password: string): PasswordStrength {
  if (!password) {
    return { score: 0, label: 'Too weak', barColor: 'bg-slate-200' };
  }
  let score = 0;
  if (password.length >= 8) score += 1;
  if (/[A-Z]/.test(password) && /[a-z]/.test(password)) score += 1;
  if (/\d/.test(password)) score += 1;
  if (/[^A-Za-z0-9]/.test(password)) score += 1;

  const map: Record<number, PasswordStrength> = {
    0: { score: 0, label: 'Too weak', barColor: 'bg-rose-500' },
    1: { score: 1, label: 'Weak', barColor: 'bg-rose-500' },
    2: { score: 2, label: 'Fair', barColor: 'bg-amber-500' },
    3: { score: 3, label: 'Good', barColor: 'bg-indigo-500' },
    4: { score: 4, label: 'Strong', barColor: 'bg-emerald-500' },
  };

  return map[score];
}

export function validatePassword(password: string): string | null {
  if (!password) return 'Password is required.';
  if (password.length < 8) return 'Password must be at least 8 characters.';
  return null;
}

export function validateRequired(value: string, fieldLabel: string): string | null {
  if (!value.trim()) return `${fieldLabel} is required.`;
  return null;
}
