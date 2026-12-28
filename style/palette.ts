// The map's colours, in two palettes: `light`, for day, and `dark`, for looking at a screen
// in the evening (decisions/035). style.ts draws both maps from the same layers, so a site
// can change from one to the other and find every layer under the same name.

import { namedFlavor, type Flavor } from '@protomaps/basemaps';

export type Theme = 'light' | 'dark';

export interface Palette {
  /** Protomaps' colours for the land, roads and names, with ours over them. */
  flavor: Flavor;
  /** Depth in metres (positive down) where each band starts, and its tint: darker is deeper. The last band runs to the seafloor's lowest point. */
  depths: [number, string][];
  isobath: string;
  /** Names on the sea, and the depth labels. */
  seaLabel: string;
  /** The edge drawn around text on the sea, and on land, as `red,green,blue`: each label sets its own opacity. */
  seaHalo: string;
  landHalo: string;
  /** Ferry routes: slate rather than blue, so they don't read as isobaths (decisions/005). */
  ferry: string;
  /** Ground that dries at low tide: mud, sand and rock between the tides (decisions/004). */
  drying: string;
  /**
   * Rivers and streams: a clear blue, so a salmon river reads at least as plainly as the
   * highway beside it. Protomaps draws them in its water colour, which here is the
   * shallowest depth tint and, by day, vanishes against the land.
   */
  river: string;
  /**
   * Lakes and the rivers OpenStreetMap maps as areas, zoomed out: a step apart from the
   * shallowest sea, so the Fraser reads as plainly as its narrower tributaries. By z12 it
   * fades to the sea's tint, because there a river is wide enough to read anyway, and the
   * straight line where OpenStreetMap's area for it stops, across its mouth, and marina
   * basins on the sea would otherwise show as edges.
   */
  inlandWater: string;
  /** Lakes, ponds and canals, if they are drawn apart from the rivers, and their names. */
  lake?: { fill: string; label: string };
  /**
   * Shipping lanes and the other routes ships keep to (decisions/019): a raspberry, near
   * the charts' magenta, but far enough from SalishSea.io's sightings' colours, which include
   * a pink and a violet, that a lane doesn't read as a kind of whale.
   */
  route: string;
  /** The international boundary at sea: grey, like Protomaps' boundary on land (decisions/006). */
  boundary: string;
  /** The outlines of the water regions, hidden unless a page shows them (decisions/027). */
  regionLine: string;
  park: string;
  /** The landmarks' names and icons (decisions/015), and the icons' edge. */
  landmark: string;
  landmarkEdge: string;
  /** The buoys' outlines (decisions/034); their own colours are the charts', the same on both maps. */
  buoyEdge: string;
  /** The rivers' salmon runs (decisions/020). */
  salmon: string;
  kelp: string;
  eelgrass: string;
  reliefShadow: string;
  reliefHighlight: string;
}

function light(): Palette {
  const depths: Palette['depths'] = [
    [0, '#dcedf7'], [5, '#d8ebf6'], [10, '#d3e8f5'], [20, '#cde5f3'], [30, '#c8e2f1'],
    [50, '#c3deeb'], [75, '#bcd9e8'], [100, '#b5d4e5'], [150, '#aecfe2'], [200, '#a6c9de'],
    [300, '#9fc3da'], [500, '#97bcd6'], [1000, '#8fb4d1'], [2000, '#86abcb'],
  ];
  const seaLabel = '#3d6d8f';
  return {
    flavor: { ...namedFlavor('light'), background: depths[5]![1], water: depths[0]![1], earth: '#f4f2ec', ocean_label: seaLabel },
    depths, seaLabel,
    isobath: '#7aa3c2', seaHalo: '220,237,247', landHalo: '255,255,255',
    ferry: '#5d7282', drying: '#e3e1cf', river: '#86b4d8', inlandWater: '#c9e1f1',
    route: '#c2185b', boundary: '#8f959b', regionLine: '#1f3a5f', park: '#e4eadb',
    landmark: '#3f4f63', landmarkEdge: '#fff', buoyEdge: '#33414f', salmon: '#3f6f8c', kelp: '#8c5a14', eelgrass: '#6f8a1a',
    reliefShadow: '#000000', reliefHighlight: '#ffffff',
  };
}

// The land is nearly black and the sea is lit, the shallows most and the deep least, so that
// deeper is darker, as by day, and the shore is the strongest line on the map. A lake is only
// a little lighter than the land: nothing a site shows is in one, and at the sea's brightness
// lakes were what the eye went to first.
function dark(): Palette {
  const depths: Palette['depths'] = [
    [0, '#34586f'], [5, '#31546a'], [10, '#2e4f66'], [20, '#2b4a61'], [30, '#29465d'],
    [50, '#264158'], [75, '#233d53'], [100, '#21384f'], [150, '#1e344a'], [200, '#1b3045'],
    [300, '#192b40'], [500, '#17273b'], [1000, '#142336'], [2000, '#121f30'],
  ];
  const seaLabel = '#b5d4e8';
  const halo = '#131415';
  const casing = '#121314';
  const minor = '#26282a';
  const roads: Record<string, string> = {};
  for (const on of ['', 'bridges_', 'tunnel_']) {
    for (const road of ['other', 'minor', 'minor_a', 'minor_b', 'minor_service', 'link']) roads[on + road] = minor;
    roads[`${on}major`] = '#303336';
    roads[`${on}highway`] = '#3e4246';
    for (const road of ['other', 'minor', 'minor_service', 'link', 'major', 'highway']) roads[`${on}${road}_casing`] = casing;
    for (const road of ['major', 'highway']) for (const when of ['early', 'late']) roads[`${on}${road}_casing_${when}`] = casing;
  }
  const flavor = namedFlavor('dark');
  return {
    flavor: {
      ...flavor, ...roads,
      background: depths[5]![1], water: depths[0]![1], earth: '#151617', ocean_label: seaLabel,
      buildings: '#1f2123', pier: '#303336', railway: '#0c0d0e', runway: minor, boundaries: '#8a9097',
      city_label: '#d3d3d0', city_label_halo: halo, subplace_label: '#9a9a98', subplace_label_halo: halo,
      state_label: '#7d7d7d', state_label_halo: halo, country_label: '#8f8f8f',
      roads_label_minor: '#8a8a8a', roads_label_minor_halo: halo, roads_label_major: '#9b9b9b', roads_label_major_halo: halo,
      address_label: '#7d7d7d', address_label_halo: halo,
      pois: { ...flavor.pois!, green: '#7fae8b', blue: '#7fb2c9', lapis: '#8fa6dc', slategray: '#a5a5b0' },
    },
    depths, seaLabel,
    isobath: '#6a93b0', seaHalo: '19,38,54', landHalo: '16,17,18',
    ferry: '#8b9dab', drying: '#3b3a2f', river: '#3f7095', inlandWater: '#335a75',
    lake: { fill: '#1e303d', label: '#7f9aab' },
    route: '#f0709f', boundary: '#6f757c', regionLine: '#a9c4e0', park: '#18221b',
    landmark: '#c3ccd6', landmarkEdge: '#16191c', buoyEdge: '#d5dde5', salmon: '#86bcd9', kelp: '#c98f3c', eelgrass: '#a5bf4a',
    reliefShadow: '#000000', reliefHighlight: 'rgba(160,190,215,0.6)',
  };
}

export const PALETTES: Record<Theme, Palette> = { light: light(), dark: dark() };
