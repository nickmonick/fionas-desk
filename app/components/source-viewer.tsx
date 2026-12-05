"use client";

import { useEffect, useRef, useState } from "react";
import { X, ExternalLink } from "lucide-react";
import { Source, sourceUrl, where } from "@/lib/api";

const ext = (f: string) => f.split(".").pop()?.toLowerCase() || "";

export function SourceViewer({ src, onClose }: { src: Source; onClose: () => void }) {
  const url = sourceUrl(src.file);
  const kind = ext(src.file);
  const [text, setText] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const mark = useRef<HTMLDivElement>(null);
  const isText = ["csv", "json", "txt", "md", "eml"].includes(kind);
  const rows = text?.split("\n") ?? [];
  const nth = rows.flatMap((l, i) => (l.includes('"TransactionId"') ? [i + 1] : []));
  const targets = new Set<number | undefined>(
    kind === "csv" && src.row != null
      ? [src.row]
      : kind === "json" && src.row != null
        ? [nth[src.row - 1]]
        : src.lines?.length
          ? src.lines
          : [src.line],
  );

  useEffect(() => {
    setText(null);
    setErr(null);
    if (!isText) return;
    fetch(url)
      .then((r) => (r.ok ? r.text() : Promise.reject(new Error(`the backend returned ${r.status} for this file`))))
      .then(setText)
      .catch((e) => setErr(String(e.message || e)));
  }, [url, isText]);

  useEffect(() => {
    mark.current?.scrollIntoView({ block: "center" });
  }, [text]);

  useEffect(() => {
    const k = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  }, [onClose]);

  const loc = where(src);

  return (
    <>
    <div aria-hidden onClick={onClose} className="fixed inset-0 z-[60] bg-[rgba(31,27,22,0.3)]" />
    <aside
      aria-label="Source file"
      className="fixed inset-y-3 right-3 z-[60] flex w-[calc(100%-1.5rem)] max-w-[56rem] flex-col overflow-hidden rounded-lg border border-line-strong bg-bg-surface"
    >
      <header className="flex items-center gap-1 border-b border-line py-3 pl-5 pr-3">
        <div className="min-w-0 flex-1">
          <p className="num truncate text-sm text-ink" title={src.file}>{src.file}</p>
          <p className="mt-1 text-xs text-ink-dim">
            {loc ? <span className="num">{loc}</span> : "Whole file"}
            {src.doc_ref ? <span className="num"> {src.doc_ref}</span> : null}
          </p>
        </div>
        <a
          href={url}
          target="_blank"
          rel="noreferrer"
          className="grid h-9 w-9 shrink-0 place-items-center rounded text-ink-muted transition-colors duration-150 hover:bg-bg-raised hover:text-ink"
          aria-label="Open the raw file in a new tab"
        >
          <ExternalLink size={16} strokeWidth={1.5} />
        </a>
        <button
          onClick={onClose}
          className="grid h-9 w-9 shrink-0 place-items-center rounded text-ink-muted transition-colors duration-150 hover:bg-bg-raised hover:text-ink"
          aria-label="Close source"
        >
          <X size={16} strokeWidth={1.5} />
        </button>
      </header>
      {src.quote ? (
        <blockquote className="mx-5 mt-4 rounded-sm border-l-2 border-accent bg-accent-weak px-4 py-3 text-sm text-ink">{src.quote}</blockquote>
      ) : null}
      <div className="min-h-0 flex-1 overflow-auto">
        {kind === "pdf" ? (
          <iframe title={src.file} src={`${url}#page=${src.page || 1}&toolbar=0&navpanes=0&view=FitH`} className="h-full w-full bg-white" />
        ) : ["jpg", "jpeg", "png"].includes(kind) ? (
          <img src={url} alt={src.file} className="mx-auto max-w-full p-5" />
        ) : ["opus", "mp3", "m4a", "ogg", "wav"].includes(kind) ? (
          <div className="p-5">
            <audio controls src={url} className="w-full" />
          </div>
        ) : isText ? (
          err ? (
            <p className="p-5 text-sm text-ink-muted">Could not load {src.file}: {err}</p>
          ) : text == null ? (
            <p className="p-5 text-sm text-ink-dim">Loading the file</p>
          ) : (
            <pre className="num w-max min-w-full bg-bg-surface py-3 text-sm leading-6 text-ink-muted">
              {rows.map((l, i) => {
                const hit = targets.has(i + 1);
                return (
                  <div
                    key={i}
                    ref={hit && !targets.has(i) ? mark : undefined}
                    className={hit ? "border-l-2 border-accent bg-accent-weak text-ink" : "border-l-2 border-transparent"}
                  >
                    <span className="inline-block w-14 select-none pr-4 text-right text-ink-dim">{i + 1}</span>
                    {l}
                  </div>
                );
              })}
            </pre>
          )
        ) : (
          <p className="p-5 text-sm text-ink-muted">
            This file type does not preview here. Use the open button above to download it
          </p>
        )}
      </div>
    </aside>
    </>
  );
}
