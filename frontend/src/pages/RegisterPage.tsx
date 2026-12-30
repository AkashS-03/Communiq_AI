import { useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Eye, EyeOff, Lock, Mail, User, Briefcase, ArrowRight } from 'lucide-react';
import { AuthLayout } from '@/components/layout/AuthLayout';
import { Alert, Button, Input, Select } from '@/components/ui';
import { useAuth } from '@/context/AuthContext';
import { useToast } from '@/context/ToastContext';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { normalizeApiError } from '@/services/httpClient';
import type { ProficiencyLevel } from '@/types';
import { getPasswordStrength, isValidEmail, validatePassword } from '@/utils/validators';
import { cn } from '@/utils/formatters';

const PROFICIENCY_OPTIONS = [
  { value: 'Beginner', label: 'Beginner' },
  { value: 'Intermediate', label: 'Intermediate' },
  { value: 'Upper-Intermediate', label: 'Upper-Intermediate' },
  { value: 'Advanced', label: 'Advanced' },
];

export function RegisterPage() {
  useDocumentTitle('Create Account');
  const { register } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [targetRole, setTargetRole] = useState('');
  const [proficiencyLevel, setProficiencyLevel] =
    useState<ProficiencyLevel>('Intermediate');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [acceptedTerms, setAcceptedTerms] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [apiError, setApiError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [isSubmitting, setIsSubmitting] = useState(false);

  const strength = getPasswordStrength(password);

  const validate = () => {
    const errs: Record<string, string> = {};
    if (!fullName.trim()) errs.fullName = 'Full name is required.';
    if (!email.trim()) errs.email = 'Email address is required.';
    else if (!isValidEmail(email)) errs.email = 'Enter a valid email address.';
    const pwErr = validatePassword(password);
    if (pwErr) errs.password = pwErr;
    if (confirmPassword !== password) errs.confirmPassword = 'Passwords do not match.';
    if (!acceptedTerms) errs.terms = 'Please accept the terms to continue.';
    setFieldErrors(errs);
    return Object.keys(errs).length === 0;
  };

  const clearErr = (key: string) => {
    if (fieldErrors[key]) {
      setFieldErrors((prev) => {
        const copy = { ...prev };
        delete copy[key];
        return copy;
      });
    }
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setApiError(null);
    if (!validate()) return;

    setIsSubmitting(true);
    try {
      await register({
        fullName,
        email,
        password,
        targetRole: targetRole.trim() || 'Professional Communicator',
        proficiencyLevel,
      });
      showToast({
        variant: 'success',
        title: 'Account created',
        message: 'Welcome to CommuniqAI! Your dashboard is ready.',
      });
      navigate('/dashboard', { replace: true });
    } catch (err) {
      setApiError(normalizeApiError(err).message);
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <AuthLayout
      title="Create your account"
      subtitle="Start practicing realistic conversations and structured mock interviews."
      footer={
        <>
          Already have an account?{' '}
          <Link to="/login" className="font-semibold text-indigo-600 hover:text-indigo-700">
            Sign in
          </Link>
        </>
      }
    >
      <form onSubmit={handleSubmit} noValidate className="space-y-4">
        {apiError && (
          <Alert variant="error" title="Registration failed">
            {apiError}
          </Alert>
        )}

        <Input
          label="Full name"
          name="fullName"
          autoComplete="name"
          placeholder="Ananya Sharma"
          value={fullName}
          onChange={(e) => {
            setFullName(e.target.value);
            clearErr('fullName');
          }}
          error={fieldErrors.fullName}
          leftIcon={<User className="h-4 w-4" />}
          required
        />

        <Input
          label="Email address"
          type="email"
          name="email"
          autoComplete="email"
          placeholder="you@example.com"
          value={email}
          onChange={(e) => {
            setEmail(e.target.value);
            clearErr('email');
          }}
          error={fieldErrors.email}
          leftIcon={<Mail className="h-4 w-4" />}
          required
        />

        <div className="grid gap-4 sm:grid-cols-2">
          <Input
            label="Target role"
            name="targetRole"
            placeholder="e.g. Product Analyst"
            value={targetRole}
            onChange={(e) => setTargetRole(e.target.value)}
            leftIcon={<Briefcase className="h-4 w-4" />}
          />
          <Select
            label="Current level"
            name="proficiencyLevel"
            options={PROFICIENCY_OPTIONS}
            value={proficiencyLevel}
            onChange={(e) => setProficiencyLevel(e.target.value as ProficiencyLevel)}
          />
        </div>

        <div>
          <Input
            label="Password"
            type={showPassword ? 'text' : 'password'}
            name="password"
            autoComplete="new-password"
            placeholder="At least 8 characters"
            value={password}
            onChange={(e) => {
              setPassword(e.target.value);
              clearErr('password');
            }}
            error={fieldErrors.password}
            leftIcon={<Lock className="h-4 w-4" />}
            rightSlot={
              <button
                type="button"
                onClick={() => setShowPassword((prev) => !prev)}
                className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-600"
                aria-label={showPassword ? 'Hide password' : 'Show password'}
              >
                {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </button>
            }
            required
          />
          {password && (
            <div className="mt-2 space-y-1">
              <div className="flex gap-1">
                {[1, 2, 3, 4].map((segment) => (
                  <div
                    key={segment}
                    className={cn(
                      'h-1.5 flex-1 rounded-full transition-colors',
                      segment <= strength.score ? strength.barColor : 'bg-slate-200',
                    )}
                  />
                ))}
              </div>
              <p className="text-[11px] font-medium text-slate-500">
                Password strength: <span className="text-slate-700">{strength.label}</span>
              </p>
            </div>
          )}
        </div>

        <Input
          label="Confirm password"
          type={showPassword ? 'text' : 'password'}
          name="confirmPassword"
          autoComplete="new-password"
          placeholder="Re-enter your password"
          value={confirmPassword}
          onChange={(e) => {
            setConfirmPassword(e.target.value);
            clearErr('confirmPassword');
          }}
          error={fieldErrors.confirmPassword}
          leftIcon={<Lock className="h-4 w-4" />}
          required
        />

        <div>
          <label className="flex cursor-pointer items-start gap-2.5 text-xs text-slate-600">
            <input
              type="checkbox"
              checked={acceptedTerms}
              onChange={(e) => {
                setAcceptedTerms(e.target.checked);
                clearErr('terms');
              }}
              className="mt-0.5 h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
            />
            <span>
              I agree to use audio recordings strictly for communication coaching and accept
              the platform terms of service.
            </span>
          </label>
          {fieldErrors.terms && (
            <p role="alert" className="mt-1 text-xs font-medium text-rose-600">
              {fieldErrors.terms}
            </p>
          )}
        </div>

        <Button
          type="submit"
          fullWidth
          size="lg"
          isLoading={isSubmitting}
          loadingText="Creating account..."
          rightIcon={<ArrowRight className="h-4 w-4" />}
        >
          Create account
        </Button>
      </form>
    </AuthLayout>
  );
}
