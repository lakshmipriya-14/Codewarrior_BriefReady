import React, { useEffect, useRef, useState } from 'react';
import {
  Bot,
  CheckCircle2,
  Loader2,
  Send,
  Sparkles,
  X,
} from 'lucide-react';
import { askAssistant, extractErrorMessage } from '../api/client.js';

const QUICK_PROMPTS = [
  'Explain the recommended tech stack',
  'Switch database to MySQL',
  'Accept all recommended tech',
  'Change my project prompt to ',
];

export default function AssistantBotDrawer({
  projectId,
  projectTitle,
  externalOpen = false,
  externalMode = 'general',
  externalSeed = '',
  onExternalHandled,
  onProjectUpdated,
}) {
  const [open, setOpen] = useState(false);
  const [mode, setMode] = useState('general');
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const [messages, setMessages] = useState([
    {
      id: 'welcome',
      role: 'bot',
      text: `Hi! I'm Brie, your BriefReady assistant for ${
        projectTitle || 'this project'
      }. Ask me to clarify any doubt, explain or swap the tech stack, or change your project prompt anytime.`,
      changes: [],
      followUps: ['Explain the recommended tech stack', 'Switch database to MySQL'],
    },
  ]);

  const scrollRef = useRef(null);
  const inputRef = useRef(null);

  useEffect(() => {
    if (externalOpen) {
      setOpen(true);
      setMode(externalMode || 'general');
      if (externalSeed) setInput(externalSeed);
      onExternalHandled?.();
      window.setTimeout(() => inputRef.current?.focus(), 120);
    }
  }, [externalOpen, externalMode, externalSeed]);

  useEffect(() => {
    if (open) {
      scrollRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' });
    }
  }, [messages.length, open, sending]);

  useEffect(() => {
    if (!open) return undefined;
    const onKey = (e) => {
      if (e.key === 'Escape') setOpen(false);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open]);

  if (!projectId) return null;

  async function sendPrompt(text) {
    const clean = (text || '').trim();
    if (!clean || sending) return;

    setMessages((prev) => [
      ...prev,
      { id: `u_${Date.now()}`, role: 'user', text: clean },
    ]);
    setInput('');
    setSending(true);

    try {
      const res = await askAssistant(projectId, clean, mode);
      setMessages((prev) => [
        ...prev,
        {
          id: `b_${Date.now()}`,
          role: 'bot',
          text: res.reply,
          changes: res.changes || [],
          followUps: res.suggested_follow_ups || [],
        },
      ]);
      onProjectUpdated?.(res);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          id: `err_${Date.now()}`,
          role: 'bot',
          text: extractErrorMessage(err),
          isError: true,
        },
      ]);
    } finally {
      setSending(false);
    }
  }

  function handleChipClick(promptText) {
    if (promptText.endsWith(' ')) {
      setInput(promptText);
      inputRef.current?.focus();
    } else {
      sendPrompt(promptText);
    }
  }

  return (
    <>
      {/* Floating Right-Side Bot Trigger */}
      {!open && (
        <button
          type="button"
          onClick={() => setOpen(true)}
          aria-label="Ask Brie"
          className="group fixed bottom-5 right-5 z-40 inline-flex items-center gap-2.5 rounded-full bg-gradient-to-r from-[#204B51] to-[#0D9488] px-4 py-3 text-sm font-bold text-white shadow-mintcard ring-4 ring-white/80 transition hover:-translate-y-0.5 hover:shadow-xl"
        >
          <span className="relative flex h-6 w-6 items-center justify-center rounded-full bg-white/15">
            <Bot className="h-4 w-4 text-[#DDF5EF]" />
            <span className="absolute -right-0.5 -top-0.5 h-2 w-2 rounded-full bg-[#5EEAD4] ring-2 ring-[#204B51]" />
          </span>
          <span className="hidden sm:inline">Ask Brie</span>
        </button>
      )}

      {/* Right-Side Slide-Over Drawer */}
      {open && (
        <div
          className="fixed inset-y-0 right-0 z-50 flex w-full max-w-[390px] flex-col border-l border-[#0D9488]/20 bg-white shadow-2xl"
          role="complementary"
          aria-label="Brie Assistant"
        >
          {/* Drawer Header */}
          <div className="flex shrink-0 items-center justify-between gap-2 border-b border-slate-100 bg-gradient-to-r from-[#DDF5EF]/80 via-white to-[#E8F3FF]/80 px-4 py-3.5">
            <div className="flex items-center gap-2.5">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-[#204B51] to-[#183153] text-white shadow-sm">
                <Bot className="h-5 w-5 text-[#5EEAD4]" />
              </div>
              <div>
                <h2 className="flex items-center gap-1.5 text-sm font-extrabold text-[#183153]">
                  Brie
                  <span className="rounded-full bg-[#DDF5EF] px-2 py-0.5 text-[9px] font-bold uppercase tracking-wider text-[#0D9488]">
                    Copilot
                  </span>
                </h2>
                <p className="text-[11px] text-slate-600">
                  Clarify doubts • Edit prompt • Swap tech
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setOpen(false)}
              aria-label="Close assistant"
              className="rounded-lg p-1.5 text-slate-400 transition hover:bg-white hover:text-[#204B51]"
            >
              <X className="h-4 w-4" />
            </button>
          </div>

          {/* Mode Pills */}
          <div className="flex shrink-0 gap-1.5 border-b border-slate-100 bg-[#F8FAFC] px-4 py-2">
            {[
              { key: 'general', label: 'Doubts' },
              { key: 'tech_stack', label: 'Tech Stack' },
              { key: 'prompt', label: 'Edit Prompt' },
            ].map((m) => (
              <button
                key={m.key}
                type="button"
                onClick={() => {
                  setMode(m.key);
                  if (m.key === 'prompt' && !input) {
                    setInput('Change my project prompt to ');
                    inputRef.current?.focus();
                  }
                }}
                className={`rounded-full px-3 py-1 text-[11px] font-semibold transition ${
                  mode === m.key
                    ? 'bg-[#204B51] text-white'
                    : 'bg-white text-slate-600 ring-1 ring-slate-200 hover:text-[#204B51]'
                }`}
              >
                {m.label}
              </button>
            ))}
          </div>

          {/* Scrollable Bot Conversation */}
          <div className="workspace-scroll min-h-0 flex-1 space-y-3 overflow-y-auto px-4 py-4">
            {messages.map((msg) =>
              msg.role === 'user' ? (
                <div key={msg.id} className="flex justify-end">
                  <div className="max-w-[85%] rounded-2xl rounded-br-sm bg-[#204B51] px-3.5 py-2 text-xs leading-relaxed text-white">
                    {msg.text}
                  </div>
                </div>
              ) : (
                <div key={msg.id} className="flex items-start gap-2">
                  <div className="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-lg bg-[#DDF5EF] text-[#0D9488]">
                    <Sparkles className="h-3.5 w-3.5" />
                  </div>
                  <div className="min-w-0 max-w-[88%] space-y-2">
                    <div
                      className={`rounded-2xl rounded-tl-sm border px-3.5 py-2.5 text-xs leading-relaxed whitespace-pre-line ${
                        msg.isError
                          ? 'border-rose-200 bg-rose-50 text-rose-700'
                          : 'border-slate-200 bg-[#F8FAFC] text-[#183153]'
                      }`}
                    >
                      {msg.text}
                    </div>

                    {/* Real Applied Changes Badge */}
                    {msg.changes?.length > 0 && (
                      <div className="space-y-1">
                        {msg.changes.map((c, idx) => (
                          <div
                            key={idx}
                            className="inline-flex items-center gap-1.5 rounded-full border border-[#0D9488]/30 bg-[#DDF5EF]/70 px-2.5 py-1 text-[10px] font-bold text-[#204B51]"
                          >
                            <CheckCircle2 className="h-3 w-3 text-[#0D9488]" />
                            Updated: {c}
                          </div>
                        ))}
                      </div>
                    )}

                    {/* Suggested Follow-Ups */}
                    {msg.followUps?.length > 0 && (
                      <div className="flex flex-wrap gap-1.5">
                        {msg.followUps.map((f) => (
                          <button
                            key={f}
                            type="button"
                            disabled={sending}
                            onClick={() => handleChipClick(f)}
                            className="rounded-full border border-slate-200 bg-white px-2.5 py-1 text-[10px] font-semibold text-[#204B51] transition hover:border-[#0D9488] hover:bg-[#DDF5EF]/50"
                          >
                            {f}
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              )
            )}

            {sending && (
              <div className="flex items-center gap-2 text-xs text-slate-500">
                <Loader2 className="h-3.5 w-3.5 animate-spin text-[#0D9488]" />
                Thinking...
              </div>
            )}
            <div ref={scrollRef} />
          </div>

          {/* Quick Starters & Input Dock */}
          <div className="shrink-0 space-y-2 border-t border-slate-200/80 bg-[#F8FAFC] p-3">
            <div className="flex gap-1.5 overflow-x-auto pb-0.5">
              {QUICK_PROMPTS.map((q) => (
                <button
                  key={q}
                  type="button"
                  disabled={sending}
                  onClick={() => handleChipClick(q)}
                  className="shrink-0 rounded-full border border-slate-200 bg-white px-2.5 py-1 text-[10px] font-semibold text-slate-600 hover:border-[#0D9488] hover:text-[#204B51]"
                >
                  {q.trim()}
                </button>
              ))}
            </div>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                sendPrompt(input);
              }}
              className="flex items-center gap-2 rounded-full border border-slate-200 bg-white p-1 pl-3.5 shadow-sm focus-within:border-[#0D9488] focus-within:ring-2 focus-within:ring-[#DDF5EF]"
            >
              <input
                ref={inputRef}
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                disabled={sending}
                placeholder={
                  mode === 'tech_stack'
                    ? 'Ask Brie about or swap a technology...'
                    : mode === 'prompt'
                    ? 'Tell Brie your updated project prompt...'
                    : 'Ask Brie a doubt or edit the prompt...'
                }
                className="flex-1 bg-transparent text-xs text-[#183153] placeholder:text-slate-400 focus:outline-none"
              />
              <button
                type="submit"
                disabled={sending || !input.trim()}
                className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[#204B51] text-white transition hover:bg-[#0D9488] disabled:opacity-45"
                aria-label="Send message"
              >
                <Send className="h-3.5 w-3.5" />
              </button>
            </form>
          </div>
        </div>
      )}
    </>
  );
}
