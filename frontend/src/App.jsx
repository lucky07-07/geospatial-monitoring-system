import React, { useEffect, useMemo, useState } from 'react';

import TopNav from './components/TopNav.jsx';
import StatusBar from './components/StatusBar.jsx';
import SpaceMode from './modes/SpaceMode.jsx';
import AirMode from './modes/AirMode.jsx';
import WeatherMode from './modes/WeatherMode.jsx';
import AnalyticsMode from './modes/AnalyticsMode.jsx';

import { useHealth } from './hooks/useHealth.js';
import { useLiveTelemetry } from './hooks/useLiveTelemetry.js';
import { useInitialSnapshot } from './hooks/useInitialSnapshot.js';
import { useStreamRates } from './hooks/useStreamRates.js';

export default function App() {
  const { health } = useHealth(8000);
  const [mode, setMode] = useState('space');
  const [search, setSearch] = useState('');

  // Prime from /latest then keep current via WebSocket
  const satInitial = useInitialSnapshot('satellite', 200);
  const acInitial = useInitialSnapshot('aircraft', 1500);
  const wxInitial = useInitialSnapshot('weather', 200);

  const sat = useLiveTelemetry('satellite', { initial: satInitial, cap: 4000 });
  const ac = useLiveTelemetry('aircraft', { initial: acInitial, cap: 8000 });
  const wx = useLiveTelemetry('weather', { initial: wxInitial, cap: 1000 });

  const { rates, history } = useStreamRates({ windowSec: 60 });

  // Per-mode layer state — preserved across mode switches
  const [layers, setLayers] = useState({
    space:   { conjunctions: true, labels: true },
    air:     { clustering: true, trails: true, labels: true },
    weather: {
      radar: true,
      clouds: false,
      heatmap: true,
      windField: true,
      windArrows: true,
      labels: true,
      opacity: 0.75,
    },
  });
  const onLayerChange = (modeKey, key, value) =>
    setLayers((prev) => ({ ...prev, [modeKey]: { ...prev[modeKey], [key]: value } }));

  // Keyboard shortcuts
  useEffect(() => {
    const onKey = (ev) => {
      if (ev.target instanceof HTMLInputElement) {
        if (ev.key === 'Escape') ev.target.blur();
        return;
      }
      const map = { 1: 'space', 2: 'air', 3: 'weather', 4: 'analytics' };
      if (map[ev.key]) setMode(map[ev.key]);
      if (ev.key === '/') {
        ev.preventDefault();
        document.querySelector('.global-search input')?.focus();
      }
      if (ev.key === 'Escape') setSearch('');
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  const counts = useMemo(
    () => ({ satellite: sat.entities.length, aircraft: ac.entities.length, weather: wx.entities.length }),
    [sat.entities, ac.entities, wx.entities],
  );

  return (
    <div className="app-shell">
      <TopNav
        mode={mode}
        onModeChange={setMode}
        health={health}
        search={search}
        onSearch={setSearch}
      />

      <main className="viewport">
        <div className="viewport-inner">
          {mode === 'space' && (
            <SpaceMode
              key="space"
              entities={sat.entities}
              search={search}
              layers={layers.space}
              onLayerChange={(k, v) => onLayerChange('space', k, v)}
            />
          )}
          {mode === 'air' && (
            <AirMode
              key="air"
              entities={ac.entities}
              search={search}
              layers={layers.air}
              onLayerChange={(k, v) => onLayerChange('air', k, v)}
            />
          )}
          {mode === 'weather' && (
            <WeatherMode
              key="weather"
              entities={wx.entities}
              layers={layers.weather}
              onLayerChange={(k, v) => onLayerChange('weather', k, v)}
            />
          )}
          {mode === 'analytics' && (
            <AnalyticsMode
              key="analytics"
              satellite={sat.entities}
              aircraft={ac.entities}
              weather={wx.entities}
              rates={rates}
              history={history}
            />
          )}
        </div>
      </main>

      <StatusBar counts={counts} rates={rates} health={health} />
    </div>
  );
}
