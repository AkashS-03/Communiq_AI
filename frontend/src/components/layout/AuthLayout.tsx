import type { ReactNode } from 'react';
import { CheckCircle2, Mic, Sparkles, TrendingUp } from 'lucide-react';
import { BrandLogo, Badge } from '@/components/ui';
import { isMockApiEnabled } from '@/services/communiqApi';

interface AuthLayoutProps {
  title: string;
  subtitle: string;
  children: ReactNode;
  footer: ReactNode;
}

const HIGHLIGHTS = [
  {
    icon: Mic,
    title: 'Real-Time Speaking Practice',
    description: 'Record answers directly in the browser with clear playback and transcript review.',
  },
  {
    icon: Sparkles,
    title: 'Structured AI Coaching',
    description: 'Receive backend-powered feedback across grammar, vocabulary, and fluency.',
  },
  {
    icon: TrendingUp,
    title: 'Measurable Growth',
    description: 'Track streaks, interview readiness, and score improvements week over week.',
  },
];

export function AuthLayout({ title, subtitle, children, footer }: AuthLayoutProps) {
  return (
    <div className="grid min-h-screen lg:grid-cols-12">
      {/* Brand showcase panel */}
      <div className="relative hidden overflow-hidden bg-gradient-to-br from-slate-900 via-indigo-950 to-indigo-900 p-10 text-white lg:col-span-5 lg:flex lg:flex-col lg:justify-between xl:p-14">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -top-24 -right-24 h-80 w-80 rounded-full bg-indigo-500/20 blur-3xl"
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -bottom-24 -left-24 h-80 w-80 rounded-full bg-violet-500/20 blur-3xl"
        />

        <div className="relative">
          <BrandLogo size="lg" tone="light" showTagline />
        </div>

        <div className="relative space-y-8">
          <div className="space-y-4">
            <h2 className="text-3xl leading-tight font-extrabold tracking-tight xl:text-4xl">
              Speak clearly. Interview with confidence.
            </h2>
            <p className="max-w-md text-base leading-relaxed text-indigo-100/85">
              CommuniqAI helps students and professionals practice workplace conversations
              and mock interviews in a focused, judgment-free workspace.
            </p>
          </div>

          <ul className="space-y-4">
            {HIGHLIGHTS.map(({ icon: Icon, title: itemTitle, description }) => (
              <li key={itemTitle} className="flex items-start gap-3.5">
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-white/10 text-indigo-200 ring-1 ring-white/15">
                  <Icon className="h-4.5 w-4.5" />
                </div>
                <div>
                  <p className="text-sm font-semibold text-white">{itemTitle}</p>
                  <p className="mt-0.5 text-xs leading-relaxed text-indigo-100/75">
                    {description}
                  </p>
                </div>
              </li>
            ))}
          </ul>

          {/* Compact preview card */}
          <div className="rounded-2xl border border-white/15 bg-white/10 p-4 backdrop-blur-sm">
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-indigo-100">Sample Session Snapshot</span>
              <span className="inline-flex items-center gap-1 rounded-full bg-emerald-400/20 px-2 py-0.5 text-[11px] font-semibold text-emerald-200">
                <CheckCircle2 className="h-3 w-3" /> +7.4% this month
              </span>
            </div>
            <div className="mt-3 grid grid-cols-3 gap-3 text-center">
              {[
                { label: 'Grammar', score: '86' },
                { label: 'Vocabulary', score: '82' },
                { label: 'Fluency', score: '83' },
              ].map((stat) => (
                <div key={stat.label} className="rounded-xl bg-slate-950/35 py-2.5">
                  <p className="text-lg font-bold text-white tabular-nums">{stat.score}</p>
                  <p className="text-[11px] text-indigo-200/80">{stat.label}</p>
                </div>
              ))}
            </div>
          </div>
        </div>

        <p className="relative text-xs text-indigo-200/65">
          © {new Date().getFullYear()} CommuniqAI. Built for continuous communication growth.
        </p>
      </div>

      {/* Form panel */}
      <div className="flex flex-col justify-center bg-slate-50 px-5 py-10 sm:px-10 lg:col-span-7 xl:px-20">
        <div className="mx-auto w-full max-w-md">
          <div className="mb-8 flex items-center justify-between lg:justify-end">
            <div className="lg:hidden">
              <BrandLogo size="md" showTagline />
            </div>
            {isMockApiEnabled && (
              <Badge variant="warning">Demo Mode (Mock Fixtures)</Badge>
            )}
          </div>

          <div className="rounded-2xl border border-slate-200/80 bg-white p-6 shadow-sm sm:p-8">
            <div className="mb-6">
              <h1 className="text-2xl font-extrabold tracking-tight text-slate-900">
                {title}
              </h1>
              <p className="mt-1.5 text-sm text-slate-600">{subtitle}</p>
            </div>
            {children}
          </div>

          <div className="mt-6 text-center text-sm text-slate-600">{footer}</div>
        </div>
      </div>
    </div>
  );
}
