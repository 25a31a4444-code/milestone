export function GlobeFallback() {
  return (
    <div className="relative flex h-full w-full items-center justify-center">
      <div className="absolute h-64 w-64 rounded-full bg-[#55D9ED]/10 blur-3xl" />
      <svg viewBox="0 0 360 360" className="h-[290px] w-[290px] md:h-[340px] md:w-[340px]">
        <defs>
          <radialGradient id="globeGrad" cx="35%" cy="30%" r="70%">
            <stop offset="0%" stopColor="#1D3E6E" />
            <stop offset="65%" stopColor="#0E2040" />
            <stop offset="100%" stopColor="#070E1E" />
          </radialGradient>
          <linearGradient id="ringGrad" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#55D9ED" stopOpacity="0.85" />
            <stop offset="50%" stopColor="#956BFF" stopOpacity="0.65" />
            <stop offset="100%" stopColor="#B9A0FF" stopOpacity="0.15" />
          </linearGradient>
        </defs>
        <g className="animate-orbit-slow">
          <ellipse
            cx="180"
            cy="180"
            rx="155"
            ry="54"
            fill="none"
            stroke="url(#ringGrad)"
            strokeWidth="1.5"
            transform="rotate(-18 180 180)"
          />
          <circle cx="325" cy="140" r="4.5" fill="#55D9ED" />
        </g>
        <ellipse
          cx="180"
          cy="180"
          rx="145"
          ry="44"
          fill="none"
          stroke="#956BFF"
          strokeOpacity="0.45"
          strokeWidth="1.2"
          transform="rotate(24 180 180)"
        />
        <circle cx="180" cy="180" r="106" fill="url(#globeGrad)" stroke="#55D9ED" strokeOpacity="0.4" strokeWidth="1.5" />
        <ellipse cx="180" cy="180" rx="52" ry="106" fill="none" stroke="#55D9ED" strokeOpacity="0.18" />
        <ellipse cx="180" cy="180" rx="92" ry="106" fill="none" stroke="#B9A0FF" strokeOpacity="0.14" />
        <line x1="74" y1="180" x2="286" y2="180" stroke="#55D9ED" strokeOpacity="0.2" />
        <ellipse cx="180" cy="142" rx="99" ry="22" fill="none" stroke="#55D9ED" strokeOpacity="0.16" />
        <ellipse cx="180" cy="218" rx="99" ry="22" fill="none" stroke="#55D9ED" strokeOpacity="0.16" />
        {/* Hub nodes */}
        <circle cx="145" cy="150" r="4" fill="#55D9ED" />
        <circle cx="212" cy="138" r="4.5" fill="#B9A0FF" />
        <circle cx="235" cy="192" r="4" fill="#55D9ED" />
        <circle cx="165" cy="212" r="3.5" fill="#956BFF" />
        <path d="M145,150 Q180,108 212,138" fill="none" stroke="#55D9ED" strokeOpacity="0.6" strokeWidth="1.5" />
        <path d="M212,138 Q242,155 235,192" fill="none" stroke="#B9A0FF" strokeOpacity="0.6" strokeWidth="1.5" />
      </svg>
      <span className="absolute bottom-2 rounded-full border border-[#55D9ED]/25 bg-[#0B1222]/80 px-3 py-1 text-[11px] text-[#A7B0C5]">
        2D fallback active (WebGL unavailable or reduced motion)
      </span>
    </div>
  );
}
