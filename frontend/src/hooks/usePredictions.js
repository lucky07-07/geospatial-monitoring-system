import { useEffect, useState } from 'react';
import { api } from '../services/api';

/**
 * Polls /api/v1/predictions/{domain} on a slow cadence — predictions are
 * published every ~20s by the ML service, so 15s polling stays fresh
 * without hammering the backend.
 */
export function usePredictions(domain = 'satellite', { intervalMs = 15000 } = {}) {
  const [prediction, setPrediction] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;

    const fetcher =
      domain === 'satellite' ? api.satellitePrediction :
      domain === 'aircraft' ? api.aircraftPrediction :
      null;
    if (!fetcher) return undefined;

    const tick = async () => {
      try {
        const doc = await fetcher();
        if (!cancelled) {
          setPrediction(doc);
          setError(null);
          setLoading(false);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err.message || String(err));
          setLoading(false);
        }
      }
    };

    tick();
    const id = setInterval(tick, intervalMs);
    return () => {
      cancelled = true;
      clearInterval(id);
    };
  }, [domain, intervalMs]);

  return { prediction, error, loading };
}
