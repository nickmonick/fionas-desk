"use client";

import { createContext, useCallback, useContext, useRef, useState, type ReactNode } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { ConversationProvider, useConversation } from "@elevenlabs/react";
import { FolderInput, FileSpreadsheet, Mic, Settings, Square, X, ArrowUp } from "lucide-react";
import { AGENT_ID, Source, VatReturn, decide, get } from "@/lib/api";
import { SourceViewer } from "./source-viewer";

type Line = { who: "you" | "agent" | "tool"; text: string };
type Desk = { openSource: (s: Source) => void };
const DeskContext = createContext<Desk>({ openSource: () => {} });
export const useDesk = () => useContext(DeskContext);

const clientTools = {
  vat_return: async () => JSON.stringify(await get<VatReturn>("/api/return")),
  explain_box: async (p: Record<string, unknown>) => JSON.stringify(await get(`/api/box?box=${encodeURIComponent(String(p.box))}`)),
  list_flags: async () => JSON.stringify(await get("/api/flags")),
  decide: async (p: Record<string, unknown>) => JSON.stringify(await decide(String(p.flag_id), String(p.choice), "Fiona")),
};

const PILL_ITEM =
  "flex h-14 min-w-[5.5rem] flex-col items-center justify-center gap-0.5 rounded-[0.625rem] px-4 text-sm transition-colors duration-200";

function Inner({ children }: { children: ReactNode }) {
  const path = usePathname() ?? "";
  const [src, setSrc] = useState<Source | null>(null);
  const [panel, setPanel] = useState(false);
  const [lines, setLines] = useState<Line[]>([]);
  const [ask, setAsk] = useState("");
  const [error, setError] = useState<string | null>(null);
  const queued = useRef<string | null>(null);
  const add = (l: Line) => setLines((x) => [...x, l]);

  const wrapped = Object.fromEntries(
    Object.entries(clientTools).map(([name, fn]) => [
      name,
      async (p: Record<string, unknown>) => {
        add({ who: "tool", text: `${name}(${Object.keys(p || {}).length ? JSON.stringify(p) : ""})` });
        try {
          return await fn(p);
        } catch (e) {
          return JSON.stringify({ error: String((e as Error).message || e) });
        }
      },
    ]),
  );

  const convo = useConversation({
    clientTools: wrapped,
    onMessage: (m) => add({ who: m.source === "user" ? "you" : "agent", text: m.message }),
    onConnect: () => {
      setError(null);
      if (queued.current) {
        convo.sendUserMessage(queued.current);
        queued.current = null;
      }
    },
    onError: (e: unknown) => setError(String(e)),
  });
  const live = convo.status === "connected";
  const connecting = convo.status === "connecting";

  const start = useCallback(
    (textOnly = false) => {
      if (!AGENT_ID) return;
      setError(null);
      try {
        convo.startSession({ agentId: AGENT_ID, connectionType: "websocket", clientTools: wrapped, textOnly } as never);
      } catch (e) {
        setError(String((e as Error).message || e));
      }
    },
    [convo],
  );

  const toggleVoice = () => {
    setPanel(true);
    if (!AGENT_ID) return;
    if (live || connecting) convo.endSession();
    else start(false);
  };

  const sendAsk = (e: React.FormEvent) => {
    e.preventDefault();
    const text = ask.trim();
    if (!text) return;
    setPanel(true);
    setAsk("");
    if (!AGENT_ID) return;
    add({ who: "you", text });
    if (live) convo.sendUserMessage(text);
    else {
      queued.current = text;
      if (!connecting) start(true);
    }
  };

  const navLink = (href: string, label: string, Icon: typeof Mic) => {
    const active = path === href || (href === "/output" && path === "/");
    return (
      <Link
        href={href}
        aria-current={active ? "page" : undefined}
        className={`${PILL_ITEM} ${active ? "bg-bg-raised font-medium text-ink" : "text-ink-muted hover:text-ink"}`}
      >
        <Icon size={18} strokeWidth={1.5} />
        {label}
      </Link>
    );
  };

  return (
    <DeskContext.Provider value={{ openSource: setSrc }}>
      <header className="sticky top-0 z-40 border-b border-line bg-bg/90 backdrop-blur">
        <div className="relative mx-auto flex h-16 max-w-7xl items-center gap-4 px-6">
          <Link href="/output" className="flex h-11 items-center gap-2 text-lg font-medium tracking-tight text-ink">
            <FileSpreadsheet size={18} strokeWidth={1.5} className="text-ink-muted" />
            Fiona&apos;s Desk
          </Link>
          <form onSubmit={sendAsk} className="absolute left-1/2 hidden w-[min(32rem,50vw)] -translate-x-1/2 sm:block">
            <label htmlFor="ask" className="sr-only">Ask the agent</label>
            <input
              id="ask"
              value={ask}
              onChange={(e) => setAsk(e.target.value)}
              placeholder="Ask"
              className="h-11 w-full rounded-md border border-line-strong bg-bg-surface pl-4 pr-12 text-base text-ink placeholder:text-ink-dim focus:border-accent focus:outline-none"
            />
            <button
              type="submit"
              aria-label="Send"
              className="absolute right-1 top-1 grid h-9 w-9 place-items-center rounded text-ink-muted transition-colors duration-150 hover:bg-bg-raised hover:text-ink"
            >
              <ArrowUp size={16} strokeWidth={1.5} />
            </button>
          </form>
          <Link
            href="/connections"
            aria-label="Connections"
            title="Connections"
            className={`ml-auto grid h-11 w-11 place-items-center rounded transition-colors duration-150 hover:text-ink ${path === "/connections" ? "bg-bg-raised text-ink" : "text-ink-muted"}`}
          >
            <Settings size={18} strokeWidth={1.5} />
          </Link>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-6 pb-40 pt-8">{children}</main>

      {panel && (
        <section
          aria-label="Voice agent"
          className="fixed bottom-24 left-1/2 z-50 flex max-h-[55vh] w-[min(34rem,calc(100vw-2rem))] -translate-x-1/2 flex-col rounded-md border border-line-strong bg-bg-surface shadow-pop"
        >
          <header className="flex items-center gap-3 border-b border-line px-4 py-2">
            <p className="flex-1 text-sm text-ink">
              Voice agent
              <span className="ml-2 text-ink-dim">
                {!AGENT_ID ? "not connected" : live ? (convo.isSpeaking ? "speaking" : "listening") : connecting ? "connecting" : "idle"}
              </span>
            </p>
            <button
              onClick={() => setPanel(false)}
              aria-label="Close the voice panel"
              className="grid h-11 w-11 place-items-center rounded text-ink-muted transition-colors duration-150 hover:bg-bg-raised hover:text-ink"
            >
              <X size={16} strokeWidth={1.5} />
            </button>
          </header>
          <div className="min-h-0 flex-1 space-y-3 overflow-auto px-4 py-4 text-sm">
            {!AGENT_ID ? (
              <>
                <p className="text-ink">Voice agent not connected</p>
                <p className="text-ink-muted">
                  Set <span className="num">NEXT_PUBLIC_ELEVENLABS_AGENT_ID</span> in <span className="num">app/.env.local</span> and
                  restart the app. Everything on this page still works without it.
                </p>
              </>
            ) : lines.length === 0 ? (
              <p className="text-ink-muted">
                {live ? "Listening. Ask about a box or a flag." : "Press the white button to talk, or type in Ask."}
              </p>
            ) : (
              lines.map((l, i) =>
                l.who === "tool" ? (
                  <p key={i} className="num text-xs text-ink-dim">tool {l.text}</p>
                ) : (
                  <p key={i} className={l.who === "you" ? "text-ink-muted" : "text-ink"}>
                    <span className="mr-2 text-ink-dim">{l.who === "you" ? "You" : "Agent"}</span>
                    {l.text}
                  </p>
                ),
              )
            )}
            {error && <p className="text-ink-muted">The voice session failed: {error}</p>}
          </div>
        </section>
      )}

      <nav
        aria-label="Main"
        className="fixed bottom-3 left-1/2 z-50 flex -translate-x-1/2 items-center gap-1 rounded-[0.875rem] border border-white/10 bg-bg-surface/80 p-1 shadow-pop backdrop-blur-xl"
      >
        {navLink("/ingest", "Ingest", FolderInput)}
        <button
          onClick={toggleVoice}
          aria-label={live ? "End the voice conversation" : "Talk to the agent"}
          aria-pressed={live}
          className="mx-2 grid h-16 w-16 place-items-center rounded-full bg-ink text-bg transition-[transform,background-color] duration-150 hover:bg-white active:scale-95"
        >
          {live || connecting ? <Square size={20} strokeWidth={1.5} fill="currentColor" /> : <Mic size={22} strokeWidth={1.5} />}
        </button>
        {navLink("/output", "Output", FileSpreadsheet)}
      </nav>

      {src && <SourceViewer src={src} onClose={() => setSrc(null)} />}
    </DeskContext.Provider>
  );
}

export function Shell({ children }: { children: ReactNode }) {
  return (
    <ConversationProvider>
      <Inner>{children}</Inner>
    </ConversationProvider>
  );
}
