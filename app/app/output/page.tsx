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

const KIND: Record<string, { label: string; amount: string }> = {
  vat: { label: "VAT return", amount: "VAT charged" },
  cis: { label: "CIS, does not change the return", amount: "Over-deducted" },
  query: { label: "Question for Sam's records", amount: "Paid out, unmatched" },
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
  const flags = [...ret.flags].sort((a, b) => ORDER.indexOf(a.kind || "vat") - ORDER.indexOf(b.kind || "vat"));
  const waiting: Record<string, number> = {};
  flags.filter((f) => !choiceOf(f)).forEach((f) => (waiting[f.decides] = (waiting[f.decides] || 0) + 1));
  const countLine =
    flags.length === 0
      ? "Nothing needs a decision"
      : allDecided
        ? "All decided"
        : Object.entries(waiting)
            .map(([who, n]) => `${n} for ${who}`)
            .join(", ");
  const note = ret.notes?.[0];
  const moreNotes = ret.notes?.slice(1) || [];
  const declined = ret.declined || [];

  const sources = (n: string) => {
    const list = ret.boxes[n].sources;
    if (list.length === 0) return <p className="py-3 pl-9 text-[13px] text-ink-muted">{DERIVED[n] || "No ledger rows feed this box yet"}</p>;
    return (
      <ul aria-label={`Sources for box ${n}`} className="max-h-72 overflow-auto pb-2 pl-9">
        {list.map((s, i) => (
          <li key={(s.id || s.file) + i}>
            <button
              onClick={() => openSource(s)}
              className="flex min-h-9 w-full items-center gap-4 py-1 text-left text-[13px] text-ink-muted transition-colors duration-150 hover:text-ink"
            >
              <span className="num w-40 shrink-0 truncate">{s.id}</span>
              <span className="min-w-0 flex-1 truncate">
                {baseName(s.file)} {where(s)}
              </span>
              <span className="num shrink-0 text-right text-ink">{s.amount != null && boxMoney(n, s.amount)}</span>
            </button>
          </li>
        ))}
      </ul>
    );
  };

  const boxRow = (n: string) => (
    <li key={n} className="border-t border-line">
      <button
        onClick={() => setBox(box === n ? null : n)}
        aria-expanded={box === n}
        className={`-mx-3 flex h-11 w-[calc(100%+1.5rem)] items-center gap-4 rounded-md px-3 text-left transition-colors duration-150 hover:bg-bg-raised ${
          box === n ? "bg-bg-raised" : ""
        }`}
      >
        <span className="num w-5 shrink-0 text-[13px] text-ink-dim">{n}</span>
        <span className="flex-1 truncate text-[15px] text-ink">{LABELS[n]}</span>
        <span className="num text-[15px] text-ink">{boxMoney(n, ret.boxes[n].value)}</span>
      </button>
      {box === n && sources(n)}
    </li>
  );

  return (
    <div className="mx-auto max-w-3xl">
      <header className="flex items-start justify-between gap-6">
        <div>
          <h1 className="font-serif text-3xl font-normal text-ink">VAT return</h1>
          <p className="mt-1 text-[15px] text-ink-muted">
            <span className="capitalize">{ret.client}</span>, {fmtDate(ret.period[0])} to {fmtDate(ret.period[1])}
          </p>
        </div>
        <a
          href={`${API}/api/workpaper.xlsx`}
          className="mt-2 flex shrink-0 items-center gap-2 text-[13px] text-ink-muted transition-colors duration-150 hover:text-ink"
        >
          <Download size={16} strokeWidth={1.5} />
          Download working paper
        </a>
      </header>

      <section className="py-12">
        <button
          onClick={() => setBox(box === "5" ? null : "5")}
          aria-expanded={box === "5"}
          title="Show how this figure is worked out"
          className="block text-left"
        >
          <span className="flex items-center gap-2 text-[15px] text-ink-muted">
            {LABELS["5"]}
            {signed && <Tick label="Return complete and every flag decided by a person" />}
          </span>
          <span className="mt-2 block font-serif text-[72px] leading-[80px] tabular-nums lining-nums text-ink">{money(box5)}</span>
        </button>
        {box === "5" && sources("5")}
        {note && (
          <p className="mt-4 max-w-xl text-[15px] text-ink-muted">
            {note.text}{" "}
            {note.sources?.[0] && (
              <button onClick={() => openSource(note.sources![0])} className={`${link} whitespace-nowrap`}>
                See the bank line
              </button>
            )}
          </p>
        )}
        {moreNotes.length > 0 && (
          <Fold closed={`Show ${moreNotes.length} more ${moreNotes.length === 1 ? "note" : "notes"}`} className="mt-3">
            <ul className="mt-3 max-w-xl space-y-4">
              {moreNotes.map((n) => (
                <li key={n.id}>
                  <p className="text-[15px] text-ink-muted">{n.text}</p>
                  <SourceLinks sources={n.sources} />
                </li>
              ))}
            </ul>
          </Fold>
        )}
        {!ret.complete && (
          <p className="mt-6 border-l-2 border-warn pl-4 text-[15px] text-ink">Not complete yet: {ret.missing.join(", ")}</p>
        )}
      </section>

      <section aria-label="The nine boxes">
        <ul className="border-b border-line">{["1", "4", "6", "7"].map(boxRow)}</ul>
        <Fold closed="Show all nine boxes" open="Hide the other boxes" className="mt-3">
          <ul className="mt-3 border-b border-line">{["2", "3", "8", "9"].map(boxRow)}</ul>
        </Fold>
      </section>

      <section aria-labelledby="queue-h" className="mt-16">
        <h2 id="queue-h" className="font-serif text-2xl font-normal text-ink">Needs a decision</h2>
        <p className="mt-1 text-[15px] text-ink-muted">{countLine}</p>
        {error && <p className="mt-4 border-l-2 border-bad pl-4 text-[15px] text-ink">{error}</p>}
        <div className="mt-8 divide-y divide-line border-t border-line">
          {flags.map((f) => (
            <FlagCard key={f.id} flag={f} saved={[...log].reverse().find((l) => l.ref === f.id)} onError={setError} />
          ))}
        </div>
      </section>

      {declined.length > 0 && (
        <section aria-label="Left out of the return" className="mt-12 border-t border-line pt-6">
          <Fold
            closed={`${declined.length} ${declined.length === 1 ? "kind" : "kinds"} of payment left out of the return, and why`}
            open={`Hide the ${declined.length} ${declined.length === 1 ? "kind" : "kinds"} of payment left out of the return`}
          >
            <ul className="mt-4 divide-y divide-line">
              {declined.map((d, i) => (
                <li key={i} className="py-3">
                  <div className="flex items-baseline gap-4">
                    <p className="flex-1 text-[15px] text-ink">
                      {d.text}
                      {d.count != null && (
                        <span className="ml-2 text-[13px] text-ink-dim">
                          {d.count} {d.count === 1 ? "line" : "lines"}
                        </span>
                      )}
                    </p>
                    <span className="num shrink-0 text-right text-[15px] text-ink">{d.amount != null && money(d.amount)}</span>
                  </div>
                  {!d.text.includes(d.reason) && <p className="mt-1 text-[13px] text-ink-muted">{d.reason}</p>}
                  <SourceLinks sources={d.sources} />
                </li>
              ))}
            </ul>
          </Fold>
        </section>
      )}

      <section aria-labelledby="log-h" className="mt-16">
        <h2 id="log-h" className="font-serif text-2xl font-normal text-ink">Decision log</h2>
        {log.length === 0 ? (
          <p className="mt-2 text-[15px] text-ink-muted">Nothing yet. Decisions made here or by voice are written down as they happen.</p>
        ) : (
          <ol className="mt-4 divide-y divide-line border-y border-line">
            {[...log].reverse().map((l, i) => (
              <li key={i} title={l.ref || undefined} className="flex items-baseline gap-4 py-3">
                <span className="w-28 shrink-0 text-[13px] tabular-nums text-ink-dim">{fmtTime(l.at)}</span>
                <span className="flex-1 text-[15px] text-ink">{l.text}</span>
              </li>
            ))}
          </ol>
        )}
      </section>
    </div>
  );
}

const link = "text-[13px] text-ink-muted underline-offset-2 transition-colors duration-150 hover:text-ink hover:underline";

function Fold({ closed, open = "Hide", className = "", children }: { closed: string; open?: string; className?: string; children: React.ReactNode }) {
  const [on, setOn] = useState(false);
  return (
    <div className={className}>
      <button onClick={() => setOn(!on)} aria-expanded={on} className={`${link} min-h-6 text-left`}>
        {on ? open : closed}
      </button>
      {on && children}
    </div>
  );
}

function SourceLinks({ sources }: { sources?: Source[] }) {
  const { openSource } = useDesk();
  const [all, setAll] = useState(false);
  if (!sources?.length) return null;
  const shown = all ? sources : sources.slice(0, 3);
  return (
    <p className="mt-1 flex flex-wrap gap-x-4 gap-y-1">
      {shown.map((s, i) => (
        <button key={i} onClick={() => openSource(s)} className={link}>
          {baseName(s.file)} {where(s)}
        </button>
      ))}
      {sources.length > 3 && (
        <button onClick={() => setAll(!all)} aria-expanded={all} className={link}>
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
  const evidence = all ? flag.evidence : flag.evidence.slice(0, 4);
  const v = flag.verification;
  const picked = flag.options.find((o) => o.id === chosen);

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
    <article className="py-8">
      <p className="text-[13px] text-ink-dim">
        {kind.label}
        {flag.decides !== "Fiona" && ` · ${flag.decides} decides`}
      </p>
      <div className="mt-1 flex items-start gap-6">
        <h3 title={flag.title_plain} className="line-clamp-2 flex-1 text-[17px] font-medium leading-6 text-ink">
          {flag.title_plain}
        </h3>
        <span title={kind.amount} className="num shrink-0 text-[17px] leading-6 text-ink">
          {money(flag.amount)}
        </span>
      </div>
      <div className="mt-4 flex flex-wrap gap-2">
        {flag.options.map((o) => {
          const on = chosen === o.id;
          return (
            <button
              key={o.id}
              onClick={() => pick(o.id)}
              disabled={busy !== null}
              aria-pressed={on}
              title={o.effect}
              className={`flex h-11 items-center gap-2 rounded-md border px-4 text-[15px] text-ink transition-colors duration-150 disabled:opacity-60 ${
                on ? "border-accent bg-accent-weak" : "border-line-strong hover:bg-bg-raised"
              }`}
            >
              {busy === o.id ? "Saving" : o.label}
              {on && <Tick className="shrink-0" />}
            </button>
          );
        })}
      </div>
      {picked && (
        <p className="mt-2 text-[13px] text-ink-muted">
          {picked.effect}
          {saved && <span className="text-ink-dim"> · saved {fmtTime(saved.at)}</span>}
        </p>
      )}
      <Fold closed={`Show evidence (${flag.evidence.length})`} open="Hide evidence" className="mt-3">
        <div className="mt-4 space-y-4">
          <p className="text-[15px] text-ink">{flag.question}</p>
          <p className="text-[13px] text-ink-muted">
            {flag.rule} {flag.rule_ref}
          </p>
          {v && (
            <p className="border-l-2 border-warn pl-4 text-[13px] text-ink-muted">
              Verification number on the statement <span className="num text-ink">{v.on_statement}</span>, on the agreement{" "}
              <span className="num text-ink">{v.on_agreement}</span>. {v.matches ? "They match" : "They do not match"}
            </p>
          )}
          {!!flag.accounts?.length && (
            <p className="text-[13px] text-ink-muted">
              Paid into <span className="num text-ink">{flag.accounts.join(", then ")}</span>
            </p>
          )}
          {!!flag.payments?.length && (
            <div className="overflow-x-auto">
              <table className="w-full text-right text-[13px]">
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
                  {flag.payments.map((p) => (
                    <tr key={p.doc_ref} className={`h-9 border-t border-line ${Number(p.over_deducted) > 0 ? "text-ink" : "text-ink-dim"}`}>
                      <td className="text-left">{p.doc_ref}</td>
                      <td className="pl-3">{money(p.labour)}</td>
                      <td className="pl-3">{money(p.received)}</td>
                      <td className="pl-3">{money(p.cis_deducted)}</td>
                      <td className="pl-3">{pct.format(Number(p.rate_on_labour))}</td>
                      <td className="pl-3">{money(p.over_deducted)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {!!flag.items?.length && (
            <table className="w-full text-[13px]">
              <tbody>
                {flag.items.map((it) => (
                  <tr key={it.label} className="h-9 border-t border-line">
                    <td className="text-ink">{it.label}</td>
                    <td className="pl-3 text-right text-ink-dim">
                      {it.count} {it.count === 1 ? "line" : "lines"}
                    </td>
                    <td className="num w-28 text-right text-ink">{money(it.total)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
          <ul className="divide-y divide-line border-t border-line">
            {evidence.map((e, i) => (
              <li key={i}>
                <button
                  onClick={() => openSource(e)}
                  title={facts(e).join(" · ") || undefined}
                  className="-mx-3 block w-[calc(100%+1.5rem)] rounded-md px-3 py-2 text-left transition-colors duration-150 hover:bg-bg-raised"
                >
                  <span className="flex items-baseline gap-4">
                    {e.quote ? (
                      <span className="min-w-0 flex-1 text-[15px] text-ink">&ldquo;{e.quote}&rdquo;</span>
                    ) : (
                      <span className={`min-w-0 flex-1 truncate text-[15px] text-ink ${e.doc_ref ? "num" : ""}`}>
                        {e.doc_ref || e.description || baseName(e.file)}
                      </span>
                    )}
                    <span className="num shrink-0 text-right text-[13px] text-ink-muted">{facts(e)[0]}</span>
                  </span>
                  <span className="block truncate text-xs text-ink-dim">
                    {[e.date, baseName(e.file), where(e), e.read_by && `read by ${e.read_by}`].filter(Boolean).join(" · ")}
                  </span>
                </button>
              </li>
            ))}
          </ul>
          {flag.evidence.length > 4 && (
            <button onClick={() => setAll(!all)} aria-expanded={all} className={link}>
              {all ? "Show fewer" : `Show all ${flag.evidence.length}`}
            </button>
          )}
        </div>
      </Fold>
    </article>
  );
}
