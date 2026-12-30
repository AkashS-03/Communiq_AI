import { useEffect, useState } from 'react';
import {
  Activity,
  Clock,
  Gauge,
  RefreshCw,
  TrendingUp,
  Volume2,
} from 'lucide-react';
import { PageHeader } from '@/components/layout/PageHeader';
import { Alert, Badge, Button, Card, CardHeader, Skeleton } from '@/components/ui';
import {
  MultiSkillTrendChart,
  SkillRadarChart,
  WeeklyVolumeBarChart,
} from '@/components/charts/ProgressCharts';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { communiqApi } from '@/services/communiqApi';
import { normalizeApiError } from '@/services/httpClient';
import type { AnalyticsRange, AnalyticsSummary } from '@/types';
import { cn, formatSignedDelta } from '@/utils/formatters';

const RANGE_OPTIONS: Array<{ value: AnalyticsRange; label: string }> = [
  { value: '7d', label: '7 Days' },
  { value: '30d', label: '30 Days' },
  { value: '90d', label: '90 Days' },
  { value: 'all', label: 'All Time' },
];

export function AnalyticsPage() {
  useDocumentTitle('Progress Analytics');
  const [range, setRange] = useState<AnalyticsRange>('90d');
  const [data, setData] = useState<AnalyticsSummary | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadAnalytics = async (selected: AnalyticsRange) => {
    setIsLoading(true);
    setError(null);
    try {
      const result = await communiqApi.getAnalyticsSummary(selected);
      setData(result);
    } catch (err) {
      setError(normalizeApiError(err).message);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadAnalytics(range);
  }, [range]);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Progress Analytics"
        description="Monitor long-term trends across grammar, vocabulary, fluency, speaking pace, and practice consistency."
        actions={
          <div
            role="group"
            aria-label="Select analytics time range"
            className="inline-flex rounded-xl border border-slate-200 bg-white p-1 shadow-xs"
          >
            {RANGE_OPTIONS.map((opt) => (
              <button
                key={opt.value}
                type="button"
                onClick={() => setRange(opt.value)}
                className={cn(
                  'rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors',
                  range === opt.value
                    ? 'bg-indigo-600 text-white shadow-xs'
                    : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900',
                )}
              >
                {opt.label}
              </button>
            ))}
          </div>
        }
      />

      {error && (
        <Alert
          variant="error"
          title="Unable to load analytics"
          action={
            <Button
              size="sm"
              variant="outline"
              onClick={() => loadAnalytics(range)}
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
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {Array.from({ length: 4 }).map((_, i) => (
              <Skeleton key={i} className="h-28" />
            ))}
          </div>
          <Skeleton className="h-80" />
          <div className="grid gap-6 lg:grid-cols-2">
            <Skeleton className="h-72" />
            <Skeleton className="h-72" />
          </div>
        </div>
      ) : data ? (
        <>
          {/* Summary KPI Row */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Card padding="sm">
              <div className="flex items-center justify-between text-xs font-semibold text-slate-500 uppercase tracking-wide">
                <span>Sessions Completed</span>
                <Activity className="h-4 w-4 text-indigo-500" />
              </div>
              <p className="mt-2.5 text-3xl font-extrabold text-slate-900 tabular-nums">
                {data.totalSessions}
              </p>
              <p className="mt-1 text-xs font-semibold text-emerald-700">
                {formatSignedDelta(data.deltas.sessions)} vs prior period
              </p>
            </Card>

            <Card padding="sm">
              <div className="flex items-center justify-between text-xs font-semibold text-slate-500 uppercase tracking-wide">
                <span>Total Speaking Time</span>
                <Clock className="h-4 w-4 text-teal-500" />
              </div>
              <p className="mt-2.5 text-3xl font-extrabold text-slate-900 tabular-nums">
                {Math.floor(data.totalMinutes / 60)}h {data.totalMinutes % 60}m
              </p>
              <p className="mt-1 text-xs text-slate-500">
                Avg {Math.round(data.totalMinutes / Math.max(1, data.totalSessions))} min / session
              </p>
            </Card>

            <Card padding="sm">
              <div className="flex items-center justify-between text-xs font-semibold text-slate-500 uppercase tracking-wide">
                <span>Speaking Pace</span>
                <Gauge className="h-4 w-4 text-amber-500" />
              </div>
              <p className="mt-2.5 text-3xl font-extrabold text-slate-900 tabular-nums">
                {data.averageWpm !== null ? data.averageWpm : '—'}
                {data.averageWpm !== null && (
                  <span className="ml-1 text-sm font-medium text-slate-400">WPM</span>
                )}
              </p>
              <p className="mt-1 text-xs text-slate-500">Target range: 120–150 WPM</p>
            </Card>

            <Card padding="sm">
              <div className="flex items-center justify-between text-xs font-semibold text-slate-500 uppercase tracking-wide">
                <span>Filler Word Rate</span>
                <Volume2 className="h-4 w-4 text-rose-500" />
              </div>
              <p className="mt-2.5 text-3xl font-extrabold text-slate-900 tabular-nums">
                {data.fillerWordRate !== null ? `${data.fillerWordRate}%` : '—'}
              </p>
              <p className="mt-1 text-xs text-slate-500">Lower is clearer & more confident</p>
            </Card>
          </div>

          {/* Multi-skill progression */}
          <Card>
            <CardHeader
              title="Skill Progression Over Time"
              subtitle="Track how grammar, vocabulary, and speaking fluency evolve together"
              action={
                data.deltas.overall !== null ? (
                  <Badge variant="success">
                    <TrendingUp className="h-3 w-3" />
                    {formatSignedDelta(data.deltas.overall, '%')} overall
                  </Badge>
                ) : undefined
              }
            />
            <div className="mt-4">
              <MultiSkillTrendChart data={data.trendSeries} height={310} />
            </div>
          </Card>

          {/* Radar + Weekly volume */}
          <div className="grid gap-6 lg:grid-cols-2">
            <Card>
              <CardHeader
                title="Competency Radar"
                subtitle="Snapshot of your average performance across communication pillars"
              />
              <div className="mt-3">
                <SkillRadarChart
                  grammar={data.grammarScore}
                  vocabulary={data.vocabularyScore}
                  fluency={data.fluencyScore}
                  height={270}
                />
              </div>
            </Card>

            <Card>
              <CardHeader
                title="Weekly Practice Volume"
                subtitle="Distribution between AI conversations and mock interviews"
              />
              <div className="mt-3">
                <WeeklyVolumeBarChart data={data.weeklyVolume} height={270} />
              </div>
            </Card>
          </div>

          {/* Category Performance Table */}
          <Card padding="none">
            <div className="border-b border-slate-100 px-6 py-4">
              <h2 className="text-base font-bold text-slate-900 sm:text-lg">
                Performance by Category
              </h2>
              <p className="text-sm text-slate-500">
                Identify which practice scenarios give you the strongest momentum.
              </p>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[600px] text-left text-sm">
                <thead className="border-b border-slate-100 bg-slate-50/70 text-xs font-semibold text-slate-500 uppercase tracking-wide">
                  <tr>
                    <th className="px-6 py-3">Category</th>
                    <th className="px-4 py-3">Sessions</th>
                    <th className="px-4 py-3">Time Practiced</th>
                    <th className="px-4 py-3">Avg. Score</th>
                    <th className="px-6 py-3 text-right">Trend</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {data.categoryBreakdown.map((row) => (
                    <tr key={row.category} className="hover:bg-slate-50/70">
                      <td className="px-6 py-4 font-semibold text-slate-900">
                        {row.category}
                      </td>
                      <td className="px-4 py-4 text-slate-600 tabular-nums">
                        {row.sessions}
                      </td>
                      <td className="px-4 py-4 text-slate-600 tabular-nums">
                        {row.totalMinutes} min
                      </td>
                      <td className="px-4 py-4 font-bold text-slate-900 tabular-nums">
                        {row.averageScore !== null ? `${row.averageScore}/100` : '—'}
                      </td>
                      <td className="px-6 py-4 text-right">
                        {row.trendDelta !== null ? (
                          <Badge variant="success">
                            {formatSignedDelta(row.trendDelta, ' pts')}
                          </Badge>
                        ) : (
                          <span className="text-xs text-slate-400">—</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </>
      ) : null}
    </div>
  );
}
