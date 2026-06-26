const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1';

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });
  if (!res.ok) {
    throw new Error(`Request failed: ${res.status} ${res.statusText}`);
  }
  return res.json();
}

export const api = {
  health: () => request('/health'),
  listSatellites: () => request('/satellites'),
  listAircraft: () => request('/aircraft'),
  listWeatherStations: () => request('/weather/stations'),
  listStreams: () => request('/streams'),
  latestSatellites: (limit = 200) => request(`/satellites/latest?limit=${limit}`),
  latestAircraft: (limit = 500) => request(`/aircraft/latest?limit=${limit}`),
  latestWeather: (limit = 200) => request(`/weather/latest?limit=${limit}`),
  satellitePrediction: () => request('/predictions/satellite'),
  aircraftPrediction: () => request('/predictions/aircraft'),
  predictionSummary: () => request('/predictions'),
  predictionHistory: (domain, minutes = 30, limit = 120) =>
    request(`/predictions/history?domain=${domain}&minutes=${minutes}&limit=${limit}`),
  mlStatus: () => request('/ml/status'),

  // Phase 5 — Spark analytics (read-only views over analytics.* PostGIS tables)
  analyticsSummary:   ()              => request('/analytics/summary'),
  analyticsAggregates:(domain, mins=30,limit=120) =>
    request(`/analytics/aggregates?domain=${domain}&minutes=${mins}&limit=${limit}`),
  analyticsHotspots:  (domain, limit=12) =>
    request(`/analytics/hotspots?domain=${domain}&limit=${limit}`),
  analyticsAnomalies: (domain, mins=30,limit=40) =>
    request(`/analytics/anomalies?domain=${domain}&minutes=${mins}&limit=${limit}`),
  analyticsRisk:      (domain, limit=24) =>
    request(`/analytics/risk?domain=${domain}&limit=${limit}`),
  analyticsJobs:      (limit=20)      => request(`/analytics/jobs?limit=${limit}`),
  analyticsRiskModel: ()              => request('/analytics/risk-model'),
};
