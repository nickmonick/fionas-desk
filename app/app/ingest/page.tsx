"use client";

import { useEffect, useState } from "react";
import { ChevronRight } from "lucide-react";
import { API, FileRow, baseName, get, money } from "@/lib/api";
import { useDesk } from "@/components/shell";
import { Tick } from "@/components/tick";

const NOUN: Record<string, [string, string]> = {
  "Text or transcript": ["text file", "text files"],
  "PDF document": ["PDF", "PDFs"],
};
const count = (n: number, kind: string) => {
  const [one, many] = NOUN[kind] || [kind.toLowerCase(), `${kind.toLowerCase()}s`];
  return `${n} ${n === 1 ? one : many}`;
};
const list = (parts: string[]) => (parts.length > 1 ? `${parts.slice(0, -1).join(", ")} and ${parts[parts.length - 1]}` : parts[0] || "");
const human = (s: string) => {
  const t = s.replace(/-/g, " ");
  return t.charAt(0).toUpperCase() + t.slice(1);
};
const parent = (file: string) => file.split("/").slice(3, -1).join("/");
const folderOf = (file: string) => {
  const p = file.split("/");
  return p.length > 4 ? p[3] : "";
};

function CheckLine({ f }: { f: FileRow }) {
  const c = f.checks;
  if (!c) return null;
  const dup = c.duplicate_of ? [c.duplicate_of].flat() : [];
  const balances = c.opening_balance != null && c.closing_balance != null;
  return (
    <span className="mt-1 flex items-baseline gap-2 text-[13px] text-ink-muted">
      {dup.length ? (
        <span>
          Same statement as {dup.map((d) => d.split("/").slice(-2).join("/")).join(", ")}, {c.duplicates_dropped} of {c.rows_read} lines
          dropped as duplicates
        </span>
      ) : (
        <>
          {c.balance_rolls && <Tick className="shrink-0 self-center" label="Balance checked line by line" />}
          <span className={c.balance_rolls === false ? "text-bad" : ""}>
            {c.rows_read} lines read
            {balances &&
              (c.balance_rolls === false
                ? `, balance does not roll from ${money(c.opening_balance!)} to ${money(c.closing_balance!)}`
                : `, balance rolls from ${money(c.opening_balance!)} to ${money(c.closing_balance!)}`)}
            {!balances && c.balance_rolls === false && ", balance does not roll"}
          </span>
        </>
      )}
    </span>
  );
}

function FileList({ rows, open }: { rows: FileRow[]; open: (f: FileRow) => void }) {
  return (
    <ul>
      {rows.map((f) => (
        <li key={f.file}>
          <button
            onClick={() => open(f)}
            title={f.file}
            className="flex min-h-9 w-full items-baseline gap-4 py-2 text-left text-[13px] transition-colors duration-150 hover:text-accent"
          >
            <span className="min-w-0 flex-1">
              <span className="block truncate text-ink">{baseName(f.file)}</span>
              <CheckLine f={f} />
            </span>
            <span className="shrink-0 text-ink-dim">{f.kind}</span>
            <span className={`w-16 shrink-0 text-right ${f.rows_read ? "num text-ink" : "text-ink-dim"}`}>
              {f.rows_read || "not read"}
            </span>
          </button>
        </li>
      ))}
    </ul>
  );
}

export default function IngestPage() {
  const { openSource } = useDesk();
  const [files, setFiles] = useState<FileRow[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [showRest, setShowRest] = useState(false);
  const [openFolders, setOpenFolders] = useState<Record<string, boolean>>({});

  useEffect(() => {
    get<FileRow[]>("/api/files").then(setFiles).catch((e) => setError(e.message));
  }, []);

  if (error)
    return (
      <p className="mx-auto max-w-3xl text-ink-muted">
        Could not reach the backend at <span className="num">{API}</span> ({error}). Start it with{" "}
        <span className="num">.venv/bin/python -m backend.api</span>, then reload.
      </p>
    );
  if (!files) return <p className="mx-auto max-w-3xl text-ink-dim">Loading files</p>;

  const open = (f: FileRow) => openSource({ file: f.file });
  const read = files.filter((f) => f.rows_read > 0);
  const week = files.filter((f) => f.folder === "this-week");
  const lead = week.filter((f) => f.checks || f.rows_read > 0);
  const rest = week.filter((f) => !f.checks && !f.rows_read);
  const kinds = new Map<string, number>();
  rest.forEach((f) => kinds.set(f.kind, (kinds.get(f.kind) || 0) + 1));
  const restLine = list([...kinds].sort((a, b) => b[1] - a[1]).map(([k, n]) => count(n, k)));

  const folders = new Map<string, FileRow[]>();
  files
    .filter((f) => f.folder === "quarter")
    .forEach((f) => {
      const k = folderOf(f.file);
      folders.set(k, [...(folders.get(k) || []), f]);
    });
  const folderRows = [...folders].sort((a, b) => (a[0] === "" ? 1 : b[0] === "" ? -1 : a[0].localeCompare(b[0])));

  return (
    <div className="mx-auto max-w-3xl">
      <h1 className="font-serif text-3xl font-normal text-ink">Ingest</h1>
      <p className="mt-2 text-[13px] text-ink-muted">
        {files.length} files in the watched folders, {read.length} read into the ledger,{" "}
        {read.reduce((a, f) => a + f.rows_read, 0)} rows
      </p>

      <section className="mt-14" aria-labelledby="week-h">
        <h2 id="week-h" className="font-serif text-2xl font-normal text-ink">Arrived this week</h2>
        {week.length === 0 ? (
          <p className="mt-6 text-[13px] text-ink-muted">Nothing here yet. Files dropped into the folder show up on reload.</p>
        ) : (
          <>
            <ul className="mt-6 divide-y divide-line">
              {lead.map((f) => (
                <li key={f.file}>
                  <button
                    onClick={() => open(f)}
                    title={f.file}
                    className="flex w-full items-baseline gap-6 py-4 text-left transition-colors duration-150 hover:bg-bg-raised"
                  >
                    <span className="min-w-0 flex-1">
                      <span className="flex items-baseline gap-3">
                        <span className="truncate text-[15px] font-medium text-ink">{baseName(f.file)}</span>
                        <span className="shrink-0 text-[13px] text-accent">New</span>
                      </span>
                      <span className="mt-1 block truncate text-[13px] text-ink-dim">{parent(f.file)}</span>
                      <CheckLine f={f} />
                    </span>
                    <span className="shrink-0 text-right">
                      {f.rows_read ? (
                        <>
                          <span className="num text-[15px] text-ink">{f.rows_read}</span>
                          <span className="ml-2 text-[13px] text-ink-muted">ledger rows</span>
                        </>
                      ) : (
                        <span className="text-[13px] text-ink-dim">none kept</span>
                      )}
                    </span>
                  </button>
                </li>
              ))}
            </ul>
            {rest.length > 0 && (
              <div className="mt-6">
                <p className="text-[13px] text-ink-muted">
                  {restLine} {rest.length === 1 ? "was" : "were"} not read into the ledger.{" "}
                  <button
                    aria-expanded={showRest}
                    onClick={() => setShowRest(!showRest)}
                    className="text-ink-muted underline-offset-4 transition-colors duration-150 hover:text-ink hover:underline"
                  >
                    {showRest ? "Hide" : "Show files"}
                  </button>
                </p>
                {showRest && (
                  <div className="mt-3">
                    <FileList rows={rest} open={open} />
                  </div>
                )}
              </div>
            )}
          </>
        )}
      </section>

      <section className="mt-16" aria-labelledby="quarter-h">
        <h2 id="quarter-h" className="font-serif text-2xl font-normal text-ink">Quarter records</h2>
        {folderRows.length === 0 ? (
          <p className="mt-6 text-[13px] text-ink-muted">Nothing here yet. Files dropped into the folder show up on reload.</p>
        ) : (
          <ul className="mt-6 divide-y divide-line">
            {folderRows.map(([k, rows]) => {
              const total = rows.reduce((a, f) => a + f.rows_read, 0);
              const isOpen = !!openFolders[k];
              return (
                <li key={k}>
                  <button
                    aria-expanded={isOpen}
                    onClick={() => setOpenFolders({ ...openFolders, [k]: !isOpen })}
                    className="flex h-12 w-full items-center gap-3 text-left transition-colors duration-150 hover:bg-bg-raised"
                  >
                    <ChevronRight
                      size={16}
                      strokeWidth={1.5}
                      aria-hidden
                      className={`shrink-0 text-ink-dim ${isOpen ? "rotate-90" : ""}`}
                    />
                    <span className="text-[15px] text-ink">{k ? human(k) : "Other files"}</span>
                    <span className="flex-1 text-[13px] text-ink-muted">
                      {rows.length} {rows.length === 1 ? "file" : "files"}
                    </span>
                    {total ? (
                      <span className="num text-[15px] text-ink">{total}</span>
                    ) : (
                      <span className="text-[13px] text-ink-dim">not read</span>
                    )}
                  </button>
                  {isOpen && (
                    <div className="pb-4 pl-7">
                      <FileList rows={rows} open={open} />
                    </div>
                  )}
                </li>
              );
            })}
          </ul>
        )}
      </section>
    </div>
  );
}
