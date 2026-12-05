"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Download } from "lucide-react";
import { API, Flag, choiceOf, LogRow, VatReturn, baseName, boxMoney, decide, get, money, where } from "@/lib/api";
import { useDesk } from "@/components/shell";
import { Tick } from "@/components/tick";

const LABELS: Record<string, string> = {
  "1": "VAT due on sales",
  "2": "VAT due on goods from the EU into Northern Ireland",
  "3": "Total VAT due",
  "4": "VAT reclaimed on purchases",
  "5": "Amount owed to HMRC",
  "6": "Total sales, excluding VAT",
  "7": "Total purchases, excluding VAT",
  "8": "Goods supplied to the EU from Northern Ireland",
  "9": "Goods acquired from the EU into Northern Ireland",
};
const DERIVED: Record<string, string> = { "3": "Worked out as Box 1 plus Box 2", "5": "Worked out as Box 3 minus Box 4" };

function useTween(target: number | null) {
  const [shown, setShown] = useState(target ?? 0);
  const from = useRef<number | null>(null);
  useEffect(() => {
    if (target == null) return;
    const start = from.current;
    from.current = target;
    if (start == null || start === target || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return setShown(target);
    const t0 = performance.now();
    let raf = 0;
    const step = (t: number) => {
      const k = Math.min(1, (t - t0) / 900);
      setShown(start + (target - start) * (1 - Math.pow(1 - k, 3)));
      if (k < 1) raf = requestAnimationFrame(step);
    };
    raf = requestAnimationFrame(step);
    return () => cancelAnimationFrame(raf);
  }, [target]);
  return shown;
}

const fmtDate = (d: string) => new Date(d).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
const fmtTime = (d: string) =>
  new Date(d).toLocaleString("en-GB", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });

export default function OutputPage() {
  const { openSource } = useDesk();
  const [ret, setRet] = useState<VatReturn | null>(null);
  const [log, setLog] = useState<LogRow[]>([]);
  const [box, setBox] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    get<VatReturn>("/api/return").then(setRet).then(() => setError(null)).catch((e) => setError(e.message));
    get<LogRow[]>("/api/log").then(setLog).catch(() => {});
  }, []);

  useEffect(() => {
    load();
    const on = (e: Event) => {
      const r = (e as CustomEvent).detail as VatReturn | undefined;
      if (r) setRet(r);
      get<LogRow[]>("/api/log").then(setLog).catch(() => {});
    };
    window.addEventListener("desk:changed", on);
    return () => window.removeEventListener("desk:changed", on);
  }, [load]);

  const box5 = useTween(ret ? Number(ret.boxes["5"].value) : null);

  if (error && !ret)
    return (
      <p className="text-ink-muted">
        Could not reach the backend at <span className="num">{API}</span> ({error}). Start it with{" "}
        <span className="num">.venv/bin/python -m backend.api</span> from the repo root, then reload.
      </p>
    );
  if (!ret) return <p className="text-ink-dim">Loading the return</p>;

  const allDecided = ret.flags.every((f) => choiceOf(f));
  const signed = ret.complete && allDecided;
  const sel = box ? ret.boxes[box] : null;

  return (
    <div className="space-y-12">
      <div className="grid gap-8 lg:grid-cols-[minmax(0,7fr)_minmax(0,5fr)]">
        <section aria-labelledby="return-h" className="space-y-6">
          <div className="flex items-end gap-4">
            <div className="flex-1">
              <h1 id="return-h" className="text-2xl font-medium text-ink">VAT return</h1>
              <p className="text-sm text-ink-muted">
                <span className="num">{ret.client}</span>, {fmtDate(ret.period[0])} to {fmtDate(ret.period[1])}
              </p>
            </div>
            <a
              href={`${API}/api/workpaper.xlsx`}
              className="flex h-11 items-center gap-2 rounded-md border border-line-strong px-4 text-sm text-ink transition-colors duration-150 hover:bg-bg-raised"
            >
              <Download size={16} strokeWidth={1.5} className="text-ink-muted" />
              Download working paper
            </a>
          </div>

          <div className="rounded-md border border-line bg-bg-surface">
            <button
              onClick={() => setBox(box === "5" ? null : "5")}
              aria-pressed={box === "5"}
              className={`block w-full border-b border-line px-6 py-6 text-left transition-colors duration-150 hover:bg-bg-raised ${box === "5" ? "bg-bg-raised" : ""}`}
            >
              <span className="flex items-center gap-2 text-base text-ink-muted">
                {LABELS["5"]}
                <span className="num text-xs text-ink-dim">Box 5</span>
                {signed && <Tick label="Return complete and every flag decided by a person" />}
              </span>
              <span className="num mt-1 block text-[3.25rem] leading-[1.1] text-accent">{money(box5)}</span>
            </button>
            <ul>
              {["1", "2", "3", "4", "6", "7", "8", "9"].map((n) => (
                <li key={n} className="border-b border-line last:border-b-0">
                  <button
                    onClick={() => setBox(box === n ? null : n)}
                    aria-pressed={box === n}
                    className={`flex min-h-11 w-full items-center gap-4 px-6 py-2 text-left transition-colors duration-150 hover:bg-bg-raised ${box === n ? "bg-bg-raised" : ""}`}
                  >
                    <span className="num w-12 shrink-0 text-xs text-ink-dim">Box {n}</span>
                    <span className="flex-1 text-ink-muted">{LABELS[n]}</span>
                    <span className="num text-lg text-ink">{boxMoney(n, ret.boxes[n].value)}</span>
                  </button>
                </li>
              ))}
            </ul>
          </div>

          {!ret.complete && (
            <div className="border-l-2 border-warn pl-4">
              <p className="text-sm text-ink">Not complete yet</p>
              <ul className="text-sm text-ink-muted">
                {ret.missing.map((m) => (
                  <li key={m}>{m}</li>
                ))}
              </ul>
            </div>
          )}

          {box && sel && (
            <section aria-label={`Sources for box ${box}`} className="rounded-md border border-line">
              <header className="flex items-baseline gap-3 border-b border-line px-6 py-3">
                <p className="flex-1 text-ink">
                  {LABELS[box]} <span className="num text-xs text-ink-dim">Box {box}</span>
                </p>
                <p className="text-xs text-ink-dim">
                  {sel.sources.length} {sel.sources.length === 1 ? "row" : "rows"}
                </p>
              </header>
              {sel.sources.length === 0 ? (
                <p className="px-6 py-4 text-sm text-ink-muted">
                  {DERIVED[box] || "No ledger rows feed this box yet."}
                </p>
              ) : (
                <ul className="max-h-96 overflow-auto">
                  {sel.sources.map((s, i) => (
                    <li key={(s.id || s.file) + i}>
                      <button
                        onClick={() => openSource(s)}
                        className="flex min-h-11 w-full items-center gap-4 px-6 py-2 text-left text-sm transition-colors duration-150 hover:bg-bg-raised"
                      >
                        <span className="num w-40 shrink-0 truncate text-ink-muted">{s.id}</span>
                        <span className="num min-w-0 flex-1 truncate text-ink-dim">
                          {baseName(s.file)} {where(s)}
                        </span>
                        {s.amount != null && <span className="num text-ink">{boxMoney(box, s.amount)}</span>}
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          )}
        </section>

        <section aria-labelledby="queue-h" className="space-y-6">
          <div>
            <h2 id="queue-h" className="text-2xl font-medium text-ink">Review queue</h2>
            <p className="text-sm text-ink-muted">
              {ret.flags.length === 0
                ? "Nothing needs a decision"
                : `${ret.flags.filter((f) => !choiceOf(f)).length} of ${ret.flags.length} waiting for a decision`}
            </p>
          </div>
          {ret.flags.map((f) => (
            <FlagCard key={f.id} flag={f} saved={[...log].reverse().find((l) => l.ref === f.id)} onError={setError} />
          ))}
          {error && <p className="text-sm text-ink-muted">{error}</p>}
        </section>
      </div>

      <section aria-labelledby="log-h">
        <h2 id="log-h" className="mb-3 text-xl font-medium text-ink">Decision log</h2>
        {log.length === 0 ? (
          <p className="text-sm text-ink-muted">No entries yet. Decisions made in the review queue or by voice are written here.</p>
        ) : (
          <ol className="rounded-md border border-line">
            {[...log].reverse().map((l, i) => (
              <li key={i} className="flex gap-4 border-b border-line px-6 py-2 text-sm last:border-b-0">
                <span className="num w-32 shrink-0 text-ink-dim">{fmtTime(l.at)}</span>
                <span className="flex-1 text-ink-muted">{l.text}</span>
                {l.ref && <span className="num truncate text-xs text-ink-dim">{l.ref}</span>}
              </li>
            ))}
          </ol>
        )}
      </section>
    </div>
  );
}

function FlagCard({ flag, saved, onError }: { flag: Flag; saved?: LogRow; onError: (e: string | null) => void }) {
  const { openSource } = useDesk();
  const [busy, setBusy] = useState<string | null>(null);
  const chosen = choiceOf(flag);

  const pick = async (id: string) => {
    setBusy(id);
    onError(null);
    try {
      await decide(flag.id, id);
    } catch (e) {
      onError(`The decision was not saved: ${(e as Error).message}`);
    } finally {
      setBusy(null);
    }
  };

  return (
    <article className="rounded-md border border-line bg-bg-surface">
      <div className="space-y-4 px-6 py-5">
        <div className="flex items-start gap-4">
          <h3 className="flex-1 text-lg text-ink">{flag.title_plain}</h3>
          <span className="num text-xl text-ink">{money(flag.amount)}</span>
        </div>
        <div>
          <p className="text-sm text-ink-muted">{flag.rule}</p>
          <p className="num mt-1 text-xs text-ink-dim">{flag.rule_ref}</p>
        </div>
        <div>
          <p className="mb-1 text-xs text-ink-dim">Evidence</p>
          <ul>
            {flag.evidence.map((e, i) => (
              <li key={i}>
                <button
                  onClick={() => openSource(e)}
                  className="flex min-h-11 w-full items-center gap-3 rounded px-2 py-1 text-left text-sm transition-colors duration-150 hover:bg-bg-raised"
                >
                  {e.quote ? (
                    <span className="min-w-0 flex-1">
                      <span className="block text-ink-muted">&ldquo;{e.quote}&rdquo;</span>
                      <span className="num block truncate text-xs text-ink-dim">{baseName(e.file)}</span>
                    </span>
                  ) : (
                    <>
                      <span className="num w-20 shrink-0 text-ink">{e.doc_ref}</span>
                      <span className="num min-w-0 flex-1 truncate text-xs text-ink-dim">{where(e)}</span>
                      {e.vat && <span className="num text-ink-muted">{money(e.vat)}</span>}
                    </>
                  )}
                </button>
              </li>
            ))}
          </ul>
        </div>
      </div>
      <div className="space-y-3 border-t border-line px-6 py-5">
        <p className="text-sm text-ink">
          <span className="text-ink-dim">{flag.decides} decides </span>
          {flag.question}
        </p>
        <div className="grid gap-2 sm:grid-cols-2">
          {flag.options.map((o) => {
            const on = chosen === o.id;
            return (
              <button
                key={o.id}
                onClick={() => pick(o.id)}
                disabled={busy !== null}
                aria-pressed={on}
                className={`min-h-11 rounded-md border px-4 py-3 text-left transition-colors duration-150 disabled:opacity-60 ${
                  on ? "border-accent bg-accent-weak" : "border-line-strong hover:bg-bg-raised"
                }`}
              >
                <span className="flex items-center gap-2 text-sm text-ink">
                  {o.label}
                  {on && <Tick />}
                </span>
                <span className="mt-1 block text-xs text-ink-muted">{busy === o.id ? "Saving" : o.effect}</span>
              </button>
            );
          })}
        </div>
        {chosen && (
          <p className="flex items-center gap-2 text-xs text-ink-muted">
            <Tick />
            Decision saved
            {saved && <span className="num">{fmtTime(saved.at)}</span>}
          </p>
        )}
      </div>
    </article>
  );
}
