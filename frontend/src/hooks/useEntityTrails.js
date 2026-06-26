import { useEffect, useRef, useState } from 'react';

/**
 * Builds an entity trail map (last N positions per entity) by observing the
 * `entities` array each render. Returns Map<key, Array<[lon, lat, alt]>>.
 */
export function useEntityTrails(entities, getKey, { maxPoints = 30, minDeltaDeg = 0.05 } = {}) {
  const trailsRef = useRef(new Map());
  const [version, setVersion] = useState(0);

  useEffect(() => {
    let changed = false;
    const trails = trailsRef.current;
    for (const env of entities) {
      const pos = env?.position;
      if (!pos) continue;
      const key = getKey(env);
      if (!key) continue;
      const trail = trails.get(key) || [];
      const last = trail[trail.length - 1];
      const lon = pos.longitude;
      const lat = pos.latitude;
      const alt = pos.altitude_m || 0;
      if (!last || Math.abs(last[0] - lon) > minDeltaDeg || Math.abs(last[1] - lat) > minDeltaDeg) {
        const next = trail.concat([[lon, lat, alt]]);
        if (next.length > maxPoints) next.shift();
        trails.set(key, next);
        changed = true;
      }
    }
    if (changed) setVersion((v) => v + 1);
  }, [entities, getKey, maxPoints, minDeltaDeg]);

  return { trails: trailsRef.current, version };
}
