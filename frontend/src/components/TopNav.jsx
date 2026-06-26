import React from 'react';

const MODES = [
  { id: 'space', label: 'Space' },
  { id: 'air', label: 'Air' },
  { id: 'weather', label: 'Weather' },
  { id: 'analytics', label: 'Analytics' },
];

export default function TopNav({ mode, onModeChange, health, search, onSearch }) {
  const status = health?.status;
  const cls = status === 'healthy' ? 'healthy' : status === 'degraded' ? 'degraded' : '';
  return (
    <header className="topnav">
      <div className="brand">
        <span className="brand-mark" />
        <div className="brand-text">
          GEO·INTEL
          <small>MULTI-DOMAIN SITUATIONAL AWARENESS</small>
        </div>
      </div>

      <nav className="mode-switcher" role="tablist">
        {MODES.map((m) => (
          <button
            key={m.id}
            role="tab"
            aria-selected={mode === m.id}
            className={`mode-btn ${mode === m.id ? 'active' : ''}`}
            onClick={() => onModeChange(m.id)}
          >
            {mode === m.id && <span className="pulse" />}
            {m.label}
          </button>
        ))}
      </nav>

      <div className="topnav-right">
        <div className="global-search">
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="11" cy="11" r="7" />
            <path d="m21 21-4.3-4.3" />
          </svg>
          <input
            placeholder="search callsign / NORAD / station…"
            value={search || ''}
            onChange={(e) => onSearch(e.target.value)}
          />
          {search && <span className="kbd" onClick={() => onSearch('')} style={{ cursor: 'pointer' }}>esc</span>}
        </div>
        <span className={`health-chip ${cls}`}>
          <span className="dot" />
          {status ? status.toUpperCase() : 'PROBING…'}
        </span>
      </div>
    </header>
  );
}
