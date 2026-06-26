import { useEffect, useState } from 'react';
import { api } from '../services/api';

/**
 * Polls the Phase 5 Spark analytics endpoints. Returns null while the geo-spark
 * service is warming up or absent — every consumer must handle the "no data
 * yet" state so the dashboard degrades gracefully.
 *
 * Intentionally low-frequency: the Spark service writes every 30 s.
 */
export function useAnalyticsSummary({ intervalMs = 30000 } = {}) {
  const [summary, setSummary] = useState(null);
  const [error, setError] = useState(null);
  useEffect(() => {
    let cancelled = false;
    const tick = async () => {
      try {
        const doc = await api.analyticsSummary();
        if (!cancelled) { setSummary(doc); setError(null); }
      } catch (err) {
        if (!cancelled) setError(err.message || String(err));
      }
    };
    tick();
    const id = setInterval(tick, intervalMs);
    return () => { cancelled = true; clearInterval(id); };
  }, [intervalMs]);
  return { summary, error };
}

export function useAnalyticsHotspots(domain = 'aircraft', { intervalMs = 30000, limit = 8 } = {}) {
  const [items, setItems] = useState([]);
  useEffect(() => {
    let cancelled = false;
    const tick = async () => {
      try {
        const doc = await api.analyticsHotspots(domain, limit);
        if (!cancelled) setItems(doc.items || []);
      } catch {
        if (!cancelled) setItems([]);
      }
    };
    tick();
    const id = setInterval(tick, intervalMs);
    return () => { cancelled = true; clearInterval(id); };
  }, [domain, intervalMs, limit]);
  return items;
}

/**
 * Polls the Spark MLlib + XGBoost-Spark risk model summary endpoint.
 * Returns { status: "untrained"|"trained", metrics, top_features, ... }.
 * Slow polling — model state changes on the order of minutes.
 */
export function useRiskModel({ intervalMs = 60000 } = {}) {
  const [model, setModel] = useState(null);
  useEffect(() => {
    let cancelled = false;
    const tick = async () => {
      try {
        const doc = await api.analyticsRiskModel();
        if (!cancelled) setModel(doc);
      } catch {
        if (!cancelled) setModel(null);
      }
    };
    tick();
    const id = setInterval(tick, intervalMs);
    return () => { cancelled = true; clearInterval(id); };
  }, [intervalMs]);
  return model;
}

export function useAnalyticsRisk(domain = 'aircraft', { intervalMs = 30000, limit = 12 } = {}) {
  const [items, setItems] = useState([]);
  useEffect(() => {
    let cancelled = false;
    const tick = async () => {
      try {
        const doc = await api.analyticsRisk(domain, limit);
        if (!cancelled) setItems(doc.items || []);
      } catch {
        if (!cancelled) setItems([]);
      }
    };
    tick();
    const id = setInterval(tick, intervalMs);
    return () => { cancelled = true; clearInterval(id); };
  }, [domain, intervalMs, limit]);
  return items;
}
