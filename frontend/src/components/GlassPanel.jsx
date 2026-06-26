import React from 'react';

export default function GlassPanel({ title, right, children, className = '', style }) {
  return (
    <div className={`glass ${className}`} style={style}>
      {(title || right) && (
        <div className="glass-header">
          {title && <h3>{title}</h3>}
          {right && <div style={{ marginLeft: 'auto' }}>{right}</div>}
        </div>
      )}
      <div className="glass-body">{children}</div>
    </div>
  );
}
