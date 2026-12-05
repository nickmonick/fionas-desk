export const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8787";
export const AGENT_ID = process.env.NEXT_PUBLIC_ELEVENLABS_AGENT_ID || "";
export const N8N_URL = process.env.NEXT_PUBLIC_N8N_WEBHOOK_URL || "";

export type Source = {
  id?: string;
  amount?: string;
  file: string;
  page?: number;
  row?: number;
  line?: number;
  lines?: number[];
  doc_ref?: string;
  vat?: string;
  quote?: string;
  date?: string;
  description?: string;
  account?: string;
  labour?: string;
  materials?: string;
  invoice_total?: string;
  received?: string;
  cis_deducted?: string;
  rate_on_labour?: string;
  materials_declared?: string;
  read_by?: string;
};
export type Option = { id: string; label: string; effect: string };
export type Decision = { flag_id: string; choice: string; by: string; at: string; note?: string };
export type Payment = {
  doc_ref: string;
  date: string;
  account?: string;
  labour: string;
  materials?: string;
  received: string;
  cis_deducted: string;
  rate_on_labour: string;
  expected_cis: string;
  over_deducted: string;
};
export type Flag = {
  id: string;
  kind?: "vat" | "cis" | "query";
  title_plain: string;
  amount: string;
  rule: string;
  rule_ref: string;
  evidence: Source[];
  invoices?: string[];
  payments?: Payment[];
  verification?: { on_statement: string; on_agreement: string; matches: boolean };
  accounts?: string[];
  items?: { code?: string; label: string; count: number; total: string }[];
  decides: string;
  question: string;
  options: Option[];
  decision: Decision | string | null;
};
export const choiceOf = (f: Flag) => (typeof f.decision === "string" ? f.decision : f.decision?.choice ?? null);
export type Box = { value: string; sources: Source[] };
export type VatReturn = {
  client: string;
  period: [string, string];
  boxes: Record<string, Box>;
  complete: boolean;
  missing: string[];
  flags: Flag[];
  notes?: { id: string; text: string; sources?: Source[] }[];
  declined?: { text: string; amount?: string; reason: string; count?: number; sources?: Source[] }[];
};
export type Checks = {
  format: string;
  account?: string;
  rows_read: number;
  duplicates_dropped: number;
  rows_kept: number;
  opening_balance?: string;
  closing_balance?: string;
  balance_rolls?: boolean;
  duplicate_of?: string[] | string;
};
export type FileRow = { file: string; folder: "quarter" | "this-week"; kind: string; rows_read: number; bytes: number; checks?: Checks };
export type LogRow = { at: string; text: string; ref?: string | null };

export async function get<T>(path: string): Promise<T> {
  const r = await fetch(API + path, { cache: "no-store" });
  if (!r.ok) throw new Error(`${path} returned ${r.status}`);
  return r.json();
}

export async function decide(flag_id: string, choice: string, by = "Fiona") {
  const r = await fetch(API + "/api/decide", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ flag_id, choice, by }),
  });
  const body = await r.json();
  if (!r.ok) throw new Error(body.error || `decide returned ${r.status}`);
  window.dispatchEvent(new CustomEvent("desk:changed", { detail: body.return }));
  return body as { decision: Decision; return: VatReturn };
}

const gbp = new Intl.NumberFormat("en-GB", { style: "currency", currency: "GBP", minimumFractionDigits: 2, maximumFractionDigits: 2 });
const gbp0 = new Intl.NumberFormat("en-GB", { style: "currency", currency: "GBP", minimumFractionDigits: 0, maximumFractionDigits: 0 });

export const WHOLE = new Set(["6", "7", "8", "9"]);
export const money = (v: string | number, whole = false) => (whole ? gbp0 : gbp).format(Number(v));
export const boxMoney = (box: string, v: string | number) => money(v, WHOLE.has(box));

export const sourceUrl = (file: string) => `${API}/api/source?file=${encodeURIComponent(file)}`;
const lineSpan = (s: Source) => {
  const l = s.lines?.length ? s.lines : s.line != null ? [s.line] : [];
  if (!l.length) return false;
  if (l.length === 1) return `line ${l[0]}`;
  const run = l.every((n, i) => i === 0 || n === l[i - 1] + 1);
  return run ? `lines ${l[0]} to ${l[l.length - 1]}` : `lines ${l.join(", ")}`;
};
export const where = (s: Source) =>
  [s.page != null && `page ${s.page}`, s.row != null && `row ${s.row}`, lineSpan(s)].filter(Boolean).join(", ");
export const baseName = (file: string) => file.split("/").pop() || file;
