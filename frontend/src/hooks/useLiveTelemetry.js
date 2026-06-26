import { useEffect, useRef, useState } from 'react';
import { connectChannel } from '../services/websocket';

function entityKey(domain, env) {
  const p = env?.payload || {};
  if (domain === 'satellite') return String(p.norad_id ?? env?.event_id);
  if (domain === 'aircraft') return String(p.icao24 ?? env?.event_id);
  if (domain === 'weather') return String(p.station_code ?? env?.event_id);
  return String(env?.event_id ?? Math.random());
}

/**
 * Subscribes to a WS channel and maintains a Map<entityKey, envelope> of
 * the latest payload per entity. Updates are coalesced (default 100 ms)
 * so bursts of WS frames don't trigger one React re-render per frame.
 */
export function useLiveTelemetry(channel, { initial = [], cap = 5000, throttleMs = 100 } = {}) {
  const mapRef = useRef(new Map());
  const dirtyRef = useRef(false);
  const lastFlushRef = useRef(0);
  const timerRef = useRef(null);
  const [entities, setEntities] = useState(() => {
    const m = new Map();
    initial.forEach((e) => m.set(entityKey(channel, e), e));
    return Array.from(m.values());
  });

  // Apply async initial snapshot when it lands
  useEffect(() => {
    if (!initial || initial.length === 0) return;
    const m = mapRef.current;
    initial.forEach((e) => m.set(entityKey(channel, e), e));
    setEntities(Array.from(m.values()));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initial, channel]);

  useEffect(() => {
    const flush = () => {
      if (!dirtyRef.current) return;
      setEntities(Array.from(mapRef.current.values()));
      dirtyRef.current = false;
      lastFlushRef.current = Date.now();
    };

    const scheduleFlush = () => {
      if (timerRef.current) return;
      const since = Date.now() - lastFlushRef.current;
      const wait = Math.max(throttleMs - since, 16);
      timerRef.current = setTimeout(() => {
        timerRef.current = null;
        flush();
      }, wait);
    };

    const conn = connectChannel(channel, {
      onMessage: (msg) => {
        if (msg?.type !== 'telemetry') return;
        const env = msg.value;
        if (!env?.position) return;
        const key = entityKey(channel, env);
        const m = mapRef.current;
        m.set(key, env);
        if (m.size > cap) {
          const firstKey = m.keys().next().value;
          m.delete(firstKey);
        }
        dirtyRef.current = true;
        scheduleFlush();
      },
    });

    return () => {
      conn.close();
      if (timerRef.current) {
        clearTimeout(timerRef.current);
        timerRef.current = null;
      }
    };
  }, [channel, cap, throttleMs]);

  return { entities };
}
