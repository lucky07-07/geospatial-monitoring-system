import React, { useEffect, useState } from 'react';

function fmtUTC(d) {
  const pad = (n) => String(n).padStart(2, '0');
  return `${d.getUTCFullYear()}-${pad(d.getUTCMonth() + 1)}-${pad(d.getUTCDate())} ${pad(d.getUTCHours())}:${pad(d.getUTCMinutes())}:${pad(d.getUTCSeconds())}Z`;
}

export default function StatusBar({ counts, rates, health }) {
  const [now, setNow] = useState(() => new Date());
  useEffect(() => {
    const id = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(id);
  }, []);

  const total = (counts?.satellite ?? 0) + (counts?.aircraft ?? 0) + (counts?.weather ?? 0);
  return (
    <footer className="statusbar">
      <span className="metric">
        <span className="dim">UTC</span> <b className="mono">{fmtUTC(now)}</b>
      </span>
      <span className="sep" />
      <span className="metric"><span className="dim">SAT</span> <b>{counts?.satellite ?? 0}</b></span>
      <span className="metric"><span className="dim">AIR</span> <b>{counts?.aircraft ?? 0}</b></span>
      <span className="metric"><span className="dim">WX</span> <b>{counts?.weather ?? 0}</b></span>
      <span className="sep" />
      <span className="metric"><span className="dim">TOTAL TRACKS</span> <b>{total}</b></span>
      <span className="sep" />
      <span className="metric">
        <span className="dim">STREAM</span>
        <b>{(rates?.total ?? 0).toFixed(1)} ev/s</b>
      </span>
      <span className="right">
        <span className="metric"><span className="dim">DB</span> <b>{health?.components?.find?.((c) => c.name === 'database')?.status || '—'}</b></span>
        <span className="metric"><span className="dim">KAFKA</span> <b>{health?.components?.find?.((c) => c.name === 'kafka')?.status || '—'}</b></span>
        <span className="metric"><span className="dim">WS</span> <b>{health?.components?.find?.((c) => c.name === 'websocket')?.status || '—'}</b></span>
      </span>
    </footer>
  );
}
