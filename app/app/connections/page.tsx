"use client";

import { useEffect, useState } from "react";
import { AGENT_ID, API, N8N_URL } from "@/lib/api";

const TOOLS = ["list_files", "vat_return", "explain_box", "list_flags", "decide", "decision_log"];

function Status({ state, text }: { state: "ok" | "bad" | "none"; text: string }) {
  return (
    <span className="flex items-baseline gap-2 text-sm text-ink-muted">
      {state !== "none" && <span aria-hidden className={`h-2 w-2 shrink-0 rounded-full ${state === "ok" ? "bg-ok" : "bg-bad"}`} />}
      {text}
    </span>
  );
}

function Row({ name, detail, status }: { name: string; detail: React.ReactNode; status: React.ReactNode }) {
  return (
    <li className="flex flex-col gap-2 border-b border-line py-4 last:border-b-0 sm:flex-row sm:items-baseline sm:gap-6">
      <div className="min-w-0 flex-1">
        <p className="text-base font-medium text-ink">{name}</p>
        <div className="mt-1 text-sm text-ink-muted">{detail}</div>
      </div>
      <div className="sm:w-56">{status}</div>
    </li>
  );
}

export default function ConnectionsPage() {
  const [api, setApi] = useState<"checking" | "ok" | "bad">("checking");

  useEffect(() => {
    fetch(`${API}/api/return`, { cache: "no-store" })
      .then((r) => setApi(r.ok ? "ok" : "bad"))
      .catch(() => setApi("bad"));
  }, []);

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <h1 className="font-serif text-3xl font-normal text-ink">Connections</h1>
        <p className="mt-1 text-sm text-ink-muted">What this desk is wired to right now</p>
      </div>
      <ul className="border-y border-line-strong">
        <Row
          name="Backend API"
          detail={<span className="num">{API}</span>}
          status={
            api === "checking" ? (
              <Status state="none" text="Checking" />
            ) : api === "ok" ? (
              <Status state="ok" text="Connected" />
            ) : (
              <Status state="bad" text="Not reachable" />
            )
          }
        />
        <Row
          name="MCP server"
          detail={
            <span className="flex flex-wrap gap-x-3 gap-y-1">
              {TOOLS.map((t) => (
                <span key={t} className="num text-ink-muted">{t}</span>
              ))}
            </span>
          }
          status={<Status state="none" text="Local, stdio. Started by the MCP client, not checked from this page" />}
        />
        <Row
          name="ElevenLabs voice agent"
          detail={AGENT_ID ? <span className="num">{AGENT_ID}</span> : "Set NEXT_PUBLIC_ELEVENLABS_AGENT_ID to connect"}
          status={<Status state="none" text={AGENT_ID ? "Agent ID set. Connects when you press the voice button" : "Not connected"} />}
        />
        <Row
          name="n8n"
          detail={N8N_URL ? <span className="num break-all">{N8N_URL}</span> : "Set NEXT_PUBLIC_N8N_WEBHOOK_URL to connect"}
          status={<Status state="none" text={N8N_URL ? "Webhook URL set, not tested from this page" : "Not connected"} />}
        />
      </ul>
    </div>
  );
}
