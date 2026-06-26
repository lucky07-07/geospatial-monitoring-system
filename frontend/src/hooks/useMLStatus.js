import { useEffect, useState } from 'react';
import { api } from '../services/api';

/**
 * Polls /api/v1/ml/status — per-task model state (trained vs baseline) plus
 * the latest live prediction-store summary. Cadence is slow (30 s default)
 * because models change rarely.
 */
export function useMLStatus({ intervalMs = 30000 } = {}) {
  const [status, setStatus] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false;
    const tick = async () => {
      try {
        const d = await api.mlStatus();
        if (!cancelled) {
          setStatus(d);
          setError(null);
        }
      } catch (err) {
        if (!cancelled) setError(err.message || String(err));
      }
    };
    tick();
    const id = setInterval(tick, intervalMs);
    return () => { cancelled = true; clearInterval(id); };
  }, [intervalMs]);

  return { status, error };
}

/**
 * Polls /api/v1/predictions/history for the requested domain. Powers the
 * timeline / replay UI in the Analytics dashboard.
 */
export function usePredictionHistory(domain, { minutes = 30, intervalMs = 30000 } = {}) {
  const [history, setHistory] = useState([]);
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false;
    const tick = async () => {
      try {
        const d = await api.predictionHistory(domain, minutes);
        if (!cancelled) {
          setHistory(d.items || []);
          setError(null);
        }
      } catch (err) {
        if (!cancelled) setError(err.message || String(err));
      }
    };
    tick();
    const id = setInterval(tick, intervalMs);
    return () => { cancelled = true; clearInterval(id); };
  }, [domain, minutes, intervalMs]);

  return { history, error };
}
