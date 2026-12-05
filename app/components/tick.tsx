export function Tick({ className = "", label = "Checked against source and decided by a person" }: { className?: string; label?: string }) {
  return (
    <svg viewBox="0 0 20 16" width={18} height={14} className={className} role="img" aria-label={label}>
      <title>{label}</title>
      <path
        d="M2.2 8.6c1.1.7 2.3 2 3.3 3.9.2.4.6.4.8 0C8.6 7.5 12.4 3.6 17.6 1.6"
        fill="none"
        stroke="#16803C"
        strokeWidth={1.9}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}
