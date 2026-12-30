import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  BriefcaseBusiness,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Clock,
  Lightbulb,
  Play,
  Sparkles,
} from 'lucide-react';
import { PageHeader } from '@/components/layout/PageHeader';
import {
  Alert,
  Badge,
  Button,
  Card,
  CardHeader,
  Input,
  Select,
} from '@/components/ui';
import { AudioRecorder } from '@/components/speaking/AudioRecorder';
import { AudioPlaybackCard } from '@/components/speaking/AudioPlaybackCard';
import { useAuth } from '@/context/AuthContext';
import { useToast } from '@/context/ToastContext';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { communiqApi, isMockApiEnabled } from '@/services/communiqApi';
import { normalizeApiError } from '@/services/httpClient';
import type {
  AudioUploadPayload,
  DifficultyLevel,
  InterviewConfig,
  InterviewSession,
  InterviewType,
} from '@/types';
import { cn, formatDuration } from '@/utils/formatters';

const INTERVIEW_TYPES = [
  { value: 'behavioral', label: 'Behavioral (STAR stories)' },
  { value: 'technical', label: 'Technical / Role Depth' },
  { value: 'hr', label: 'HR & Culture Screening' },
  { value: 'leadership', label: 'Leadership & Stakeholder' },
];

const DIFFICULTY_OPTIONS = [
  { value: 'beginner', label: 'Foundational' },
  { value: 'intermediate', label: 'Standard' },
  { value: 'advanced', label: 'Challenging' },
];

const QUESTION_COUNTS = [
  { value: '3', label: '3 Questions (~6 min)' },
  { value: '4', label: '4 Questions (~9 min)' },
  { value: '5', label: '5 Questions (~12 min)' },
];

export function MockInterviewPage() {
  useDocumentTitle('Mock Interview Simulator');
  const { user } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [config, setConfig] = useState<InterviewConfig>({
    roleTitle: user?.targetRole || 'Product Analyst',
    interviewType: 'behavioral',
    difficulty: 'intermediate',
    questionCount: 4,
  });

  const [session, setSession] = useState<InterviewSession | null>(null);
  const [currentIdx, setCurrentIdx] = useState(0);
  const [isStarting, setIsStarting] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isCompleting, setIsCompleting] = useState(false);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!session) return;
    const interval = window.setInterval(() => {
      setElapsedSeconds((s) => s + 1);
    }, 1000);
    return () => window.clearInterval(interval);
  }, [session]);

  const handleStart = async () => {
    if (!config.roleTitle.trim()) {
      setError('Please enter a target job role before starting.');
      return;
    }
    setError(null);
    setIsStarting(true);
    try {
      const started = await communiqApi.startInterview(config);
      setSession(started);
      setCurrentIdx(0);
      setElapsedSeconds(0);
      showToast({
        variant: 'info',
        title: 'Mock interview ready',
        message: `${started.questions.length} questions generated for ${config.roleTitle}.`,
      });
    } catch (err) {
      setError(normalizeApiError(err).message);
    } finally {
      setIsStarting(false);
    }
  };

  const handleSubmitAnswer = async (payload: AudioUploadPayload) => {
    if (!session) return;
    const question = session.questions[currentIdx];
    setError(null);
    setIsSubmitting(true);
    try {
      const record = await communiqApi.submitInterviewAudioAnswer(
        session.id,
        question.id,
        payload,
      );
      setSession((prev) => {
        if (!prev) return prev;
        const filtered = prev.answers.filter((a) => a.questionId !== question.id);
        return { ...prev, answers: [...filtered, record] };
      });
      showToast({
        variant: 'success',
        title: 'Answer saved',
        message: `Question ${currentIdx + 1} submitted for transcription.`,
      });
    } catch (err) {
      setError(normalizeApiError(err).message);
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleComplete = async () => {
    if (!session) return;
    setError(null);
    setIsCompleting(true);
    try {
      const report = await communiqApi.completeInterview(session.id);
      showToast({
        variant: 'success',
        title: 'Interview completed',
        message: 'Opening your detailed feedback report.',
      });
      navigate(`/feedback/${report.sessionId}`);
    } catch (err) {
      setError(normalizeApiError(err).message);
    } finally {
      setIsCompleting(false);
    }
  };

  const currentQuestion = session?.questions[currentIdx];
  const currentAnswer = session?.answers.find(
    (a) => a.questionId === currentQuestion?.id,
  );
  const answeredCount = session?.answers.length ?? 0;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Mock Interview Simulator"
        description="Configure your target role and interview format, record spoken responses, and review backend-evaluated transcripts and feedback."
        badge={isMockApiEnabled ? <Badge variant="warning">Mock Adapter</Badge> : undefined}
        actions={
          session ? (
            <div className="flex items-center gap-2.5">
              <Badge variant="default" className="py-1.5 px-3 text-xs">
                <Clock className="h-3.5 w-3.5 text-slate-500" />
                <span className="tabular-nums">{formatDuration(elapsedSeconds)}</span>
              </Badge>
              <Button variant="outline" onClick={() => setSession(null)}>
                New Setup
              </Button>
            </div>
          ) : undefined
        }
      />

      {error && (
        <Alert variant="error" title="Interview error">
          {error}
        </Alert>
      )}

      {!session ? (
        <div className="grid gap-6 lg:grid-cols-12">
          <Card className="lg:col-span-7">
            <CardHeader
              title="Configure your interview"
              subtitle="Questions are requested from the backend API based on your role and difficulty."
            />

            <div className="mt-6 space-y-5">
              <Input
                label="Target job role"
                placeholder="e.g. Software Engineer, Product Analyst, UX Designer"
                value={config.roleTitle}
                onChange={(e) => setConfig((c) => ({ ...c, roleTitle: e.target.value }))}
                leftIcon={<BriefcaseBusiness className="h-4 w-4" />}
                required
              />

              <div className="grid gap-4 sm:grid-cols-2">
                <Select
                  label="Interview type"
                  options={INTERVIEW_TYPES}
                  value={config.interviewType}
                  onChange={(e) =>
                    setConfig((c) => ({
                      ...c,
                      interviewType: e.target.value as InterviewType,
                    }))
                  }
                />
                <Select
                  label="Difficulty"
                  options={DIFFICULTY_OPTIONS}
                  value={config.difficulty}
                  onChange={(e) =>
                    setConfig((c) => ({
                      ...c,
                      difficulty: e.target.value as DifficultyLevel,
                    }))
                  }
                />
              </div>

              <Select
                label="Session length"
                options={QUESTION_COUNTS}
                value={String(config.questionCount)}
                onChange={(e) =>
                  setConfig((c) => ({ ...c, questionCount: Number(e.target.value) }))
                }
              />

              <div className="pt-2">
                <Button
                  size="lg"
                  fullWidth
                  isLoading={isStarting}
                  loadingText="Preparing interview questions..."
                  onClick={handleStart}
                  leftIcon={<Play className="h-4 w-4" />}
                >
                  Start Mock Interview
                </Button>
              </div>
            </div>
          </Card>

          <div className="space-y-4 lg:col-span-5">
            <Card className="border-indigo-100 bg-gradient-to-br from-indigo-50/70 to-white">
              <h3 className="flex items-center gap-2 text-sm font-bold text-slate-900">
                <Sparkles className="h-4 w-4 text-indigo-600" />
                What to expect
              </h3>
              <ul className="mt-3 space-y-3 text-sm text-slate-600">
                <li className="flex items-start gap-2.5">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-500" />
                  <span>Record answers using your microphone with live level feedback.</span>
                </li>
                <li className="flex items-start gap-2.5">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-500" />
                  <span>Preview playback and re-record before sending any response.</span>
                </li>
                <li className="flex items-start gap-2.5">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-500" />
                  <span>Review your consolidated grammar, vocabulary, and fluency report.</span>
                </li>
              </ul>
            </Card>

            <Card>
              <h3 className="text-sm font-bold text-slate-900">Quick Tip: STAR Method</h3>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                Structure behavioral answers cleanly: <strong>Situation</strong> (context),{' '}
                <strong>Task</strong> (your goal), <strong>Action</strong> (what you did),
                and <strong>Result</strong> (measurable outcome).
              </p>
            </Card>
          </div>
        </div>
      ) : currentQuestion ? (
        <div className="grid gap-6 lg:grid-cols-12">
          {/* Question Stage */}
          <div className="space-y-5 lg:col-span-8">
            <Card>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <Badge variant="brand">
                    Question {currentIdx + 1} of {session.questions.length}
                  </Badge>
                  <Badge variant="default">{currentQuestion.category}</Badge>
                </div>
                <span className="inline-flex items-center gap-1 text-xs font-medium text-slate-500">
                  <Clock className="h-3.5 w-3.5" />
                  Recommended: {Math.round(currentQuestion.recommendedSeconds)}s
                </span>
              </div>

              <h2 className="mt-5 text-xl leading-snug font-bold text-slate-900 sm:text-2xl">
                “{currentQuestion.prompt}”
              </h2>

              <div className="mt-4 flex items-start gap-2.5 rounded-xl bg-amber-50/80 px-4 py-3 text-xs text-amber-900">
                <Lightbulb className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
                <span>
                  <strong>Focus hint:</strong> {currentQuestion.focusHint}
                </span>
              </div>

              <div className="mt-6">
                {currentAnswer ? (
                  <Alert variant="success" title="Response recorded">
                    This question has already been submitted and locked for scoring. Move to the next question or finish your interview to view feedback.
                  </Alert>
                ) : (
                  <AudioRecorder
                    key={currentQuestion.id}
                    onSubmit={handleSubmitAnswer}
                    isSubmitting={isSubmitting}
                    submitLabel="Submit Answer"
                    deviceId={user?.preferences.preferredAudioDeviceId}
                    maxDurationSeconds={currentQuestion.recommendedSeconds + 60}
                    uploadPrefix={`interview-${currentQuestion.id}`}
                    helperText="Press Start when you're ready to speak"
                  />
                )}
              </div>

              {/* Submitted Answer Preview */}
              {currentAnswer && (
                <div className="mt-5 rounded-2xl border border-emerald-200 bg-emerald-50/50 p-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="inline-flex items-center gap-1.5 text-xs font-bold text-emerald-800">
                      <CheckCircle2 className="h-4 w-4" />
                      Answer submitted & transcribed
                    </span>
                    <span className="text-xs text-emerald-700 tabular-nums">
                      Duration: {formatDuration(currentAnswer.durationSeconds)}
                    </span>
                  </div>
                  <p className="mt-2 text-sm leading-relaxed text-slate-800">
                    {currentAnswer.transcript}
                  </p>
                  {currentAnswer.audioUrl && (
                    <AudioPlaybackCard
                      src={currentAnswer.audioUrl}
                      label="Submitted audio recording"
                      durationSeconds={currentAnswer.durationSeconds}
                    />
                  )}
                  {currentAnswer.briefNote && (
                    <p className="mt-2 text-xs text-emerald-800/80">
                      {currentAnswer.briefNote}
                    </p>
                  )}
                </div>
              )}

              {/* Navigation controls */}
              <div className="mt-6 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-5">
                <Button
                  variant="outline"
                  disabled={currentIdx === 0}
                  onClick={() => setCurrentIdx((i) => Math.max(0, i - 1))}
                  leftIcon={<ChevronLeft className="h-4 w-4" />}
                >
                  Previous
                </Button>

                {currentIdx < session.questions.length - 1 ? (
                  <Button
                    onClick={() =>
                      setCurrentIdx((i) => Math.min(session.questions.length - 1, i + 1))
                    }
                    rightIcon={<ChevronRight className="h-4 w-4" />}
                  >
                    Next Question
                  </Button>
                ) : (
                  <Button
                    variant="success"
                    isLoading={isCompleting}
                    loadingText="Compiling report..."
                    disabled={answeredCount === 0}
                    onClick={handleComplete}
                    leftIcon={<CheckCircle2 className="h-4 w-4" />}
                  >
                    Finish & View Feedback
                  </Button>
                )}
              </div>
            </Card>
          </div>

          {/* Question Progress Sidebar */}
          <div className="space-y-4 lg:col-span-4">
            <Card>
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-bold text-slate-900">Interview Progress</h3>
                <span className="text-xs font-semibold text-indigo-700 tabular-nums">
                  {answeredCount}/{session.questions.length} answered
                </span>
              </div>
              <div className="mt-3 h-2 w-full overflow-hidden rounded-full bg-slate-100">
                <div
                  className="h-full rounded-full bg-indigo-600 transition-all duration-300"
                  style={{
                    width: `${(answeredCount / Math.max(1, session.questions.length)) * 100}%`,
                  }}
                />
              </div>

              <div className="mt-4 space-y-2">
                {session.questions.map((q, idx) => {
                  const answered = session.answers.some((a) => a.questionId === q.id);
                  const active = idx === currentIdx;
                  return (
                    <button
                      key={q.id}
                      type="button"
                      onClick={() => setCurrentIdx(idx)}
                      className={cn(
                        'flex w-full items-start gap-2.5 rounded-xl border p-3 text-left text-xs transition-colors',
                        active
                          ? 'border-indigo-300 bg-indigo-50 text-indigo-950'
                          : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50',
                      )}
                    >
                      <span
                        className={cn(
                          'mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-[11px] font-bold',
                          answered
                            ? 'bg-emerald-500 text-white'
                            : active
                              ? 'bg-indigo-600 text-white'
                              : 'bg-slate-200 text-slate-600',
                        )}
                      >
                        {answered ? '✓' : idx + 1}
                      </span>
                      <span className="line-clamp-2 font-medium">{q.prompt}</span>
                    </button>
                  );
                })}
              </div>

              <Button
                className="mt-4"
                variant="success"
                fullWidth
                disabled={answeredCount === 0}
                isLoading={isCompleting}
                onClick={handleComplete}
                leftIcon={<CheckCircle2 className="h-4 w-4" />}
              >
                Finish Early & Review
              </Button>
            </Card>
          </div>
        </div>
      ) : null}
    </div>
  );
}
