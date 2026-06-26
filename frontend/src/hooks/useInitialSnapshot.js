import { useEffect, useState } from 'react';
import { api } from '../services/api';

const FETCHERS = {
  satellite: (limit) => api.latestSatellites(limit),
  aircraft: (limit) => api.latestAircraft(limit),
  weather: (limit) => api.latestWeather(limit),
};

export function useInitialSnapshot(domain, limit = 500) {
  const [initial, setInitial] = useState([]);

  useEffect(() => {
    let cancelled = false;
    const fetcher = FETCHERS[domain];
    if (!fetcher) return;
    fetcher(limit)
      .then((data) => {
        if (cancelled) return;
        setInitial((data.items || []).filter((e) => e?.position));
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [domain, limit]);

  return initial;
}
