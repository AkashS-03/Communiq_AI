# CommuniqAI — Frontend Application

Modern, responsive React + TypeScript + Tailwind CSS frontend for **CommuniqAI**, designed for independent testing today and seamless wiring to the backend API once the agreed API documentation is finalized.

> **Important architectural rule:** Zero AI/NLP analysis is implemented in the frontend, and no backend URLs or endpoint paths are hardcoded or invented.

---

## Tech Stack

- **React 18** + **TypeScript 5**
- **Vite 6**
- **Tailwind CSS v4** (`@tailwindcss/vite`)
- **React Router v6** (protected & public-only routes)
- **Axios** (centralized HTTP client with auth bearer token interceptor & normalized errors)
- **Recharts** (area, line, radar, and bar charts)
- **Lucide React** (icons)
- **Web Media APIs** (`navigator.mediaDevices.getUserMedia`, `MediaRecorder`, Web Audio API `AnalyserNode`)

---

## Quick Start

```bash
cd frontend
npm install
cp .env.example .env   # On Windows PowerShell: Copy-Item .env.example .env
npm run dev
```

Open `http://localhost:5173`.

### Available Scripts

| Command | Description |
| --- | --- |
| `npm run dev` | Start Vite development server |
| `npm run typecheck` | Run TypeScript type checking (`tsc --noEmit`) |
| `npm run build` | Type-check and create production bundle in `dist/` |
| `npm run preview` | Preview the production build locally |

---

## Independent Testing (Mock Data Mode)

By default, `.env` sets:

```env
VITE_API_BASE_URL=
VITE_USE_MOCK_API=true
VITE_API_TIMEOUT_MS=30000
```

In this mode, all requests flow through `src/services/mockAdapter.ts`, returning static fixture data so every page, form, chart, recording workflow, and navigation path can be tested independently without a running backend.

- On the **Login** page, demo credentials are pre-filled (any non-empty email/password works in mock mode).
- Microphone recording, live audio level visualization, and audio playback use real browser APIs (`MediaRecorder` + Web Audio API).

---

## Connecting to the Real Backend API

No endpoint paths are invented anywhere in this repository. When the Backend Developer shares the agreed API specification:

1. Open `src/services/apiContract.ts` and fill in the exact relative path for each operation inside `API_CONTRACT`.
2. Verify request/response shapes against `src/types/index.ts`.
3. Update `.env`:

```env
VITE_API_BASE_URL=https://your-backend-host/api
VITE_USE_MOCK_API=false
```

4. Restart `npm run dev` (or rebuild with `npm run build`).

The centralized Axios client (`src/services/httpClient.ts`) automatically handles:
- Base URL from `VITE_API_BASE_URL`
- Timeout from `VITE_API_TIMEOUT_MS`
- `Authorization: Bearer <token>` injection
- Global `401` sign-out callback
- Normalized user-friendly error messages (`ApiError`)
- Multipart `FormData` upload for audio recordings

---

## Pages Implemented

| Route | Page | Key Features |
| --- | --- | --- |
| `/login` | Login | Email/password validation, visibility toggle, remember me, error/loading states |
| `/register` | Registration | Full name, email, role, proficiency level, live password strength meter |
| `/dashboard` | Dashboard | 5 KPI cards (Total Sessions, Avg Score, Grammar, Vocabulary, Fluency), trend & radar charts, weekly goal tracker, recent practice history |
| `/practice/conversation` | AI Conversation Practice | Topic cards, difficulty selector, live turn thread, microphone recording + playback + optional text input, finish & feedback handoff |
| `/practice/interview` | Mock Interview Simulator | Role/type/difficulty/length setup, question stage, elapsed timer, recording & playback per question, progress tracker |
| `/feedback` / `/feedback/:sessionId` | Communication Feedback | Session selector, overall score ring, skill progress bars, strengths/improvements, original vs. suggested refinements, full transcript & audio playback, print/PDF export |
| `/analytics` | Progress Analytics | Date range filters (`7d`, `30d`, `90d`, `all`), KPI deltas, multi-skill trend line chart, radar chart, weekly volume bar chart, category breakdown table |
| `/profile` | User Profile & Settings | Editable profile & weekly goals, notification/audio preferences, live microphone test, password change form, backend connection status card |

---

## Folder Structure

```text
frontend/
├── .env.example
├── index.html
├── package.json
├── tsconfig.json
├── vite.config.ts
└── src/
    ├── components/
    │   ├── charts/        # Recharts visualizations
    │   ├── guards/        # ProtectedRoute & PublicOnlyRoute
    │   ├── layout/        # AppLayout (sidebar/drawer/topbar), AuthLayout, PageHeader
    │   ├── speaking/      # AudioRecorder & AudioPlaybackCard
    │   └── ui/            # Reusable Button, Input, Select, Textarea, Card, Badge, Alert, ScoreRing, ProgressBar, Skeleton, EmptyState, Avatar, BrandLogo
    ├── context/           # AuthContext & ToastContext
    ├── hooks/             # useAudioRecorder & useDocumentTitle
    ├── pages/             # All 8 application pages + NotFoundPage
    ├── services/          # apiContract.ts, httpClient.ts, communiqApi.ts, mockAdapter.ts
    ├── types/             # Shared TypeScript interfaces
    ├── utils/             # formatters.ts & validators.ts
    ├── App.tsx
    ├── index.css
    └── main.tsx
```
