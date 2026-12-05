export const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8787";
export const AGENT_ID = process.env.NEXT_PUBLIC_ELEVENLABS_AGENT_ID || "";
export const N8N_URL = process.env.NEXT_PUBLIC_N8N_WEBHOOK_URL || "";

export type Source = { id?: string; amount?: string; file: string; page?: number; row?: number; line?: number; doc_ref?: string; vat?: string; quote?: string };
export type Option = { id: string; label: string; effect: string };
export type Decision = { flag_id: string; choice: string; by: string; at: string; note?: string };
export type Flag = {
  id: string;
  title_plain: string;
  amount: string;
  rule: string;
  rule_ref: string;
  evidence: Source[];
  invoices?: string[];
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
};
export type FileRow = { file: string; folder: "quarter" | "this-week"; kind: string; rows_read: number; bytes: number };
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
export const where = (s: Source) =>
  [s.page != null && `page ${s.page}`, s.row != null && `row ${s.row}`, s.line != null && `line ${s.line}`].filter(Boolean).join(", ");
export const baseName = (file: string) => file.split("/").pop() || file;
