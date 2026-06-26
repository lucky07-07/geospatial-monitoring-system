import React from 'react';

export default function MetricCard({ label, value, sub, accent }) {
  return (
    <div className="metric-card" style={accent ? { boxShadow: `inset 3px 0 0 ${accent}` } : undefined}>
      <div className="label">{label}</div>
      <div className="value">{value}</div>
      {sub && <div className="sub">{sub}</div>}
    </div>
  );
}
