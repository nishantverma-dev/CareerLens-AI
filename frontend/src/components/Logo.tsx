export function Logo({ size = 34 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden="true">
      <defs>
        <linearGradient id="cl-grad" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#7C5CFF" />
          <stop offset="1" stopColor="#3B82F6" />
        </linearGradient>
      </defs>
      <rect width="64" height="64" rx="16" fill="#111833" stroke="#26325F" />
      <circle cx="29" cy="29" r="13" fill="none" stroke="url(#cl-grad)" strokeWidth="6" />
      <path d="M39.5 39.5L51 51" stroke="url(#cl-grad)" strokeWidth="6" strokeLinecap="round" />
    </svg>
  );
}
