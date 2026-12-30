import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  ArrowRight,
  Award,
  BookOpen,
  BriefcaseBusiness,
  CheckCircle2,
  Clock,
  Flame,
  Gauge,
  MessageSquare,
  RefreshCw,
  SpellCheck2,
  TrendingUp,
} from 'lucide-react';
import { PageHeader } from '@/components/layout/PageHeader';
import { Alert, Badge, Button, Card, CardHeader, EmptyState, Skeleton } from '@/components/ui';
import { OverallTrendAreaChart, SkillRadarChart } from '@/components/charts/ProgressCharts';
import { useAuth } from '@/context/AuthContext';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { communiqApi, isMockApiEnabled } from '@/services/communiqApi';
import { normalizeApiError } from '@/services/httpClient';
import type { DashboardSummary } from '@/types';
import {
  formatMinutesLabel,
  formatRelativeTime,
  formatSignedDelta,
  getScoreColorClasses,
} from '@/utils/formatters';

export function DashboardPage() {
  useDocumentTitle('Dashboard');
  const { user } = useAuth();
  const [data, setData] = useState<DashboardSummary | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadDashboard = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const summary = await communiqApi.getDashboardSummary();
      setData(summary);
    } catch (err) {
      setError(normalizeApiError(err).message);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadDashboard();
  }, []);

  const firstName = user?.fullName.split(' ')[0] || 'there';

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Welcome back, ${firstName}`}
        description="Track your communication metrics, review recent feedback, and jump into your next practice session."
        actions={
          <>
            <Link to="/practice/conversation">
              <Button variant="outline" leftIcon={<MessageSquare className="h-4 w-4" />}>
                Start Conversation
              </Button>
            </Link>
            <Link to="/practice/interview">
              <Button leftIcon={<BriefcaseBusiness className="h-4 w-4" />}>
                Mock Interview
              </Button>
            </Link>
          </>
        }
      />

      {isMockApiEnabled && (
        <Alert variant="info" title="Independent testing mode (Mock fixtures)">
          Displaying canned sample metrics until the backend API contract is added in{' '}
          <code>src/services/apiContract.ts</code> and <code>VITE_USE_MOCK_API=false</code>.
        </Alert>
      )}

      {error && (
        <Alert
          variant="error"
          title="Unable to load dashboard"
          action={
            <Button
              size="sm"
              variant="outline"
              onClick={loadDashboard}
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
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
            {Array.from({ length: 5 }).map((_, i) => (
              <Skeleton key={i} className="h-32" />
            ))}
          </div>
          <div className="grid gap-6 lg:grid-cols-12">
            <Skeleton className="h-80 lg:col-span-8" />
            <Skeleton className="h-80 lg:col-span-4" />
          </div>
          <Skeleton className="h-64" />
        </div>
      ) : data ? (
        <>
          {/* 5 Required KPI Cards */}
          <section
            aria-label="Communication score summary"
            className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5"
          >
            <Card padding="sm" className="flex flex-col justify-between">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-slate-500 uppercase tracking-wide">
                  Total Sessions
                </span>
                <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-slate-100 text-slate-600">
                  <Activity className="h-4 w-4" />
                </div>
              </div>
              <div className="mt-3">
                <p className="text-3xl font-extrabold text-slate-900 tabular-nums">
                  {data.totalSessions}
                </p>
                <p className="mt-1 inline-flex items-center gap-1 text-xs text-slate-500">
                  <Flame className="h-3.5 w-3.5 text-amber-500" />
                  {data.streakDays}-day streak
                </p>
              </div>
            </Card>

            <Card padding="sm" className="flex flex-col justify-between border-indigo-200/80 bg-gradient-to-br from-indigo-50/60 to-white">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-indigo-700 uppercase tracking-wide">
                  Avg. Score
                </span>
                <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-100 text-indigo-700">
                  <Award className="h-4 w-4" />
                </div>
              </div>
              <div className="mt-3">
                <p className="text-3xl font-extrabold text-slate-900 tabular-nums">
                  {data.averageScore !== null ? data.averageScore : '—'}
                  {data.averageScore !== null && (
                    <span className="text-base font-medium text-slate-400">/100</span>
                  )}
                </p>
                {data.scoreDeltaPercent !== null ? (
                  <p className="mt-1 inline-flex items-center gap-1 text-xs font-semibold text-emerald-700">
                    <TrendingUp className="h-3.5 w-3.5" />
                    {formatSignedDelta(data.scoreDeltaPercent, '%')} vs last month
                  </p>
                ) : (
                  <p className="mt-1 text-xs text-slate-500">Not enough history for trend</p>
                )}
              </div>
            </Card>

            <Card padding="sm" className="flex flex-col justify-between">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-slate-500 uppercase tracking-wide">
                  Grammar
                </span>
                <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-50 text-emerald-600">
                  <SpellCheck2 className="h-4 w-4" />
                </div>
              </div>
              <div className="mt-3">
                <p className="text-3xl font-extrabold text-slate-900 tabular-nums">
                  {data.grammarScore !== null ? data.grammarScore : '—'}
                  {data.grammarScore !== null && (
                    <span className="text-base font-medium text-slate-400">/100</span>
                  )}
                </p>
                <p className="mt-1 text-xs text-slate-500">Accuracy & tense control</p>
              </div>
            </Card>

            <Card padding="sm" className="flex flex-col justify-between">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-slate-500 uppercase tracking-wide">
                  Vocabulary
                </span>
                <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-sky-50 text-sky-600">
                  <BookOpen className="h-4 w-4" />
                </div>
              </div>
              <div className="mt-3">
                <p className="text-3xl font-extrabold text-slate-900 tabular-nums">
                  {data.vocabularyScore !== null ? data.vocabularyScore : '—'}
                  {data.vocabularyScore !== null && (
                    <span className="text-base font-medium text-slate-400">/100</span>
                  )}
                </p>
                <p className="mt-1 text-xs text-slate-500">Precision & word range</p>
              </div>
            </Card>

            <Card padding="sm" className="flex flex-col justify-between sm:col-span-2 xl:col-span-1">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-slate-500 uppercase tracking-wide">
                  Fluency
                </span>
                <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-amber-50 text-amber-600">
                  <Gauge className="h-4 w-4" />
                </div>
              </div>
              <div className="mt-3">
                <p className="text-3xl font-extrabold text-slate-900 tabular-nums">
                  {data.fluencyScore !== null ? data.fluencyScore : '—'}
                  {data.fluencyScore !== null && (
                    <span className="text-base font-medium text-slate-400">/100</span>
                  )}
                </p>
                <p className="mt-1 text-xs text-slate-500">Pacing & smooth flow</p>
              </div>
            </Card>
          </section>

          {/* Charts row */}
          <div className="grid gap-6 lg:grid-cols-12">
            <Card className="lg:col-span-8">
              <CardHeader
                title="Communication Score Trend"
                subtitle="Average overall score across recent evaluated sessions"
                action={
                  <Link
                    to="/analytics"
                    className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:text-indigo-700"
                  >
                    Full analytics
                    <ArrowRight className="h-3.5 w-3.5" />
                  </Link>
                }
              />
              <div className="mt-4">
                <OverallTrendAreaChart data={data.progressSeries} height={270} />
              </div>
            </Card>

            <Card className="flex flex-col lg:col-span-4">
              <CardHeader
                title="Skill Balance"
                subtitle="Current competency profile"
              />
              <div className="mt-2 flex-1">
                <SkillRadarChart
                  grammar={data.grammarScore}
                  vocabulary={data.vocabularyScore}
                  fluency={data.fluencyScore}
                  height={230}
                />
              </div>
              <div className="mt-2 rounded-xl border border-slate-100 bg-slate-50 p-3">
                <div className="flex items-center justify-between text-xs font-semibold text-slate-700">
                  <span className="inline-flex items-center gap-1.5">
                    <CheckCircle2 className="h-4 w-4 text-emerald-500" />
                    Weekly goal progress
                  </span>
                  <span className="tabular-nums">
                    {data.weeklySessionsCompleted} / {data.weeklyGoalSessions} sessions
                  </span>
                </div>
                <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-slate-200">
                  <div
                    className="h-full rounded-full bg-indigo-600 transition-all duration-500"
                    style={{
                      width: `${Math.min(
                        100,
                        (data.weeklySessionsCompleted / Math.max(1, data.weeklyGoalSessions)) * 100,
                      )}%`,
                    }}
                  />
                </div>
              </div>
            </Card>
          </div>

          {/* Recent Practice History */}
          <Card padding="none">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 px-5 py-4 sm:px-6">
              <div>
                <h2 className="text-base font-bold text-slate-900 sm:text-lg">
                  Recent Practice History
                </h2>
                <p className="text-sm text-slate-500">
                  Select any completed session to inspect its full AI feedback report.
                </p>
              </div>
              <Link
                to="/feedback"
                className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:text-indigo-700"
              >
                View all reports
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>

            {data.recentSessions.length === 0 ? (
              <div className="p-6">
                <EmptyState
                  icon={<MessageSquare className="h-6 w-6" />}
                  title="No practice sessions yet"
                  description="Start an AI conversation or mock interview to build your communication history."
                  action={
                    <Link to="/practice/conversation">
                      <Button>Start first session</Button>
                    </Link>
                  }
                />
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full min-w-[680px] text-left text-sm">
                  <thead className="border-b border-slate-100 bg-slate-50/70 text-xs font-semibold text-slate-500 uppercase tracking-wide">
                    <tr>
                      <th className="px-6 py-3">Session</th>
                      <th className="px-4 py-3">Type</th>
                      <th className="px-4 py-3">Duration</th>
                      <th className="px-4 py-3">Score</th>
                      <th className="px-4 py-3">When</th>
                      <th className="px-6 py-3 text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {data.recentSessions.map((session) => {
                      const overall = session.scores.overall;
                      const scoreColor = getScoreColorClasses(overall ?? 0);
                      return (
                        <tr
                          key={session.id}
                          className="transition-colors hover:bg-slate-50/70"
                        >
                          <td className="px-6 py-4">
                            <p className="font-semibold text-slate-900">{session.title}</p>
                            <p className="text-xs text-slate-500 capitalize">
                              {session.difficulty} • {session.turnCount} turns
                            </p>
                          </td>
                          <td className="px-4 py-4">
                            <Badge variant={session.category === 'interview' ? 'brand' : 'info'}>
                              {session.category === 'interview'
                                ? 'Mock Interview'
                                : 'Conversation'}
                            </Badge>
                          </td>
                          <td className="px-4 py-4 text-slate-600 tabular-nums">
                            <span className="inline-flex items-center gap-1">
                              <Clock className="h-3.5 w-3.5 text-slate-400" />
                              {formatMinutesLabel(session.durationSeconds)}
                            </span>
                          </td>
                          <td className="px-4 py-4">
                            {overall !== null ? (
                              <span
                                className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-bold tabular-nums ${scoreColor.bg} ${scoreColor.text} ${scoreColor.border}`}
                              >
                                {overall}/100
                              </span>
                            ) : (
                              <span className="text-xs text-slate-400">—</span>
                            )}
                          </td>
                          <td className="px-4 py-4 text-xs text-slate-500">
                            {formatRelativeTime(session.createdAt)}
                          </td>
                          <td className="px-6 py-4 text-right">
                            <Link
                              to={`/feedback/${session.id}`}
                              className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:text-indigo-700"
                            >
                              Feedback
                              <ArrowRight className="h-3.5 w-3.5" />
                            </Link>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </Card>
        </>
      ) : null}
    </div>
  );
}
