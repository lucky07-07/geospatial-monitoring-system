import { useEffect, useRef, useState } from 'react';
import { connectChannel } from '../services/websocket';

const CHANNELS = ['satellite', 'aircraft', 'weather'];

/**
 * Subscribes to all three WebSocket channels and computes a rolling
 * events/sec rate plus per-second history for charts.
 */
export function useStreamRates({ windowSec = 60 } = {}) {
  const [history, setHistory] = useState(() =>
    Array.from({ length: windowSec }, (_, i) => ({
      t: -windowSec + i + 1,
      satellite: 0,
      aircraft: 0,
      weather: 0,
    })),
  );
  const [rates, setRates] = useState({ satellite: 0, aircraft: 0, weather: 0, total: 0 });
  const bufRef = useRef({ satellite: 0, aircraft: 0, weather: 0 });

  useEffect(() => {
    const conns = CHANNELS.map((channel) =>
      connectChannel(channel, {
        onMessage: (m) => {
          if (m?.type === 'telemetry') bufRef.current[channel] += 1;
        },
      }),
    );
    return () => conns.forEach((c) => c.close());
  }, []);

  useEffect(() => {
    const id = setInterval(() => {
      const sample = { ...bufRef.current };
      bufRef.current = { satellite: 0, aircraft: 0, weather: 0 };

      setHistory((prev) => {
        const next = prev.slice(1).concat([
          { t: prev[prev.length - 1].t + 1, ...sample },
        ]);
        return next;
      });

      const win = windowSec;
      setRates((prev) => {
        // smoothed instantaneous rate
        const smooth = (k) => prev[k] * 0.6 + sample[k] * 0.4;
        const next = {
          satellite: smooth('satellite'),
          aircraft: smooth('aircraft'),
          weather: smooth('weather'),
        };
        next.total = next.satellite + next.aircraft + next.weather;
        return next;
      });
    }, 1000);
    return () => clearInterval(id);
  }, [windowSec]);

  return { rates, history };
}
