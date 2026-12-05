"use client";

import { useEffect, useState } from "react";
import { FileText, FileJson, Sheet, Image as ImageIcon, Mic, Mail, File } from "lucide-react";
import { API, FileRow, get } from "@/lib/api";
import { useDesk } from "@/components/shell";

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
        <h1 className="text-2xl font-medium text-ink">Ingest</h1>
        <p className="text-sm text-ink-muted">
          {files.length} files in the watched folders, {read.length} read into the ledger,{" "}
          <span className="num">{read.reduce((a, f) => a + f.rows_read, 0)}</span> rows
        </p>
      </div>
      {groups.map((g) => (
        <section key={g.key} aria-labelledby={`${g.key}-h`}>
          <div className="mb-3 flex items-baseline gap-3">
            <h2 id={`${g.key}-h`} className="text-xl font-medium text-ink">{g.title}</h2>
            {g.rows[0] && <span className="num text-xs text-ink-dim">{root(g.rows[0].file)}</span>}
          </div>
          {g.rows.length === 0 ? (
            <p className="text-sm text-ink-muted">No files here yet. New files dropped into the folder show up on reload.</p>
          ) : (
            <ul className="rounded-md border border-line bg-bg-surface">
              <li className="flex items-center gap-4 border-b border-line px-6 py-2 text-xs text-ink-dim">
                <span className="w-4" />
                <span className="flex-1">File</span>
                <span className="w-40">Type</span>
                <span className="w-28 text-right">Rows read</span>
                <span className="w-20 text-right">Size</span>
              </li>
              {g.rows.map((f) => {
                const ext = f.file.split(".").pop()?.toLowerCase() || "";
                const Icon = ICON[ext] || File;
                return (
                  <li key={f.file} className="border-b border-line last:border-b-0">
                    <button
                      onClick={() => openSource({ file: f.file })}
                      className="flex min-h-11 w-full items-center gap-4 px-6 py-2 text-left text-sm transition-colors duration-150 hover:bg-bg-raised"
                    >
                      <Icon size={16} strokeWidth={1.5} className="shrink-0 text-ink-dim" />
                      <span className="num min-w-0 flex-1 truncate text-ink" title={f.file}>
                        {f.file.replace(root(f.file) + "/", "")}
                      </span>
                      <span className="w-40 text-ink-muted">{f.kind}</span>
                      <span className={`num w-28 text-right ${f.rows_read ? "text-ink" : "text-ink-dim"}`}>
                        {f.rows_read ? f.rows_read : "not read yet"}
                      </span>
                      <span className="num w-20 text-right text-ink-dim">{size(f.bytes)}</span>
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
