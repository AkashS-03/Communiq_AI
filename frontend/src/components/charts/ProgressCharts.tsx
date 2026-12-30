import {
  ResponsiveContainer,
  AreaChart,
  Area,
  LineChart,
  Line,
  BarChart,
  Bar,
  RadarChart,
  Radar,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts';
import type { ProgressPoint } from '@/types';

const TOOLTIP_STYLE = {
  backgroundColor: '#0f172a',
  border: 'none',
  borderRadius: '12px',
  color: '#f8fafc',
  fontSize: '12px',
  padding: '10px 14px',
  boxShadow: '0 10px 25px -5px rgba(15, 23, 42, 0.25)',
};

export function OverallTrendAreaChart({
  data,
  height = 260,
}: {
  data: ProgressPoint[];
  height?: number;
}) {
  return (
    <div style={{ width: '100%', height }}>
      <ResponsiveContainer>
        <AreaChart data={data} margin={{ top: 10, right: 12, left: -16, bottom: 0 }}>
          <defs>
            <linearGradient id="overallGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#4f46e5" stopOpacity={0.28} />
              <stop offset="95%" stopColor="#4f46e5" stopOpacity={0.02} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
          <XAxis
            dataKey="label"
            tick={{ fontSize: 12, fill: '#64748b' }}
            axisLine={false}
            tickLine={false}
          />
          <YAxis
            domain={[50, 100]}
            tick={{ fontSize: 12, fill: '#64748b' }}
            axisLine={false}
            tickLine={false}
          />
          <Tooltip
            contentStyle={TOOLTIP_STYLE}
            itemStyle={{ color: '#e2e8f0' }}
            labelStyle={{ color: '#fff', fontWeight: 600, marginBottom: 4 }}
          />
          <Area
            type="monotone"
            dataKey="overall"
            name="Overall Score"
            stroke="#4f46e5"
            strokeWidth={2.5}
            fill="url(#overallGrad)"
            activeDot={{ r: 5, fill: '#4f46e5', stroke: '#fff', strokeWidth: 2 }}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

export function MultiSkillTrendChart({
  data,
  height = 300,
}: {
  data: ProgressPoint[];
  height?: number;
}) {
  return (
    <div style={{ width: '100%', height }}>
      <ResponsiveContainer>
        <LineChart data={data} margin={{ top: 10, right: 16, left: -16, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
          <XAxis
            dataKey="label"
            tick={{ fontSize: 12, fill: '#64748b' }}
            axisLine={false}
            tickLine={false}
          />
          <YAxis
            domain={[50, 100]}
            tick={{ fontSize: 12, fill: '#64748b' }}
            axisLine={false}
            tickLine={false}
          />
          <Tooltip
            contentStyle={TOOLTIP_STYLE}
            itemStyle={{ color: '#e2e8f0' }}
            labelStyle={{ color: '#fff', fontWeight: 600, marginBottom: 4 }}
          />
          <Legend wrapperStyle={{ fontSize: 12, paddingTop: 12 }} />
          <Line
            type="monotone"
            dataKey="grammar"
            name="Grammar"
            stroke="#4f46e5"
            strokeWidth={2.25}
            dot={{ r: 3.5 }}
          />
          <Line
            type="monotone"
            dataKey="vocabulary"
            name="Vocabulary"
            stroke="#0d9488"
            strokeWidth={2.25}
            dot={{ r: 3.5 }}
          />
          <Line
            type="monotone"
            dataKey="fluency"
            name="Fluency"
            stroke="#f59e0b"
            strokeWidth={2.25}
            dot={{ r: 3.5 }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export function SkillRadarChart({
  grammar,
  vocabulary,
  fluency,
  clarity,
  structure,
  height = 260,
}: {
  grammar: number | null;
  vocabulary: number | null;
  fluency: number | null;
  clarity?: number | null;
  structure?: number | null;
  height?: number;
}) {
  const data = [
    { skill: 'Grammar', score: grammar },
    { skill: 'Vocabulary', score: vocabulary },
    { skill: 'Fluency', score: fluency },
    ...(clarity !== undefined && clarity !== null ? [{ skill: 'Clarity', score: clarity }] : []),
    ...(structure !== undefined && structure !== null ? [{ skill: 'Structure', score: structure }] : []),
  ].filter((item): item is { skill: string; score: number } => item.score !== null);

  if (data.length === 0) {
    return (
      <div
        style={{ width: '100%', height }}
        className="flex items-center justify-center rounded-xl border border-dashed border-slate-200 bg-slate-50/70 px-4 text-center text-xs text-slate-500"
      >
        Complete a session to display your skill balance.
      </div>
    );
  }

  return (
    <div style={{ width: '100%', height }}>
      <ResponsiveContainer>
        <RadarChart data={data} outerRadius="74%">
          <PolarGrid stroke="#e2e8f0" />
          <PolarAngleAxis
            dataKey="skill"
            tick={{ fill: '#334155', fontSize: 12, fontWeight: 500 }}
          />
          <PolarRadiusAxis
            angle={90}
            domain={[0, 100]}
            tick={{ fill: '#94a3b8', fontSize: 10 }}
            axisLine={false}
          />
          <Tooltip contentStyle={TOOLTIP_STYLE} />
          <Radar
            name="Score"
            dataKey="score"
            stroke="#4f46e5"
            fill="#6366f1"
            fillOpacity={0.28}
            strokeWidth={2}
          />
        </RadarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function WeeklyVolumeBarChart({
  data,
  height = 260,
}: {
  data: Array<{ week: string; conversation: number; interview: number }>;
  height?: number;
}) {
  return (
    <div style={{ width: '100%', height }}>
      <ResponsiveContainer>
        <BarChart data={data} margin={{ top: 10, right: 12, left: -18, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
          <XAxis
            dataKey="week"
            tick={{ fontSize: 12, fill: '#64748b' }}
            axisLine={false}
            tickLine={false}
          />
          <YAxis
            allowDecimals={false}
            tick={{ fontSize: 12, fill: '#64748b' }}
            axisLine={false}
            tickLine={false}
          />
          <Tooltip contentStyle={TOOLTIP_STYLE} />
          <Legend wrapperStyle={{ fontSize: 12, paddingTop: 10 }} />
          <Bar
            dataKey="conversation"
            name="AI Conversations"
            fill="#4f46e5"
            radius={[6, 6, 0, 0]}
          />
          <Bar
            dataKey="interview"
            name="Mock Interviews"
            fill="#0d9488"
            radius={[6, 6, 0, 0]}
          />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
