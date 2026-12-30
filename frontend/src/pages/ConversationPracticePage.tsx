import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Bot,
  CheckCircle2,
  Clock,
  Keyboard,
  Lightbulb,
  MessageSquare,
  Mic,
  Play,
  Send,
  Sparkles,
  User,
} from 'lucide-react';
import { PageHeader } from '@/components/layout/PageHeader';
import {
  Alert,
  Badge,
  Button,
  Card,
  Select,
  Skeleton,
  Textarea,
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
  ConversationSession,
  ConversationTopic,
  DifficultyLevel,
} from '@/types';
import { cn } from '@/utils/formatters';

const DIFFICULTY_OPTIONS = [
  { value: 'beginner', label: 'Beginner' },
  { value: 'intermediate', label: 'Intermediate' },
  { value: 'advanced', label: 'Advanced' },
];

export function ConversationPracticePage() {
  useDocumentTitle('AI Conversation Practice');
  const { user } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [topics, setTopics] = useState<ConversationTopic[]>([]);
  const [topicsLoading, setTopicsLoading] = useState(true);
  const [difficulty, setDifficulty] = useState<DifficultyLevel>('intermediate');
  const [session, setSession] = useState<ConversationSession | null>(null);
  const [isStarting, setIsStarting] = useState(false);
  const [isSubmittingTurn, setIsSubmittingTurn] = useState(false);
  const [isCompleting, setIsCompleting] = useState(false);
  const [inputMode, setInputMode] = useState<'voice' | 'text'>('voice');
  const [textDraft, setTextDraft] = useState('');
  const [error, setError] = useState<string | null>(null);

  const threadEndRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    let active = true;
    async function load() {
      setTopicsLoading(true);
      setError(null);
      try {
        const list = await communiqApi.listConversationTopics();
        if (active) setTopics(list);
      } catch (err) {
        if (active) setError(normalizeApiError(err).message);
      } finally {
        if (active) setTopicsLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    threadEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [session?.turns.length]);

  const handleStartSession = async (topic: ConversationTopic) => {
    setError(null);
    setIsStarting(true);
    try {
      const started = await communiqApi.startConversation(topic.id, difficulty);
      setSession(started);
      showToast({
        variant: 'info',
        title: 'Conversation started',
        message: `Scenario: ${topic.title}`,
      });
    } catch (err) {
      setError(normalizeApiError(err).message);
    } finally {
      setIsStarting(false);
    }
  };

  const handleAudioSubmit = async (payload: AudioUploadPayload) => {
    if (!session) return;
    setError(null);
    setIsSubmittingTurn(true);
    try {
      const { userTurn, assistantTurn } = await communiqApi.submitConversationAudioTurn(
        session.id,
        payload,
      );
      setSession((prev) =>
        prev
          ? { ...prev, turns: [...prev.turns, userTurn, assistantTurn] }
          : prev,
      );
    } catch (err) {
      setError(normalizeApiError(err).message);
    } finally {
      setIsSubmittingTurn(false);
    }
  };

  const handleTextSubmit = async () => {
    if (!session || !textDraft.trim()) return;
    setError(null);
    setIsSubmittingTurn(true);
    try {
      const { userTurn, assistantTurn } = await communiqApi.submitConversationTextTurn(
        session.id,
        textDraft.trim(),
      );
      setSession((prev) =>
        prev
          ? { ...prev, turns: [...prev.turns, userTurn, assistantTurn] }
          : prev,
      );
      setTextDraft('');
    } catch (err) {
      setError(normalizeApiError(err).message);
    } finally {
      setIsSubmittingTurn(false);
    }
  };

  const handleCompleteSession = async () => {
    if (!session) return;
    setError(null);
    setIsCompleting(true);
    try {
      const report = await communiqApi.completeConversation(session.id);
      showToast({
        variant: 'success',
        title: 'Feedback report ready',
        message: 'Opening your communication evaluation.',
      });
      navigate(`/feedback/${report.sessionId}`);
    } catch (err) {
      setError(normalizeApiError(err).message);
    } finally {
      setIsCompleting(false);
    }
  };

  const userTurnCount = session?.turns.filter((t) => t.role === 'user').length ?? 0;

  return (
    <div className="space-y-6">
      <PageHeader
        title="AI Conversation Practice"
        description="Choose a real-world scenario, speak naturally using your microphone, and receive backend-generated transcripts and coaching replies."
        badge={isMockApiEnabled ? <Badge variant="warning">Mock Adapter</Badge> : undefined}
        actions={
          session ? (
            <div className="flex items-center gap-2">
              <Button variant="outline" onClick={() => setSession(null)}>
                Switch Topic
              </Button>
              <Button
                variant="success"
                isLoading={isCompleting}
                loadingText="Generating feedback..."
                onClick={handleCompleteSession}
                leftIcon={<CheckCircle2 className="h-4 w-4" />}
              >
                Finish & Get Feedback
              </Button>
            </div>
          ) : (
            <div className="w-44">
              <Select
                aria-label="Select difficulty level"
                options={DIFFICULTY_OPTIONS}
                value={difficulty}
                onChange={(e) => setDifficulty(e.target.value as DifficultyLevel)}
              />
            </div>
          )
        }
      />

      {error && (
        <Alert variant="error" title="Conversation error">
          {error}
        </Alert>
      )}

      {!session ? (
        <div className="space-y-4">
          {topicsLoading ? (
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {Array.from({ length: 6 }).map((_, i) => (
                <Skeleton key={i} className="h-52" />
              ))}
            </div>
          ) : (
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {topics.map((topic) => (
                <Card
                  key={topic.id}
                  interactive
                  className="flex h-full flex-col justify-between"
                >
                  <div>
                    <div className="flex items-center justify-between gap-2">
                      <Badge variant="brand">{topic.category}</Badge>
                      <span className="inline-flex items-center gap-1 text-xs text-slate-500">
                        <Clock className="h-3.5 w-3.5" />
                        {topic.estimatedMinutes} min
                      </span>
                    </div>
                    <h2 className="mt-3 text-base font-bold text-slate-900">
                      {topic.title}
                    </h2>
                    <p className="mt-1.5 text-sm leading-relaxed text-slate-600">
                      {topic.description}
                    </p>
                    <div className="mt-3 rounded-xl bg-slate-50 p-3 text-xs text-slate-600">
                      <p className="font-semibold text-slate-700">Starter prompt:</p>
                      <p className="mt-0.5 italic">“{topic.suggestedPrompts[0]}”</p>
                    </div>
                  </div>

                  <div className="mt-4 flex items-center justify-between pt-2">
                    <span className="text-xs font-medium text-slate-500 capitalize">
                      Suggested: {topic.difficulty}
                    </span>
                    <Button
                      size="sm"
                      isLoading={isStarting}
                      onClick={() => handleStartSession(topic)}
                      leftIcon={<Play className="h-3.5 w-3.5" />}
                    >
                      Practice
                    </Button>
                  </div>
                </Card>
              ))}
            </div>
          )}
        </div>
      ) : (
        <div className="grid gap-6 lg:grid-cols-12">
          {/* Active Conversation Thread */}
          <Card padding="none" className="flex flex-col lg:col-span-8">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 px-5 py-4">
              <div className="flex items-center gap-3">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600">
                  <MessageSquare className="h-5 w-5" />
                </div>
                <div>
                  <h2 className="text-base font-bold text-slate-900">
                    {session.topicTitle}
                  </h2>
                  <p className="text-xs text-slate-500 capitalize">
                    {session.difficulty} difficulty • {userTurnCount} spoken/typed{' '}
                    {userTurnCount === 1 ? 'response' : 'responses'}
                  </p>
                </div>
              </div>
              <Badge variant="success">Session Active</Badge>
            </div>

            <div className="max-h-[460px] flex-1 space-y-4 overflow-y-auto bg-slate-50/50 p-5">
              {session.turns.map((turn) => {
                const isUser = turn.role === 'user';
                return (
                  <div
                    key={turn.id}
                    className={cn(
                      'flex gap-3',
                      isUser ? 'flex-row-reverse' : 'flex-row',
                    )}
                  >
                    <div
                      className={cn(
                        'flex h-8 w-8 shrink-0 items-center justify-center rounded-full',
                        isUser
                          ? 'bg-indigo-600 text-white'
                          : 'bg-white text-indigo-600 ring-1 ring-slate-200',
                      )}
                    >
                      {isUser ? <User className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
                    </div>

                    <div
                      className={cn(
                        'max-w-[82%] rounded-2xl px-4 py-3 text-sm leading-relaxed shadow-xs',
                        isUser
                          ? 'rounded-tr-sm bg-indigo-600 text-white'
                          : 'rounded-tl-sm border border-slate-200/80 bg-white text-slate-800',
                      )}
                    >
                      <p className="mb-1 text-[11px] font-semibold opacity-75">
                        {isUser ? 'You (Transcript)' : 'CommuniqAI Coach'}
                      </p>
                      <p>{turn.text}</p>
                      {turn.audioUrl && (
                        <AudioPlaybackCard
                          src={turn.audioUrl}
                          label="Your recording"
                          durationSeconds={turn.durationSeconds}
                        />
                      )}
                      {turn.quickTip && (
                        <div className="mt-2.5 flex items-start gap-1.5 rounded-xl bg-indigo-50 px-3 py-2 text-xs text-indigo-800">
                          <Lightbulb className="mt-0.5 h-3.5 w-3.5 shrink-0 text-indigo-600" />
                          <span>{turn.quickTip}</span>
                        </div>
                      )}
                    </div>
                  </div>
                );
              })}

              {isSubmittingTurn && (
                <div className="flex items-center gap-3">
                  <div className="flex h-8 w-8 items-center justify-center rounded-full bg-white text-indigo-600 ring-1 ring-slate-200">
                    <Sparkles className="h-4 w-4 animate-pulse" />
                  </div>
                  <div className="rounded-2xl border border-slate-200 bg-white px-4 py-3 text-xs text-slate-500">
                    Waiting for backend transcription and AI coach reply...
                  </div>
                </div>
              )}
              <div ref={threadEndRef} />
            </div>

            {/* Speaking / Text Response Bar */}
            <div className="border-t border-slate-200 bg-white p-4 sm:p-5">
              <div className="mb-3 flex items-center justify-between gap-2">
                <span className="text-xs font-semibold text-slate-600 uppercase tracking-wide">
                  Your response
                </span>
                <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-0.5">
                  <button
                    type="button"
                    onClick={() => setInputMode('voice')}
                    className={cn(
                      'inline-flex items-center gap-1.5 rounded-md px-2.5 py-1 text-xs font-semibold transition-colors',
                      inputMode === 'voice'
                        ? 'bg-white text-indigo-700 shadow-xs'
                        : 'text-slate-500 hover:text-slate-700',
                    )}
                  >
                    <Mic className="h-3.5 w-3.5" />
                    Voice
                  </button>
                  <button
                    type="button"
                    onClick={() => setInputMode('text')}
                    className={cn(
                      'inline-flex items-center gap-1.5 rounded-md px-2.5 py-1 text-xs font-semibold transition-colors',
                      inputMode === 'text'
                        ? 'bg-white text-indigo-700 shadow-xs'
                        : 'text-slate-500 hover:text-slate-700',
                    )}
                  >
                    <Keyboard className="h-3.5 w-3.5" />
                    Text
                  </button>
                </div>
              </div>

              {inputMode === 'voice' ? (
                <AudioRecorder
                  onSubmit={handleAudioSubmit}
                  isSubmitting={isSubmittingTurn}
                  submitLabel="Send Audio Turn"
                  deviceId={user?.preferences.preferredAudioDeviceId}
                  uploadPrefix="conversation"
                  compact
                  helperText="Speak clearly into your mic"
                />
              ) : (
                <div className="space-y-3">
                  <Textarea
                    rows={3}
                    placeholder="Type your response here..."
                    value={textDraft}
                    onChange={(e) => setTextDraft(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
                        e.preventDefault();
                        handleTextSubmit();
                      }
                    }}
                    aria-label="Typed conversation response"
                  />
                  <div className="flex items-center justify-between">
                    <span className="text-xs text-slate-400">
                      Press Ctrl+Enter to submit quickly
                    </span>
                    <Button
                      onClick={handleTextSubmit}
                      isLoading={isSubmittingTurn}
                      disabled={!textDraft.trim()}
                      leftIcon={<Send className="h-4 w-4" />}
                    >
                      Send Message
                    </Button>
                  </div>
                </div>
              )}
            </div>
          </Card>

          {/* Coaching sidebar */}
          <div className="space-y-4 lg:col-span-4">
            <Card>
              <h3 className="text-sm font-bold text-slate-900">Speaking Checklist</h3>
              <ul className="mt-3 space-y-2.5 text-xs text-slate-600">
                <li className="flex items-start gap-2">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-500" />
                  Lead with your core point before diving into supporting detail.
                </li>
                <li className="flex items-start gap-2">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-500" />
                  Keep each turn focused between 20 and 60 seconds.
                </li>
                <li className="flex items-start gap-2">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-500" />
                  End with a clear question or next step to keep flow natural.
                </li>
              </ul>
            </Card>

            <Card className="border-indigo-100 bg-indigo-50/50">
              <h3 className="text-sm font-bold text-indigo-950">How analysis works</h3>
              <p className="mt-1.5 text-xs leading-relaxed text-indigo-900/80">
                Audio recordings are sent securely to the backend API for transcription
                and AI evaluation. The frontend does not run any local AI scoring.
              </p>
              <Button
                className="mt-4"
                fullWidth
                variant="success"
                isLoading={isCompleting}
                onClick={handleCompleteSession}
                leftIcon={<CheckCircle2 className="h-4 w-4" />}
              >
                Complete & View Report
              </Button>
            </Card>
          </div>
        </div>
      )}
    </div>
  );
}
