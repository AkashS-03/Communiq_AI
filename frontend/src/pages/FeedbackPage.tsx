import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowRight,
  Bot,
  CheckCircle2,
  ClipboardCheck,
  Clock,
  Info,
  Printer,
  RefreshCw,
  User,
} from 'lucide-react';
import { PageHeader } from '@/components/layout/PageHeader';
import {
  Alert,
  Badge,
  Button,
  Card,
  CardHeader,
  EmptyState,
  ProgressBar,
  ScoreRing,
  Select,
  Skeleton,
} from '@/components/ui';
import { AudioPlaybackCard } from '@/components/speaking/AudioPlaybackCard';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { communiqApi } from '@/services/communiqApi';
import { normalizeApiError } from '@/services/httpClient';
import type { FeedbackReport, PracticeSessionSummary } from '@/types';
import { cn, formatDate, formatMinutesLabel } from '@/utils/formatters';

export function FeedbackPage() {
  useDocumentTitle('Communication Feedback');
  const { sessionId } = useParams<{ sessionId?: string }>();
  const navigate = useNavigate();

  const [sessions, setSessions] = useState<PracticeSessionSummary[]>([]);
  const [report, setReport] = useState<FeedbackReport | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const list = await communiqApi.listPracticeSessions();
      setSessions(list);
      const targetId = sessionId || list[0]?.id;
      if (targetId) {
        const fetched = await communiqApi.getFeedbackReport(targetId);
        setReport(fetched);
      } else {
        setReport(null);
      }
    } catch (err) {
      setError(normalizeApiError(err).message);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [sessionId]);

  const handleSelectSession = (nextId: string) => {
    navigate(`/feedback/${nextId}`);
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Communication Feedback"
        description="Inspect backend AI-generated scores, sentence-level suggestions, strengths, and full speech transcripts."
        actions={
          <div className="no-print flex flex-wrap items-center gap-2.5">
            {sessions.length > 0 && (
              <div className="w-64">
                <Select
                  aria-label="Choose practice session report"
                  options={sessions.map((s) => ({
                    value: s.id,
                    label:
                      s.scores.overall !== null
                        ? `${s.title} (${s.scores.overall})`
                        : s.title,
                  }))}
                  value={report?.sessionId || sessionId || sessions[0].id}
                  onChange={(e) => handleSelectSession(e.target.value)}
                />
              </div>
            )}
            <Button
              variant="outline"
              onClick={() => window.print()}
              leftIcon={<Printer className="h-4 w-4" />}
              disabled={!report}
            >
              Print / Save PDF
            </Button>
          </div>
        }
      />

      {error && (
        <Alert
          variant="error"
          title="Could not load feedback report"
          action={
            <Button
              size="sm"
              variant="outline"
              onClick={loadData}
              leftIcon={<RefreshCw className="h-3.5 w-3.5" />}
            >
              Retry
            </Button>
          }
        >
          {error}
        </Alert>
      )}

      {isLoading ? (
        <div className="space-y-6">
          <Skeleton className="h-56" />
          <div className="grid gap-6 lg:grid-cols-2">
            <Skeleton className="h-48" />
            <Skeleton className="h-48" />
          </div>
          <Skeleton className="h-72" />
        </div>
      ) : !report ? (
        <EmptyState
          icon={<ClipboardCheck className="h-6 w-6" />}
          title="No feedback reports yet"
          description="Complete a conversation practice or mock interview to view your detailed AI feedback."
          action={
            <Link to="/practice/conversation">
              <Button rightIcon={<ArrowRight className="h-4 w-4" />}>
                Start Practicing
              </Button>
            </Link>
          }
        />
      ) : (
        <>
          {/* Hero Score Summary */}
          <Card>
            <div className="flex flex-col gap-6 md:flex-row md:items-center">
              <div className="flex justify-center md:pr-4">
                <ScoreRing score={report.scores.overall ?? 0} size={148} label={report.scores.overall !== null ? 'Overall' : 'No score'} />
              </div>

              <div className="min-w-0 flex-1 space-y-4">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge variant={report.category === 'interview' ? 'brand' : 'info'}>
                    {report.category === 'interview'
                      ? 'Mock Interview'
                      : 'AI Conversation'}
                  </Badge>
                  <span className="inline-flex items-center gap-1 text-xs text-slate-500">
                    <Clock className="h-3.5 w-3.5" />
                    {formatMinutesLabel(report.durationSeconds)}
                  </span>
                  <span className="text-xs text-slate-400">
                    • {formatDate(report.completedAt)}
                  </span>
                </div>

                <div>
                  <h2 className="text-xl font-extrabold text-slate-900 sm:text-2xl">
                    {report.sessionTitle}
                  </h2>
                  <p className="mt-1.5 text-sm leading-relaxed text-slate-600">
                    {report.summary}
                  </p>
                </div>

                <div className="grid gap-4 pt-2 sm:grid-cols-2 lg:grid-cols-3">
                  {report.scores.grammar !== null && (
                    <ProgressBar label="Grammar" value={report.scores.grammar} />
                  )}
                  {report.scores.vocabulary !== null && (
                    <ProgressBar label="Vocabulary" value={report.scores.vocabulary} />
                  )}
                  {report.scores.fluency !== null && (
                    <ProgressBar label="Fluency" value={report.scores.fluency} />
                  )}
                  {report.scores.clarity !== undefined && report.scores.clarity !== null && (
                    <ProgressBar label="Clarity" value={report.scores.clarity} />
                  )}
                  {report.scores.structure !== undefined && report.scores.structure !== null && (
                    <ProgressBar label="Structure" value={report.scores.structure} />
                  )}
                </div>
              </div>
            </div>
          </Card>

          {/* Strengths & Focus Areas */}
          <div className="grid gap-6 md:grid-cols-2">
            <Card className="border-emerald-200/70 bg-emerald-50/30">
              <h3 className="flex items-center gap-2 text-base font-bold text-emerald-950">
                <CheckCircle2 className="h-5 w-5 text-emerald-600" />
                Key Strengths
              </h3>
              <ul className="mt-3 space-y-2.5 text-sm text-slate-700">
                {report.strengths.map((item, idx) => (
                  <li key={idx} className="flex items-start gap-2.5">
                    <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-emerald-500" />
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </Card>

            <Card className="border-amber-200/70 bg-amber-50/30">
              <h3 className="flex items-center gap-2 text-base font-bold text-amber-950">
                <AlertTriangle className="h-5 w-5 text-amber-600" />
                Areas to Improve
              </h3>
              <ul className="mt-3 space-y-2.5 text-sm text-slate-700">
                {report.areasToImprove.map((item, idx) => (
                  <li key={idx} className="flex items-start gap-2.5">
                    <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-amber-500" />
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </Card>
          </div>

          {/* Targeted Corrections */}
          <Card>
            <CardHeader
              title="Suggested Refinements"
              subtitle="Specific phrasing and grammar improvements returned by the AI feedback module"
            />
            <div className="mt-4 space-y-3">
              {report.corrections.map((correction) => (
                <div
                  key={correction.id}
                  className="rounded-xl border border-slate-200 bg-slate-50/60 p-4"
                >
                  <div className="mb-2.5 flex flex-wrap items-center gap-2">
                    <Badge
                      variant={correction.severity === 'warning' ? 'warning' : 'info'}
                    >
                      {correction.severity === 'warning' ? (
                        <AlertTriangle className="h-3 w-3" />
                      ) : (
                        <Info className="h-3 w-3" />
                      )}
                      {correction.category.charAt(0).toUpperCase() +
                        correction.category.slice(1)}
                    </Badge>
                  </div>
                  <div className="grid gap-3 md:grid-cols-2">
                    <div className="rounded-lg border border-rose-200/70 bg-rose-50/60 px-3.5 py-2.5">
                      <p className="text-[11px] font-bold text-rose-700 uppercase tracking-wide">
                        Original
                      </p>
                      <p className="mt-1 text-sm text-slate-800">{correction.original}</p>
                    </div>
                    <div className="rounded-lg border border-emerald-200/70 bg-emerald-50/60 px-3.5 py-2.5">
                      <p className="text-[11px] font-bold text-emerald-700 uppercase tracking-wide">
                        Suggested
                      </p>
                      <p className="mt-1 text-sm font-medium text-slate-900">
                        {correction.suggested}
                      </p>
                    </div>
                  </div>
                  <p className="mt-2.5 text-xs leading-relaxed text-slate-600">
                    {correction.explanation}
                  </p>
                </div>
              ))}
            </div>
          </Card>

          {/* Session Transcript & Audio Playback */}
          <Card>
            <CardHeader
              title="Session Transcript"
              subtitle="Complete turn-by-turn record with audio playback where available"
            />
            <div className="mt-4 space-y-3">
              {report.transcriptTurns.map((turn) => {
                const isUser = turn.role === 'user';
                return (
                  <div
                    key={turn.id}
                    className={cn(
                      'flex gap-3 rounded-xl border p-4',
                      isUser
                        ? 'border-indigo-100 bg-indigo-50/40'
                        : 'border-slate-200 bg-white',
                    )}
                  >
                    <div
                      className={cn(
                        'flex h-8 w-8 shrink-0 items-center justify-center rounded-full',
                        isUser
                          ? 'bg-indigo-600 text-white'
                          : 'bg-slate-100 text-slate-600',
                      )}
                    >
                      {isUser ? <User className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
                    </div>
                    <div className="min-w-0 flex-1">
                      <p className="text-xs font-bold text-slate-700">
                        {isUser ? 'You' : 'Interviewer / Coach'}
                      </p>
                      <p className="mt-1 text-sm leading-relaxed text-slate-800">
                        {turn.transcript ?? turn.text}
                      </p>
                      {turn.audioUrl && (
                        <AudioPlaybackCard
                          src={turn.audioUrl}
                          label="Recorded response playback"
                          durationSeconds={turn.durationSeconds}
                        />
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </Card>
        </>
      )}
    </div>
  );
}
