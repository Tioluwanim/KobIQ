"use client";
import { Sparkles } from "lucide-react";
import Markdown from "react-markdown";
import { ask } from "@/lib/copilot";
import { api } from "@/lib/api";
import { useState } from "react";
import { Sheet } from "@/components/ui";

export function CopilotLauncher() {
  const [open, setOpen] = useState(false);
  type Message = { role: string; content: string };
  const [messages, setMessages] = useState<Message[]>([]);
  const [id, setId] = useState<string>();
  const [draft, setDraft] = useState('');
  const [partial, setPartial] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  function show(items: Message[], conversation?: string) {
    setMessages(items); setId(conversation); setDraft(''); setError('');
  }

  async function resume() {
    setBusy(true);
    try {
      const { items } = await api<{ items: { id: string; messages: Message[] }[] }>('/intelligence/copilot/conversations?limit=1');
      if (items.length) show(items[0].messages, items[0].id);
      else setError('No saved conversation yet.');
    } catch { setError('Could not load history. Try again.'); }
    finally { setBusy(false); }
  }

  async function send() {
    const message = draft.trim();
    if (!message || busy) return;
    setBusy(true); setError('');
    try {
      const result = await ask(message, id, setPartial);
      show([...messages, { role: 'user', content: message }, { role: 'assistant', content: result.answer }], result.id);
    } catch { setError('Copilot could not finish. Send again to retry, or check your Twin.'); }
    finally { setBusy(false); setPartial(''); }
  }

  const chat = <div className="grid min-w-0 gap-3 text-sm">
    <p>Based on Twin data quality and sources. I can’t move money. Chats are saved; don’t share PINs or passwords.</p>
    <div className="flex justify-between font-semibold text-[var(--brand)]">
      <button disabled={busy} onClick={resume}>Resume latest</button>
      <button disabled={busy} onClick={() => show([])}>Clear view</button>
    </div>
    {!messages.length && ['How do I budget my allowance?', 'What could make my Twin estimates less reliable?'].map(q =>
      <button key={q} disabled={busy} className="rounded-xl border p-3 text-left" onClick={() => setDraft(q)}>{q}</button>)}
    <div role="log" className="max-h-[40dvh] overflow-auto [overflow-wrap:anywhere] [&_ul]:list-disc [&_ul]:pl-5 [&_ol]:list-decimal [&_ol]:pl-5 [&_pre]:whitespace-pre-wrap" ref={node => { if (node) node.scrollTop = node.scrollHeight; }}>
      {messages.map((m,i) => <div key={i} className="mb-3"><strong>{m.role === 'user' ? 'You' : 'Copilot'}</strong>
        {m.role === 'user' ? <p>{m.content}</p> : <Markdown skipHtml disallowedElements={['img','a']} unwrapDisallowed>{m.content}</Markdown>}
      </div>)}
      {busy && <p>{partial || 'Thinking…'}</p>}
    </div>
    {error && <p role="alert">{error}</p>}
    <form className="flex gap-2" onSubmit={e => { e.preventDefault(); void send(); }}>
      <input aria-label="Ask Copilot" className="field min-w-0" maxLength={4000} disabled={busy} value={draft} onChange={e => setDraft(e.target.value)} placeholder="Ask Copilot…" />
      <button className="btn btn-main" disabled={busy || !draft.trim()}>Send</button>
    </form>
  </div>;
  if (process.env.NEXT_PUBLIC_COPILOT_ENABLED !== "true") return null;
  return (
    <>
      <button
        onClick={() => setOpen(true)}
        aria-label="Open KobIQ Copilot"
        className="fixed bottom-[calc(var(--nav-h)+env(safe-area-inset-bottom)+1rem)] right-4 z-30 grid size-14 place-items-center rounded-full bg-[var(--ink)] text-[var(--paper)] shadow-lg transition active:scale-95 lg:bottom-8 lg:right-8"
      >
        <Sparkles className="size-6" aria-hidden />
        <span aria-hidden className="absolute right-1 top-1 size-2.5 rounded-full bg-[var(--node)]" />
      </button>
      <Sheet open={open} onClose={() => setOpen(false)} title="KobIQ Copilot">
        {chat}
      </Sheet>
    </>
  );
}
