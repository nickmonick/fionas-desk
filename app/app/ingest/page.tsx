"use client";

import { useEffect, useState } from "react";
import { FileText, FileJson, Sheet, Image as ImageIcon, Mic, Mail, File } from "lucide-react";
import { API, FileRow, get, money } from "@/lib/api";
import { useDesk } from "@/components/shell";
import { Tick } from "@/components/tick";

const ICON: Record<string, typeof File> = {
  pdf: FileText,
  json: FileJson,
  csv: Sheet,
  xlsx: Sheet,
  jpg: ImageIcon,
  jpeg: ImageIcon,
  opus: Mic,
  eml: Mail,
  txt: FileText,
  md: FileText,
};
const size = (b: number) => (b < 1024 ? `${b} B` : b < 1048576 ? `${(b / 1024).toFixed(1)} KB` : `${(b / 1048576).toFixed(1)} MB`);
const root = (f: string) => f.split("/").slice(0, 3).join("/");

export default function IngestPage() {
  const { openSource } = useDesk();
  const [files, setFiles] = useState<FileRow[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    get<FileRow[]>("/api/files").then(setFiles).catch((e) => setError(e.message));
  }, []);

  if (error)
    return (
      <p className="text-ink-muted">
        Could not reach the backend at <span className="num">{API}</span> ({error}). Start it with{" "}
        <span className="num">.venv/bin/python -m backend.api</span>, then reload.
      </p>
    );
  if (!files) return <p className="text-ink-dim">Loading files</p>;

  const groups = [
    { key: "this-week", title: "Arrived this week", rows: files.filter((f) => f.folder === "this-week") },
    { key: "quarter", title: "Quarter records", rows: files.filter((f) => f.folder === "quarter") },
  ];
  const read = files.filter((f) => f.rows_read > 0);

  return (
    <div className="space-y-10">
      <div>
        <h1 className="font-serif text-3xl font-normal text-ink">Ingest</h1>
        <p className="mt-1 text-sm text-ink-muted">
          {files.length} files in the watched folders, {read.length} read into the ledger,{" "}
          <span className="num">{read.reduce((a, f) => a + f.rows_read, 0)}</span> rows
        </p>
      </div>
      {groups.map((g) => (
        <section key={g.key} aria-labelledby={`${g.key}-h`}>
          <div className="mb-3 flex items-baseline gap-3">
            <h2 id={`${g.key}-h`} className="text-lg font-medium text-ink">{g.title}</h2>
            {g.rows[0] && <span className="num text-xs text-ink-dim">{root(g.rows[0].file)}</span>}
          </div>
          {g.rows.length === 0 ? (
            <p className="text-sm text-ink-muted">Nothing here yet. Files dropped into the folder show up on reload.</p>
          ) : (
            <ul className="overflow-hidden rounded-md border border-line bg-bg-surface">
              <li className="flex h-9 items-center gap-4 border-b border-line px-6 text-xs text-ink-dim">
                <span className="w-4" />
                <span className="flex-1">File</span>
                <span className="w-40">Type</span>
                <span className="w-36 text-right">Ledger rows</span>
                <span className="w-20 text-right">Size</span>
              </li>
              {g.rows.map((f) => {
                const ext = f.file.split(".").pop()?.toLowerCase() || "";
                const Icon = ICON[ext] || File;
                const c = f.checks;
                const dup = c?.duplicate_of ? [c.duplicate_of].flat() : [];
                const rel = f.file.replace(root(f.file) + "/", "");
                const cut = rel.lastIndexOf("/") + 1;
                return (
                  <li key={f.file} className="border-b border-line last:border-b-0">
                    <button
                      onClick={() => openSource({ file: f.file })}
                      className="block w-full px-6 text-left text-sm transition-colors duration-150 hover:bg-bg-raised"
                    >
                      <span className="flex h-11 items-center gap-4">
                      <Icon size={16} strokeWidth={1.5} className="shrink-0 text-ink-dim" />
                      <span className="num flex min-w-0 flex-1 items-baseline" title={f.file}>
                        {cut > 0 && <span className="max-w-40 shrink-[2] truncate text-ink-dim">{rel.slice(0, cut)}</span>}
                        <span className="min-w-0 truncate text-ink">{rel.slice(cut)}</span>
                        {g.key === "this-week" && <span className="ml-3 shrink-0 font-sans text-xs text-accent">New</span>}
                      </span>
                      <span className="w-40 text-ink-muted">{f.kind}</span>
                      <span className={`num w-36 text-right ${f.rows_read ? "text-ink" : "text-ink-dim"}`}>
                        {f.rows_read ? f.rows_read : dup.length ? "duplicate, none kept" : "not in the ledger"}
                      </span>
                      <span className="num w-20 text-right text-ink-dim">{size(f.bytes)}</span>
                      </span>
                      {c && (
                        <span className="flex flex-wrap items-center gap-x-4 gap-y-1 pb-3 pl-8 text-xs text-ink-muted">
                          <span>{c.format}</span>
                          {c.account && <span className="num">{c.account}</span>}
                          <span>
                            <span className="num">{c.rows_read}</span> lines read
                          </span>
                          <span className={c.duplicates_dropped ? "text-ink" : ""}>
                            <span className="num">{c.duplicates_dropped}</span> of <span className="num">{c.rows_read}</span> dropped as
                            duplicates{dup.length ? ` of ${dup.map((d) => d.split("/").slice(-2).join("/")).join(", ")}` : ""}
                          </span>
                          <span>
                            <span className="num">{c.rows_kept}</span> kept
                          </span>
                          {c.opening_balance != null && (
                            <span>
                              opening <span className="num">{money(c.opening_balance)}</span>
                            </span>
                          )}
                          {c.closing_balance != null && (
                            <span>
                              closing <span className="num">{money(c.closing_balance)}</span>
                            </span>
                          )}
                          {c.balance_rolls != null &&
                            (c.balance_rolls ? (
                              <span className="flex items-center gap-1 text-ink">
                                <Tick label="Balance checked line by line" />
                                balance rolls line by line
                              </span>
                            ) : (
                              <span className="text-bad">balance does not roll</span>
                            ))}
                        </span>
                      )}
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
        </section>
      ))}
    </div>
  );
}
