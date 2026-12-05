"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Download } from "lucide-react";
import { API, Flag, Source, choiceOf, LogRow, VatReturn, baseName, boxMoney, decide, get, money, where } from "@/lib/api";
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

const KIND: Record<string, { label: string; moves: string; amount: string }> = {
  vat: { label: "VAT return", moves: "This decision changes the return", amount: "VAT charged" },
  cis: { label: "CIS, not part of the VAT return", moves: "No VAT box moves", amount: "over-deducted" },
  query: { label: "Question for Sam", moves: "No VAT box moves", amount: "paid out, unmatched" },
};
const ORDER = ["vat", "cis", "query"];
const pct = new Intl.NumberFormat("en-GB", { style: "percent", maximumFractionDigits: 1 });
const facts = (e: Source) =>
  [
    e.vat != null && `VAT ${money(e.vat)}`,
    e.amount != null && money(e.amount),
    e.labour != null && `labour ${money(e.labour)}`,
    e.materials != null && `materials ${money(e.materials)}`,
    e.materials_declared != null && `materials declared ${money(e.materials_declared)}`,
    e.received != null && `received ${money(e.received)}`,
    e.cis_deducted != null && `CIS ${money(e.cis_deducted)}`,
    e.rate_on_labour != null && `${pct.format(Number(e.rate_on_labour))} of labour`,
  ].filter(Boolean) as string[];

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
    const poll = setInterval(load, 5000);
    const on = (e: Event) => {
      const r = (e as CustomEvent).detail as VatReturn | undefined;
      if (r) setRet(r);
      get<LogRow[]>("/api/log").then(setLog).catch(() => {});
    };
    window.addEventListener("desk:changed", on);
    return () => {
      clearInterval(poll);
      window.removeEventListener("desk:changed", on);
    };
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
  const flags = [...ret.flags].sort((a, b) => ORDER.indexOf(a.kind || "vat") - ORDER.indexOf(b.kind || "vat"));
  const waitingVat = flags.filter((f) => (f.kind || "vat") === "vat" && !choiceOf(f)).length;

  const row = (on: boolean) =>
    `w-full border-l-2 pl-[22px] pr-6 text-left transition-colors duration-150 hover:bg-bg-raised ${
      on ? "border-accent bg-bg-raised" : "border-transparent"
    }`;
  const square = "num flex h-6 w-6 shrink-0 items-center justify-center rounded-sm border border-line-strong text-xs text-ink-muted";

  return (
    <div className="space-y-12">
      <div className="grid gap-8 lg:grid-cols-[minmax(0,7fr)_minmax(0,5fr)]">
        <section aria-labelledby="return-h" className="space-y-6">
          <div className="flex min-h-10 items-end justify-between gap-4">
            <h1 id="return-h" className="font-serif text-3xl font-normal text-ink">VAT return</h1>
            <a
              href={`${API}/api/workpaper.xlsx`}
              className="flex h-10 shrink-0 items-center gap-2 rounded-md bg-ink px-4 text-sm font-medium text-bg-surface transition-colors duration-150 hover:bg-ink/90"
            >
              <Download size={16} strokeWidth={1.5} />
              Download working paper
            </a>
          </div>

          <div className="overflow-hidden rounded-lg border border-line bg-bg-surface">
            <p className="flex h-10 items-center justify-between gap-4 border-b border-line px-6 text-xs text-ink-dim">
              <span className="num truncate text-ink-muted">{ret.client}</span>
              <span className="num shrink-0">
                {fmtDate(ret.period[0])} to {fmtDate(ret.period[1])}
              </span>
            </p>
            <button onClick={() => setBox(box === "5" ? null : "5")} aria-pressed={box === "5"} className={`block py-6 ${row(box === "5")}`}>
              <span className="flex items-center gap-3 text-base text-ink-muted">
                <span className={square}>5</span>
                {LABELS["5"]}
                {signed && <Tick label="Return complete and every flag decided by a person" />}
              </span>
              <span className="mt-3 block text-right font-serif text-[3.75rem] leading-[4rem] tabular-nums lining-nums text-ink">
                {money(box5)}
              </span>
            </button>
            <ul>
              {["1", "2", "3", "4", "6", "7", "8", "9"].map((n) => (
                <li key={n} className="border-t border-line">
                  <button
                    onClick={() => setBox(box === n ? null : n)}
                    aria-pressed={box === n}
                    className={`flex min-h-11 items-center gap-3 py-2 ${row(box === n)}`}
                  >
                    <span className={square}>{n}</span>
                    <span className="flex-1 text-ink">{LABELS[n]}</span>
                    <span className="num text-base text-ink">{boxMoney(n, ret.boxes[n].value)}</span>
                  </button>
                </li>
              ))}
            </ul>
          </div>

          {box && sel && (
            <section aria-label={`Sources for box ${box}`} className="overflow-hidden rounded-lg border border-line bg-bg-surface">
              <header className="flex h-10 items-center gap-3 border-b border-line px-6">
                <span className={square}>{box}</span>
                <p className="flex-1 truncate text-sm text-ink">{LABELS[box]}</p>
                <p className="text-xs text-ink-dim">
                  <span className="num">{sel.sources.length}</span> {sel.sources.length === 1 ? "row" : "rows"}
                </p>
              </header>
              {sel.sources.length === 0 ? (
                <p className="px-6 py-4 text-sm text-ink-muted">{DERIVED[box] || "No ledger rows feed this box yet"}</p>
              ) : (
                <ul className="max-h-96 overflow-auto">
                  {sel.sources.map((s, i) => (
                    <li key={(s.id || s.file) + i} className="border-t border-line first:border-t-0">
                      <button
                        onClick={() => openSource(s)}
                        className="flex min-h-9 w-full items-center gap-4 px-6 py-2 text-left text-xs transition-colors duration-150 hover:bg-bg-raised"
                      >
                        <span className="num w-40 shrink-0 truncate text-ink-muted">{s.id}</span>
                        <span className="num min-w-0 flex-1 truncate text-ink-dim">
                          {baseName(s.file)} {where(s)}
                        </span>
                        <span className="num w-28 shrink-0 text-right text-sm text-ink">
                          {s.amount != null && boxMoney(box, s.amount)}
                        </span>
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          )}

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

          {!!ret.notes?.length && (
            <ul className="space-y-4">
              {ret.notes.map((n) => (
                <li key={n.id} className="border-l-2 border-line-strong pl-4">
                  <p className="text-sm text-ink-muted">{n.text}</p>
                  <SourceLinks sources={n.sources} />
                </li>
              ))}
            </ul>
          )}

          {!!ret.declined?.length && (
            <section aria-labelledby="declined-h">
              <h2 id="declined-h" className="pb-2 text-sm font-medium text-ink">Left out of the return, and why</h2>
              <ul className="border-b border-line">
                {ret.declined.map((d, i) => (
                  <li key={i} className="border-t border-line py-3">
                    <div className="flex items-baseline gap-4">
                      <p className="flex-1 text-sm text-ink">
                        {d.text}
                        {d.count != null && (
                          <span className="ml-2 text-xs text-ink-dim">
                            <span className="num">{d.count}</span> {d.count === 1 ? "line" : "lines"}
                          </span>
                        )}
                      </p>
                      <span className="num w-28 shrink-0 text-right text-sm text-ink">{d.amount != null && money(d.amount)}</span>
                    </div>
                    {!d.text.includes(d.reason) && <p className="pr-32 text-sm text-ink-muted">{d.reason}</p>}
                    <SourceLinks sources={d.sources} />
                  </li>
                ))}
              </ul>
            </section>
          )}
        </section>

        <section aria-labelledby="queue-h" className="space-y-6">
          <div className="flex min-h-10 flex-wrap items-end justify-between gap-x-4">
            <h2 id="queue-h" className="text-xl font-medium text-ink">Review queue</h2>
            <p className="text-xs text-ink-dim">
              {ret.flags.length === 0
                ? "Nothing needs a decision"
                : `${ret.flags.filter((f) => !choiceOf(f)).length} of ${ret.flags.length} waiting for a decision. ${
                    waitingVat ? "The first one changes the return" : "None of the open ones changes the return"
                  }`}
            </p>
          </div>
          {flags.map((f) => (
            <FlagCard key={f.id} flag={f} saved={[...log].reverse().find((l) => l.ref === f.id)} onError={setError} />
          ))}
          {error && <p className="border-l-2 border-bad pl-4 text-sm text-ink-muted">{error}</p>}
        </section>
      </div>

      <section aria-labelledby="log-h">
        <h2 id="log-h" className="pb-2 text-xl font-medium text-ink">Decision log</h2>
        {log.length === 0 ? (
          <p className="text-sm text-ink-muted">No entries yet. Decisions made in the review queue or by voice are written here.</p>
        ) : (
          <ol className="border-b border-line">
            {[...log].reverse().map((l, i) => (
              <li key={i} className="flex min-h-9 items-baseline gap-4 border-t border-line py-2 text-sm">
                <span className="num w-32 shrink-0 text-xs text-ink-dim">{fmtTime(l.at)}</span>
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

function SourceLinks({ sources }: { sources?: Source[] }) {
  const { openSource } = useDesk();
  const [all, setAll] = useState(false);
  if (!sources?.length) return null;
  const shown = all ? sources : sources.slice(0, 3);
  return (
    <p className="mt-1 flex flex-wrap gap-x-4 gap-y-1 text-xs">
      {shown.map((s, i) => (
        <button key={i} onClick={() => openSource(s)} className="num text-ink-dim underline-offset-2 hover:text-accent hover:underline">
          {baseName(s.file)} {where(s)}
        </button>
      ))}
      {sources.length > 3 && (
        <button onClick={() => setAll(!all)} className="text-ink-muted underline underline-offset-2 hover:text-ink">
          {all ? "Show fewer" : `Show all ${sources.length}`}
        </button>
      )}
    </p>
  );
}

function FlagCard({ flag, saved, onError }: { flag: Flag; saved?: LogRow; onError: (e: string | null) => void }) {
  const { openSource } = useDesk();
  const [busy, setBusy] = useState<string | null>(null);
  const [all, setAll] = useState(false);
  const chosen = choiceOf(flag);
  const kind = KIND[flag.kind || "vat"] || KIND.vat;
  const isVat = (flag.kind || "vat") === "vat";
  const evidence = all ? flag.evidence : flag.evidence.slice(0, 4);
  const v = flag.verification;

  const pick = async (id: string) => {
    setBusy(id);
    onError(null);
    try {
      await decide(flag.id, id, flag.decides);
    } catch (e) {
      onError(`The decision was not saved: ${(e as Error).message}`);
    } finally {
      setBusy(null);
    }
  };

  return (
    <article className="overflow-hidden rounded-lg border border-line bg-bg-surface">
      <p className="flex min-h-10 flex-wrap items-center gap-x-3 border-b border-line px-6 py-2 text-xs text-ink-dim">
        <span className="text-ink-muted">{kind.label}</span>
        <span>{kind.moves}</span>
        <span className="ml-auto">{flag.decides} decides</span>
      </p>
      <div className="space-y-4 px-6 py-6">
        <div className="flex items-start gap-4">
          <h3 className="flex-1 text-lg text-ink">{flag.title_plain}</h3>
          <span className="shrink-0 text-right">
            <span className="num block text-xl text-ink">{money(flag.amount)}</span>
            <span className="block text-xs text-ink-dim">{kind.amount}</span>
          </span>
        </div>
        <div>
          <p className="text-sm text-ink-muted">{flag.rule}</p>
          <p className="num mt-1 text-xs text-ink-dim">{flag.rule_ref}</p>
        </div>
        {v && (
          <p className="border-l-2 border-warn pl-4 text-sm text-ink-muted">
            Verification number on the statement <span className="num text-ink">{v.on_statement}</span>, on the agreement{" "}
            <span className="num text-ink">{v.on_agreement}</span>. {v.matches ? "They match" : "They do not match"}
          </p>
        )}
        {!!flag.accounts?.length && (
          <p className="text-sm text-ink-muted">
            Paid into <span className="num text-ink">{flag.accounts.join(", then ")}</span>
          </p>
        )}
        {!!flag.payments?.length && (
          <div className="overflow-x-auto">
            <table className="w-full text-right text-xs">
              <thead className="text-ink-dim">
                <tr className="h-9">
                  <th className="text-left font-normal">Invoice</th>
                  <th className="pl-3 font-normal">Labour</th>
                  <th className="pl-3 font-normal">Received</th>
                  <th className="pl-3 font-normal">CIS taken</th>
                  <th className="pl-3 font-normal">Rate</th>
                  <th className="pl-3 font-normal">Over</th>
                </tr>
              </thead>
              <tbody className="num">
                {flag.payments.map((p) => {
                  const over = Number(p.over_deducted) > 0;
                  return (
                    <tr key={p.doc_ref} className={`h-9 border-t border-line ${over ? "text-ink" : "text-ink-dim"}`}>
                      <td className="text-left">{p.doc_ref}</td>
                      <td className="pl-3">{money(p.labour)}</td>
                      <td className="pl-3">{money(p.received)}</td>
                      <td className="pl-3">{money(p.cis_deducted)}</td>
                      <td className="pl-3">{pct.format(Number(p.rate_on_labour))}</td>
                      <td className="pl-3">{money(p.over_deducted)}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
        {!!flag.items?.length && (
          <table className="w-full text-xs">
            <tbody>
              {flag.items.map((it) => (
                <tr key={it.label} className="h-9 border-t border-line">
                  <td className="num text-ink">{it.label}</td>
                  <td className="pl-3 text-right text-ink-dim">
                    <span className="num">{it.count}</span> {it.count === 1 ? "line" : "lines"}
                  </td>
                  <td className="num w-28 text-right text-ink">{money(it.total)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        <div>
          <p className="pb-2 text-xs text-ink-dim">
            Evidence, <span className="num">{flag.evidence.length}</span> {flag.evidence.length === 1 ? "source" : "sources"}. Select one to
            open the original
          </p>
          <ul className="border-b border-line">
            {evidence.map((e, i) => (
              <li key={i} className="border-t border-line">
                <button
                  onClick={() => openSource(e)}
                  className="flex min-h-9 w-full items-center gap-3 py-2 text-left text-sm transition-colors duration-150 hover:bg-bg-raised"
                >
                  {e.quote ? (
                    <span className="min-w-0 flex-1">
                      <span className="block text-ink-muted">&ldquo;{e.quote}&rdquo;</span>
                      <span className="num block truncate text-xs text-ink-dim">
                        {baseName(e.file)} {where(e)}
                        {e.read_by ? `, read by ${e.read_by}` : ""}
                      </span>
                    </span>
                  ) : (
                    <span className="min-w-0 flex-1">
                      <span className="flex items-baseline gap-3">
                        <span className="num min-w-0 flex-1 truncate text-ink">{e.doc_ref || e.description || baseName(e.file)}</span>
                        <span className="num shrink-0 text-right text-xs text-ink-muted">{facts(e).join(" · ")}</span>
                      </span>
                      <span className="num block truncate text-xs text-ink-dim">
                        {[e.date, baseName(e.file), where(e)].filter(Boolean).join(" · ")}
                      </span>
                    </span>
                  )}
                </button>
              </li>
            ))}
          </ul>
          {flag.evidence.length > 4 && (
            <button
              onClick={() => setAll(!all)}
              aria-expanded={all}
              className="min-h-9 text-xs text-ink-muted underline underline-offset-2 hover:text-ink"
            >
              {all ? "Show fewer" : `Show all ${flag.evidence.length}`}
            </button>
          )}
        </div>
      </div>
      <div className="space-y-3 border-t border-line px-6 py-6">
        <p className="text-sm text-ink">{flag.question}</p>
        <div className="grid auto-rows-fr gap-2 sm:grid-cols-2">
          {flag.options.map((o) => {
            const on = chosen === o.id;
            return (
              <button
                key={o.id}
                onClick={() => pick(o.id)}
                disabled={busy !== null}
                aria-pressed={on}
                className={`flex min-h-11 flex-col justify-start rounded-md border px-4 py-3 text-left transition-colors duration-150 disabled:opacity-60 ${
                  on ? "border-accent bg-accent-weak" : "border-line-strong hover:bg-bg-raised"
                }`}
              >
                <span className="flex w-full items-center justify-between gap-2 text-sm font-medium text-ink">
                  {o.label}
                  {on && <Tick className="shrink-0" />}
                </span>
                <span className="mt-1 block text-xs text-ink-muted">{busy === o.id ? "Saving" : o.effect}</span>
              </button>
            );
          })}
        </div>
        {chosen && (
          <p className="flex items-center gap-2 text-xs text-ink-muted">
            <Tick />
            Decision saved{isVat ? "" : ". The return is unchanged"}
            {saved && <span className="num text-ink-dim">{fmtTime(saved.at)}</span>}
          </p>
        )}
      </div>
    </article>
  );
}
