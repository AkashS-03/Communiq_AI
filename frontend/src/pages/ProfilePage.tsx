import { useEffect, useState, type FormEvent } from 'react';
import {
  CheckCircle2,
  Database,
  Flame,
  KeyRound,
  Mic,
  Save,
  ShieldCheck,
} from 'lucide-react';
import { PageHeader } from '@/components/layout/PageHeader';
import {
  Alert,
  Avatar,
  Badge,
  Button,
  Card,
  CardHeader,
  Input,
  Select,
  Textarea,
} from '@/components/ui';
import { AudioRecorder } from '@/components/speaking/AudioRecorder';
import { useAuth } from '@/context/AuthContext';
import { useToast } from '@/context/ToastContext';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { communiqApi, isMockApiEnabled } from '@/services/communiqApi';
import { API_BASE_URL, normalizeApiError } from '@/services/httpClient';
import type { ProficiencyLevel, UserPreferences } from '@/types';
import { formatDate } from '@/utils/formatters';
import { validatePassword } from '@/utils/validators';

const PROFICIENCY_OPTIONS = [
  { value: 'Beginner', label: 'Beginner' },
  { value: 'Intermediate', label: 'Intermediate' },
  { value: 'Upper-Intermediate', label: 'Upper-Intermediate' },
  { value: 'Advanced', label: 'Advanced' },
];

export function ProfilePage() {
  useDocumentTitle('User Profile');
  const { user, updateProfile } = useAuth();
  const { showToast } = useToast();

  const [fullName, setFullName] = useState(user?.fullName ?? '');
  const [targetRole, setTargetRole] = useState(user?.targetRole ?? '');
  const [proficiencyLevel, setProficiencyLevel] = useState<ProficiencyLevel>(
    user?.proficiencyLevel ?? 'Intermediate',
  );
  const [weeklyGoalSessions, setWeeklyGoalSessions] = useState(
    String(user?.weeklyGoalSessions ?? 5),
  );
  const [bio, setBio] = useState(user?.bio ?? '');
  const [preferences, setPreferences] = useState<UserPreferences>(
    user?.preferences ?? {
      emailNotifications: true,
      weeklySummary: true,
      autoPlayCoachReplies: false,
      showLiveTranscript: true,
      highContrastFocus: false,
      preferredAudioDeviceId: 'default',
    },
  );

  const [audioDevices, setAudioDevices] = useState<Array<{ value: string; label: string }>>([
    { value: 'default', label: 'System Default Microphone' },
  ]);

  const [savingProfile, setSavingProfile] = useState(false);
  const [profileError, setProfileError] = useState<string | null>(null);

  // Password state
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [savingPassword, setSavingPassword] = useState(false);
  const [passwordError, setPasswordError] = useState<string | null>(null);

  useEffect(() => {
    if (!navigator.mediaDevices?.enumerateDevices) return;
    navigator.mediaDevices
      .enumerateDevices()
      .then((devices) => {
        const mics = devices
          .filter((d) => d.kind === 'audioinput')
          .map((d, idx) => ({
            value: d.deviceId || `mic-${idx}`,
            label: d.label || `Microphone ${idx + 1}`,
          }));
        if (mics.length > 0) {
          setAudioDevices([
            { value: 'default', label: 'System Default Microphone' },
            ...mics,
          ]);
        }
      })
      .catch(() => undefined);
  }, []);

  const handleSaveProfile = async (e: FormEvent) => {
    e.preventDefault();
    setProfileError(null);
    if (!fullName.trim()) {
      setProfileError('Full name cannot be empty.');
      return;
    }

    setSavingProfile(true);
    try {
      await updateProfile({
        fullName: fullName.trim(),
        targetRole: targetRole.trim(),
        proficiencyLevel,
        weeklyGoalSessions: Math.max(1, Math.min(20, Number(weeklyGoalSessions) || 5)),
        bio: bio.trim(),
        preferences,
      });
      showToast({
        variant: 'success',
        title: 'Profile updated',
        message: 'Your personal goals and preferences were saved.',
      });
    } catch (err) {
      setProfileError(normalizeApiError(err).message);
    } finally {
      setSavingProfile(false);
    }
  };

  const handleChangePassword = async (e: FormEvent) => {
    e.preventDefault();
    setPasswordError(null);
    if (!currentPassword) {
      setPasswordError('Enter your current password.');
      return;
    }
    const errMsg = validatePassword(newPassword);
    if (errMsg) {
      setPasswordError(errMsg);
      return;
    }
    if (newPassword !== confirmPassword) {
      setPasswordError('New passwords do not match.');
      return;
    }

    setSavingPassword(true);
    try {
      await communiqApi.changePassword({ currentPassword, newPassword });
      setCurrentPassword('');
      setNewPassword('');
      setConfirmPassword('');
      showToast({
        variant: 'success',
        title: 'Password updated',
        message: 'Your account password has been changed.',
      });
    } catch (err) {
      setPasswordError(normalizeApiError(err).message);
    } finally {
      setSavingPassword(false);
    }
  };

  const togglePref = (key: keyof Omit<UserPreferences, 'preferredAudioDeviceId'>) => {
    setPreferences((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  if (!user) return null;

  return (
    <div className="space-y-6">
      <PageHeader
        title="User Profile & Settings"
        description="Manage your learning goals, microphone preferences, notifications, and account security."
      />

      {/* Profile Hero Banner */}
      <Card className="flex flex-col gap-5 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-4">
          <Avatar name={user.fullName} size="xl" />
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="text-xl font-extrabold text-slate-900">{user.fullName}</h2>
              <Badge variant="brand">{user.proficiencyLevel}</Badge>
            </div>
            <p className="text-sm text-slate-600">{user.email}</p>
            <p className="mt-1 text-xs text-slate-500">
              Target role: <strong className="text-slate-700">{user.targetRole}</strong> • Member since{' '}
              {formatDate(user.createdAt)}
            </p>
          </div>
        </div>
        <div className="flex flex-wrap gap-3">
          <div className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-2.5 text-center">
            <p className="inline-flex items-center gap-1 text-lg font-extrabold text-amber-700 tabular-nums">
              <Flame className="h-4 w-4" />
              {user.streakDays}
            </p>
            <p className="text-[11px] font-medium text-amber-800">Day streak</p>
          </div>
          <div className="rounded-xl border border-indigo-200 bg-indigo-50 px-4 py-2.5 text-center">
            <p className="text-lg font-extrabold text-indigo-700 tabular-nums">
              {user.totalMinutesPracticed}m
            </p>
            <p className="text-[11px] font-medium text-indigo-800">Practiced</p>
          </div>
        </div>
      </Card>

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Editable Profile Form */}
        <form onSubmit={handleSaveProfile} className="space-y-6 lg:col-span-7">
          <Card>
            <CardHeader
              title="Personal Information"
              subtitle="Keep your goals current so practice recommendations stay aligned."
            />

            {profileError && (
              <Alert variant="error" className="mt-4">
                {profileError}
              </Alert>
            )}

            <div className="mt-5 space-y-4">
              <div className="grid gap-4 sm:grid-cols-2">
                <Input
                  label="Full name"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  required
                />
                <Input
                  label="Email address"
                  value={user.email}
                  disabled
                  helperText="Email changes are managed via backend support."
                />
              </div>

              <div className="grid gap-4 sm:grid-cols-3">
                <div className="sm:col-span-1">
                  <Input
                    label="Target role"
                    value={targetRole}
                    onChange={(e) => setTargetRole(e.target.value)}
                  />
                </div>
                <Select
                  label="Proficiency level"
                  options={PROFICIENCY_OPTIONS}
                  value={proficiencyLevel}
                  onChange={(e) =>
                    setProficiencyLevel(e.target.value as ProficiencyLevel)
                  }
                />
                <Input
                  label="Weekly session goal"
                  type="number"
                  min={1}
                  max={20}
                  value={weeklyGoalSessions}
                  onChange={(e) => setWeeklyGoalSessions(e.target.value)}
                />
              </div>

              <Textarea
                label="Learning focus / bio"
                rows={3}
                value={bio}
                onChange={(e) => setBio(e.target.value)}
                placeholder="Share what communication skills you want to strengthen..."
              />
            </div>
          </Card>

          <Card>
            <CardHeader
              title="Preferences & Accessibility"
              subtitle="Customize notifications and speaking interface behavior."
            />
            <div className="mt-4 divide-y divide-slate-100">
              {(
                [
                  {
                    key: 'emailNotifications',
                    title: 'Email reminders',
                    desc: 'Receive gentle nudges to keep your practice streak active.',
                  },
                  {
                    key: 'weeklySummary',
                    title: 'Weekly progress digest',
                    desc: 'Get a summary of score trends every Monday.',
                  },
                  {
                    key: 'showLiveTranscript',
                    title: 'Display transcripts automatically',
                    desc: 'Show backend-returned speech transcripts inside session threads.',
                  },
                  {
                    key: 'autoPlayCoachReplies',
                    title: 'Auto-play coach audio replies',
                    desc: 'Play synthesized replies when provided by the backend API.',
                  },
                ] as const
              ).map((item) => (
                <label
                  key={item.key}
                  className="flex cursor-pointer items-center justify-between gap-4 py-3.5"
                >
                  <div>
                    <p className="text-sm font-semibold text-slate-800">{item.title}</p>
                    <p className="text-xs text-slate-500">{item.desc}</p>
                  </div>
                  <input
                    type="checkbox"
                    checked={preferences[item.key]}
                    onChange={() => togglePref(item.key)}
                    className="h-4.5 w-4.5 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
                  />
                </label>
              ))}
            </div>

            <div className="mt-4 border-t border-slate-100 pt-4">
              <Select
                label="Preferred microphone"
                options={audioDevices}
                value={preferences.preferredAudioDeviceId}
                onChange={(e) =>
                  setPreferences((p) => ({
                    ...p,
                    preferredAudioDeviceId: e.target.value,
                  }))
                }
                helperText="Grant microphone permission in your browser to see device names."
              />
            </div>

            <div className="mt-5 flex justify-end">
              <Button
                type="submit"
                isLoading={savingProfile}
                loadingText="Saving changes..."
                leftIcon={<Save className="h-4 w-4" />}
              >
                Save Profile & Preferences
              </Button>
            </div>
          </Card>
        </form>

        {/* Right Column: Mic Check, Password, API Status */}
        <div className="space-y-6 lg:col-span-5">
          <Card>
            <CardHeader
              title="Microphone Check"
              subtitle="Test recording & playback locally before starting an interview."
            />
            <div className="mt-4">
              <AudioRecorder
                compact
                deviceId={preferences.preferredAudioDeviceId}
                submitLabel="Confirm Mic Works"
                uploadPrefix="mic-check"
                onSubmit={() => {
                  showToast({
                    variant: 'success',
                    title: 'Microphone verified',
                    message: 'Your audio capture and playback are working properly.',
                  });
                }}
              />
            </div>
          </Card>

          <Card>
            <CardHeader
              title="Change Password"
              subtitle="Update your account security credentials."
            />
            <form onSubmit={handleChangePassword} className="mt-4 space-y-3.5">
              {passwordError && <Alert variant="error">{passwordError}</Alert>}
              <Input
                label="Current password"
                type="password"
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                leftIcon={<KeyRound className="h-4 w-4" />}
              />
              <Input
                label="New password"
                type="password"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                placeholder="At least 8 characters"
              />
              <Input
                label="Confirm new password"
                type="password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
              />
              <Button
                type="submit"
                variant="outline"
                fullWidth
                isLoading={savingPassword}
                leftIcon={<ShieldCheck className="h-4 w-4" />}
              >
                Update Password
              </Button>
            </form>
          </Card>

          <Card className="border-slate-200 bg-slate-50/70">
            <h3 className="flex items-center gap-2 text-sm font-bold text-slate-900">
              <Database className="h-4 w-4 text-indigo-600" />
              Backend Connection Status
            </h3>
            <div className="mt-3 space-y-2 text-xs text-slate-600">
              <div className="flex items-center justify-between">
                <span>Active mode</span>
                <Badge variant={isMockApiEnabled ? 'warning' : 'success'}>
                  {isMockApiEnabled ? 'Mock Fixtures' : 'Live Backend'}
                </Badge>
              </div>
              <div className="flex items-center justify-between gap-2">
                <span>VITE_API_BASE_URL</span>
                <code className="truncate rounded bg-white px-2 py-0.5 text-[11px] ring-1 ring-slate-200">
                  {API_BASE_URL || '(not set)'}
                </code>
              </div>
              <div className="flex items-center justify-between">
                <span>Contract registry</span>
                <span className="inline-flex items-center gap-1 font-medium text-slate-700">
                  <CheckCircle2 className="h-3.5 w-3.5 text-indigo-500" />
                  src/services/apiContract.ts
                </span>
              </div>
              <p className="pt-2 leading-relaxed text-slate-500">
                <Mic className="mr-1 inline h-3.5 w-3.5 text-slate-400" />
                No backend URLs or AI endpoints are hardcoded in the frontend.
              </p>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
