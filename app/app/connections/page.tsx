"use client";

import { useEffect, useState } from "react";
import { AGENT_ID, API, N8N_URL } from "@/lib/api";

const TOOLS = ["list_files", "vat_return", "explain_box", "list_flags", "decide", "decision_log"];

function Row({ name, status, detail, dot }: { name: string; status: string; detail?: React.ReactNode; dot?: "ok" | "bad" }) {
  return (
    <li className="py-5">
      <p className="flex items-center gap-2 text-[15px] font-medium text-ink">
        {name}
        {dot && <span aria-hidden className={`h-2 w-2 rounded-full ${dot === "ok" ? "bg-ok" : "bg-bad"}`} />}
      </p>
      <p className="mt-1 text-[13px] text-ink-muted">{status}</p>
      {detail && <p className="mt-1 break-all text-[13px] text-ink-dim">{detail}</p>}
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
    <div className="mx-auto max-w-3xl">
      <h1 className="font-serif text-3xl font-normal text-ink">Connections</h1>
      <p className="mt-2 text-[13px] text-ink-muted">What this desk is wired to right now</p>
      <ul className="mt-10 divide-y divide-line">
        <Row
          name="Backend API"
          dot={api === "checking" ? undefined : api}
          status={api === "checking" ? "Checking" : api === "ok" ? "Connected" : "Not reachable"}
          detail={API}
        />
        <Row
          name="MCP server"
          status="Local, stdio. Started by the MCP client, not checked from this page"
          detail={`Tools: ${TOOLS.join(", ")}`}
        />
        <Row
          name="ElevenLabs voice agent"
          status={AGENT_ID ? "Agent ID set. Connects when you press the voice button" : "Not connected"}
          detail={AGENT_ID || "Set NEXT_PUBLIC_ELEVENLABS_AGENT_ID to connect"}
        />
        <Row
          name="n8n"
          status={N8N_URL ? "Webhook URL set, not tested from this page" : "Not connected"}
          detail={N8N_URL || "Set NEXT_PUBLIC_N8N_WEBHOOK_URL to connect"}
        />
      </ul>
    </div>
  );
}
