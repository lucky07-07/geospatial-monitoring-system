// Classify a satellite by name heuristics. CelesTrak's default 'stations' group
// already filters to crewed/cargo, but the platform will eventually pull from
// other groups (active, starlink, gps, etc.) — keep this future-proof.

const RULES = [
  { id: 'starlink', label: 'Starlink',  match: /STARLINK/i,  color: '#a78bfa' },
  { id: 'oneweb',   label: 'OneWeb',    match: /ONEWEB/i,    color: '#f472b6' },
  { id: 'gps',      label: 'GPS / GNSS', match: /GPS|GLONASS|GALILEO|BEIDOU|NAVSTAR/i, color: '#fbbf24' },
  { id: 'weather',  label: 'Weather',   match: /NOAA|GOES|METEOSAT|HIMAWARI|AQUA|TERRA/i, color: '#34d399' },
  { id: 'iss',      label: 'ISS / Crewed', match: /ISS|ZARYA|SHENZHOU|TIANZHOU|PROGRESS|DRAGON|SOYUZ|TIANGONG/i, color: '#22d3ee' },
  { id: 'science',  label: 'Science',   match: /HUBBLE|JWST|CHANDRA|TESS|SWIFT/i, color: '#5eead4' },
  { id: 'rocket',   label: 'Rocket body', match: /R\/B|ROCKET/i, color: '#94a3b8' },
];

export function classifySatellite(name = '') {
  for (const rule of RULES) if (rule.match.test(name)) return rule;
  return { id: 'active', label: 'Active', color: '#60a5fa' };
}

export const SATELLITE_CATEGORIES = [
  { id: 'all',      label: 'All',       color: '#cbd5f5' },
  { id: 'active',   label: 'Active',    color: '#60a5fa' },
  { id: 'iss',      label: 'ISS/Crewed', color: '#22d3ee' },
  { id: 'starlink', label: 'Starlink',  color: '#a78bfa' },
  { id: 'gps',      label: 'GPS/GNSS',  color: '#fbbf24' },
  { id: 'weather',  label: 'Weather',   color: '#34d399' },
  { id: 'science',  label: 'Science',   color: '#5eead4' },
  { id: 'rocket',   label: 'Rocket',    color: '#94a3b8' },
];
