// The basemap's MapLibre style: Protomaps' layers for land, roads and names, with our depth
// bands, isobaths and relief worked in around them, in the light or the dark map's colours
// (palette.ts).
//
// Order, bottom to top: the sea's colour, depth bands, land, inland water, relief,
// isobaths, shipping lanes, ferry routes, roads, boundaries, buoys, labels. Land is drawn over the bands, so the coastline is
// OpenStreetMap's and not the depth grid's zero, whose vertical datum differs between
// sources (decision 073).

import { layers } from '@protomaps/basemaps';
import type { LayerSpecification, StyleSpecification } from 'maplibre-gl';
import { PALETTES, type Palette, type Theme } from './palette.ts';

/** How much of the relief shows by default: enough to give the seafloor shape, not so much that it competes with the depth tints. */
export const DEFAULT_RELIEF_STRENGTH = 0.25;

/**
 * The labels' fonts and the icons: Protomaps' basemaps-assets at one commit, served from
 * tiles.salishsea.io under a path named for it, which never changes (decisions/010). The
 * Makefile reads this to fetch them, and publish.sh to upload them.
 */
export const ASSETS_COMMIT = '028c18f713baecad011301ff7a69acc39bcc2ae7';
export const ASSETS_PATH = `assets/basemaps-assets-${ASSETS_COMMIT.slice(0, 12)}/`;

/** The archives a build is made of, each one PMTiles file. */
export const ARCHIVES = ['protomaps', 'osm', 'marine', 'depth', 'elevation', 'landmarks', 'routes', 'regions', 'habitat', 'overview', 'overview_elevation'] as const;
/** The zoomed-out map's archives, which only the coast has (decisions/012). */
export const OVERVIEW_ARCHIVES: readonly Archive[] = ['overview', 'overview_elevation'];
/** The area the zoomed-out map covers: 180–90°W, 15–70°N. A map that keeps within it never shows anything blank. */
export const OVERVIEW_BOUNDS: [[number, number], [number, number]] = [[-180, 15], [-90, 70]];
/** Below this zoom the map is drawn from the zoomed-out archives alone; from it, from the region's own. */
const OVERVIEW_UNTIL = 5;
export type Archive = (typeof ARCHIVES)[number];

export interface Options {
  /** Where the archives are, ending in a slash, as `<base><archive>.pmtiles`; e.g. `/coast/` while developing. */
  base: string;
  /** Where the fonts and icons are, ending in a slash: by default on tiles.salishsea.io; `/<ASSETS_PATH>` while developing, from build/. */
  assets?: string;
  /** Where the labels' fonts are, ending in a slash, if not in `assets`: Protomaps' fonts, the
   * depth labels' serif (decisions/017) and Work Sans (decisions/029), together. A style that draws the depth labels needs it. */
  glyphs?: string;
  /** Whether to draw the map for day or for evening (decisions/035): by default, `light`. */
  theme?: Theme;
  /** The landmarks' own sprite for the theme (decisions/015), without its extension: by default `/sprites/landmarks` or `/sprites/landmarks-dark`, from build/ while developing; a published version names it on tiles.salishsea.io. */
  landmarkIcons?: string;
  /** The URL of any archive that is somewhere else, as a published version's are: each is stored once under a name made from its contents, and shared by every version that uses it (decisions/007). */
  archives?: Partial<Record<Archive, string>>;
  /** Whether to shade the seafloor and land. MapLibre shades them from elevation tiles. */
  relief?: boolean;
  /** Whether there is a zoomed-out map (decisions/012): the coast has one, the test window doesn't. */
  overview?: boolean;
  /** How much of the relief shows, 0 to 1. */
  reliefStrength?: number;
}

/** Isobaths that are labelled, and the zoom from which each appears. */
const ISOBATH_MINZOOM: [number, number][] = [
  [10, 11], [20, 10], [50, 9], [100, 8], [200, 7], [500, 6], [1000, 5], [2000, 5],
];

// Kinds of Protomaps water polygon that are the sea. They are left out, so the depth
// bands beneath show through; lakes, rivers and docks are still drawn.
const MARINE_KINDS = ['ocean', 'bay', 'strait', 'sound', 'fjord', 'reef'];

// Land is one flat colour, shaped by the relief, as on Esri's ocean basemap: what covers
// it (forest, farmland, hospitals) says nothing about where whales are and competes with
// the sightings. Parks are the exception, faintly, because many are where people watch
// from shore, such as Lime Kiln Point. Parks, national parks and nature reserves named as
// parks, as many state parks are in OpenStreetMap, such as Deception Pass, are drawn from our
// own outlines, trimmed to the land by scripts/parks.py: many of Protomaps' reach out over the
// sea, as Flores Island Provincial Park's does over Cow Bay (decisions/026). Piers are kept,
// as part of the shoreline (decisions/003).

// Of Protomaps' points of interest, only the kinds that help someone place a sighting from
// shore or a boat: where people watch from, what they can see or set out from, and, at the
// closest zooms, a bench, toilets or water for someone watching there. Shops, restaurants,
// schools and the like are left out (decisions/016). Parks, national parks and nature
// reserves are named by a layer of their own, so that a large park's name can go to its
// headquarters rather than where Protomaps puts it (decisions/026).
const POI_KINDS = [
  'beach', 'peak', 'marina', 'ferry_terminal', 'aerodrome', 'museum', 'zoo',
  'bench', 'toilets', 'drinking_water',
];
// OpenStreetMap tags many state parks as nature reserves, such as Deception Pass and Moran,
// and Protomaps' style has no icon or colour for them or for national parks, so they are
// drawn as parks are.
const DRAWN_AS = { nature_reserve: 'park', national_park: 'park' };

/** An expression with every reading of a point's kind replaced by the kind it is drawn as. */
function drawnAs(value: unknown): unknown {
  if (JSON.stringify(value) === '["get","kind"]') {
    return ['match', ['get', 'kind'], ...Object.entries(DRAWN_AS).flat(), ['get', 'kind']];
  }
  if (Array.isArray(value)) return value.map(drawnAs);
  if (value && typeof value === 'object') return Object.fromEntries(Object.entries(value).map(([k, v]) => [k, drawnAs(v)]));
  return value;
}

/** Protomaps' `pois` layer with its list of kinds replaced by POI_KINDS, its other conditions kept. */
function pois(layer: LayerSpecification): LayerSpecification {
  const filter = (layer as { filter?: unknown[] }).filter;
  const kinds = filter?.findIndex((c) => Array.isArray(c) && c[0] === 'in' && JSON.stringify(c[1]) === '["get","kind"]');
  if (!filter || filter[0] !== 'all' || kinds === undefined || kinds < 0) {
    throw new Error(`Protomaps' pois filter has changed shape: ${JSON.stringify(filter)}`);
  }
  const replaced = [...filter];
  replaced[kinds] = ['in', ['get', 'kind'], ['literal', POI_KINDS]];
  const { layout, paint } = layer as { layout?: object; paint?: object };
  return { ...layer, filter: replaced, layout: drawnAs(layout), paint: drawnAs(paint) } as LayerSpecification;
}

/**
 * Parks' names, drawn as Protomaps' `pois` layer draws them, from where scripts/parks.py
 * puts them. A headquarters is often beside a landmark, as Lime Kiln Point State Park's
 * ranger station is beside its lighthouse, so a park's name may also go above or below its
 * icon, not only beside it.
 */
function parkLabels(layer: LayerSpecification): LayerSpecification {
  const { 'text-offset': _offset, ...layout } = (drawnAs((layer as { layout?: object }).layout) ?? {}) as Record<string, unknown>;
  return {
    ...layer, id: 'park_labels', source: 'landmarks', 'source-layer': 'parks',
    filter: ['>=', ['zoom'], ['get', 'min_zoom']],
    layout: { ...layout, 'text-variable-anchor': ['left', 'right', 'top', 'bottom'], 'text-radial-offset': 1.1 },
    paint: drawnAs((layer as { paint?: object }).paint),
  } as LayerSpecification;
}

function isLandCover(id: string): boolean {
  return id === 'landcover' || (id.startsWith('landuse_') && id !== 'landuse_pier' && id !== 'landuse_park');
}

/** A band's tint, from its `depth`: the expression the region's bands and the zoomed-out ones share. */
function bandTint({ depths }: Palette): unknown[] {
  const tint: unknown[] = ['step', ['get', 'depth']];
  depths.forEach(([depth, colour], i) => {
    if (i === 0) tint.push(colour);
    else tint.push(depth, colour);
  });
  return tint;
}

/**
 * The zoomed-out map, cut from GEBCO's grid alone (decisions/012), drawn under
 * everything. Outside the region, its bands and land show at every zoom, MapLibre
 * enlarging its zoom-5 tiles, so that a map panned past the region's edge isn't blank.
 * Inside, its bands show only below zoom 5, where the region's own start. The two never
 * overlap, so nothing is drawn twice.
 */
function overviewLayers(palette: Palette): LayerSpecification[] {
  const tint = bandTint(palette) as never;
  return [
    { id: 'overview_bands', type: 'fill', source: 'overview', 'source-layer': 'bands', paint: { 'fill-color': tint, 'fill-antialias': false } },
    { id: 'overview_bands_zoomed_out', type: 'fill', source: 'overview', 'source-layer': 'bands_zoomed_out', maxzoom: OVERVIEW_UNTIL, paint: { 'fill-color': tint, 'fill-antialias': false } },
    { id: 'overview_land', type: 'fill', source: 'overview', 'source-layer': 'land', paint: { 'fill-color': palette.flavor.earth, 'fill-antialias': false } },
  ];
}

function depthLayers(palette: Palette): { bands: LayerSpecification[]; isobaths: LayerSpecification[]; labels: LayerSpecification[] } {
  const tint = bandTint(palette);

  // One line layer and one label layer per zoom at which isobaths appear. Zoom is set
  // with each layer's `minzoom` rather than inside a filter, which not every renderer
  // (the image tiles are drawn on a server) accepts.
  const byZoom = new Map<number, number[]>();
  for (const [depth, zoom] of ISOBATH_MINZOOM) byZoom.set(zoom, [...(byZoom.get(zoom) ?? []), depth]);
  const labelled = ISOBATH_MINZOOM.map(([depth]) => depth);
  const isobaths: LayerSpecification[] = [];
  const labels: LayerSpecification[] = [];
  const groups: [number, unknown[]][] = [...byZoom].map(([zoom, depths]) => [zoom, ['in', ['get', 'depth'], ['literal', depths]]]);
  // The other isobaths appear unlabelled from z12, and labelled from z13.
  groups.push([12, ['!', ['in', ['get', 'depth'], ['literal', labelled]]]]);
  for (const [zoom, filter] of groups) {
    isobaths.push({
      id: `isobaths_z${zoom}`, type: 'line', source: 'depth', 'source-layer': 'isobaths',
      minzoom: zoom, filter: filter as never,
      paint: {
        'line-color': palette.isobath,
        'line-width': ['interpolate', ['linear'], ['zoom'], 6, 0.4, 12, 0.8, 15, 1.2],
        'line-opacity': 0.7,
      },
    });
    labels.push({
      id: `isobath_labels_z${zoom + 1}`, type: 'symbol', source: 'depth', 'source-layer': 'isobaths',
      minzoom: zoom + 1, filter: filter as never,
      layout: {
        'symbol-placement': 'line',
        'symbol-spacing': 400,
        'text-field': ['concat', ['to-string', ['get', 'depth']], ' m'],
        // A serif face, unlike every other label: Noto Sans's 1, turned along a climbing line,
        // reads as a 7, and a serif 1 stands on its foot (decisions/017). Only the glyphs for
        // the first 256 characters are served, which holds every character a depth needs.
        'text-font': ['Noto Serif Regular'],
        'text-size': 10,
        'text-max-angle': 30,
      },
      paint: { 'text-color': palette.seaLabel, 'text-halo-color': `rgba(${palette.seaHalo},0.8)`, 'text-halo-width': 1.2 },
    });
  }

  return {
    // Drying ground is drawn under the land, so only what OpenStreetMap leaves as water,
    // below its high-water coastline, shows.
    bands: [{
      id: 'depth_bands', type: 'fill', source: 'depth', 'source-layer': 'bands',
      paint: { 'fill-color': tint as never, 'fill-antialias': false },
    }, {
      id: 'drying', type: 'fill', source: 'depth', 'source-layer': 'drying',
      paint: { 'fill-color': palette.drying, 'fill-antialias': false },
    }],
    isobaths,
    labels,
  };
}

// Many casual sightings are made from ferries, and reports place whales by the ferry
// lanes ("south of the Edmonds–Kingston ferry lanes"), so routes show from z9 and are
// named from z11. Up to z12, routes that share a channel are drawn as one line
// (`ferries`); from z13, each route as mapped (`ferry_routes`), which also carries the
// names (decisions/005).
function ferryLayers(palette: Palette): { lines: LayerSpecification[]; labels: LayerSpecification[] } {
  const paint = {
    'line-color': palette.ferry,
    'line-width': ['interpolate', ['linear'], ['zoom'], 9, 0.8, 11, 1.1, 15, 1.6],
    'line-dasharray': [4, 3],
    'line-opacity': 0.85,
  } as const;
  return {
    lines: [
      { id: 'ferries', type: 'line', source: 'osm', 'source-layer': 'ferries', minzoom: 9, maxzoom: 13, paint: paint as never },
      { id: 'ferry_routes', type: 'line', source: 'osm', 'source-layer': 'ferry_routes', minzoom: 13, paint: paint as never },
    ],
    labels: [{
      id: 'ferry_labels', type: 'symbol', source: 'osm', 'source-layer': 'ferry_routes', minzoom: 11,
      filter: ['has', 'name'],
      layout: {
        'symbol-placement': 'line',
        'symbol-spacing': 500,
        'text-field': ['get', 'name'],
        'text-font': ['Noto Sans Regular'],
        'text-size': 10,
        'text-max-angle': 25,
        'text-offset': [0, -0.7],
      },
      paint: { 'text-color': palette.ferry, 'text-halo-color': `rgba(${palette.seaHalo},0.85)`, 'text-halo-width': 1.2 },
    }],
  };
}

/**
 * The anchorages' layers (decisions/032), hidden in the style: a site that offers them
 * as a layer to switch on sets these to visible.
 */
export const ANCHORAGE_LAYERS = ['anchorage_areas', 'anchorage_outlines', 'anchorage_names', 'anchorage_berths'] as const;

// Shipping lanes, from the two countries' charts (decisions/019), from zoom 8, as faint
// outlines, so that they stay in the background: lanes and two-way routes outlined;
// precautionary areas, where lanes meet and ships take care, dashed. The separation zones,
// the bands between opposing lanes, aren't drawn: what reports name is the lanes. From
// zoom 10 an arrow every few kilometres shows each lane's direction, and from 12 each
// lane is named for it, as reports name them: "east of the northbound lane". The arrows
// and names are text, turned to the lane on the map. The anchorages, where ships wait to
// berth, are in the same colour, from zoom 9 and named from 11, hidden until a site shows
// them (decisions/032).
function routeLayers(palette: Palette): { areas: LayerSpecification[]; marks: LayerSpecification[] } {
  const kind = (...kinds: string[]) => ['in', ['get', 'kind'], ['literal', kinds]];
  const width = ['interpolate', ['linear'], ['zoom'], 8, 0.5, 12, 0.9];
  const text = { 'text-font': ['Noto Sans Regular'], 'text-rotate': ['get', 'rotate'], 'text-rotation-alignment': 'map', 'text-pitch-alignment': 'map' };
  return {
    areas: [
      {
        id: 'route_lanes', type: 'line', source: 'routes', 'source-layer': 'areas', minzoom: 8, filter: kind('lane', 'two_way') as never,
        paint: { 'line-color': palette.route, 'line-width': width as never, 'line-opacity': 0.3 },
      },
      {
        id: 'route_precautionary', type: 'line', source: 'routes', 'source-layer': 'areas', minzoom: 8, filter: kind('precautionary') as never,
        paint: { 'line-color': palette.route, 'line-width': width as never, 'line-opacity': 0.3, 'line-dasharray': [4, 3] },
      },
      // Anchorages (decisions/032): hidden until a site shows them, and then plain to see,
      // tinted and outlined more strongly than the lanes.
      {
        id: ANCHORAGE_LAYERS[0], type: 'fill', source: 'routes', 'source-layer': 'anchorages', minzoom: 9, layout: { visibility: 'none' },
        paint: { 'fill-color': palette.route, 'fill-opacity': 0.12 },
      },
      {
        id: ANCHORAGE_LAYERS[1], type: 'line', source: 'routes', 'source-layer': 'anchorages', minzoom: 9, layout: { visibility: 'none' },
        paint: { 'line-color': palette.route, 'line-width': ['interpolate', ['linear'], ['zoom'], 9, 0.8, 12, 1.4] as never, 'line-opacity': 0.6 },
      },
    ],
    marks: [
      {
        id: 'route_arrows', type: 'symbol', source: 'routes', 'source-layer': 'marks', minzoom: 10, filter: kind('arrow') as never,
        layout: { ...text, 'text-field': ['get', 'glyph'], 'text-font': ['Noto Sans Medium'], 'text-size': ['interpolate', ['linear'], ['zoom'], 9, 16, 13, 30], 'text-padding': 0 } as never,
        paint: { 'text-color': palette.route, 'text-opacity': 0.5, 'text-halo-color': `rgba(${palette.seaHalo},0.7)`, 'text-halo-width': 1 },
      },
      {
        id: 'route_names', type: 'symbol', source: 'routes', 'source-layer': 'marks', minzoom: 12, filter: kind('name') as never,
        layout: { ...text, 'text-field': ['get', 'name'], 'text-size': 10, 'text-letter-spacing': 0.04, 'text-optional': true } as never,
        paint: { 'text-color': palette.route, 'text-halo-color': `rgba(${palette.seaHalo},0.85)`, 'text-halo-width': 1.2 },
      },
      // Each anchorage's name, as the chart or Canada's list gives it, and from closer in,
      // each of Canada's berths' letter or number: "anchored at Cowichan Bay C".
      {
        id: ANCHORAGE_LAYERS[2], type: 'symbol', source: 'routes', 'source-layer': 'anchorage_names', minzoom: 11,
        layout: { visibility: 'none', 'text-font': ['Noto Sans Regular'], 'text-field': ['get', 'name'], 'text-size': 10, 'text-letter-spacing': 0.04, 'text-max-width': 8 },
        paint: { 'text-color': palette.route, 'text-halo-color': `rgba(${palette.seaHalo},0.85)`, 'text-halo-width': 1.2 },
      },
      {
        id: ANCHORAGE_LAYERS[3], type: 'symbol', source: 'routes', 'source-layer': 'anchorage_berths', minzoom: 13,
        layout: { visibility: 'none', 'text-font': ['Noto Sans Regular'], 'text-field': ['get', 'name'], 'text-size': 9 },
        paint: { 'text-color': palette.route, 'text-opacity': 0.7, 'text-halo-color': `rgba(${palette.seaHalo},0.85)`, 'text-halo-width': 1.2 },
      },
    ],
  };
}

/** The buoys' layer (decisions/034), drawn unless a site hides it. */
export const BUOY_LAYERS = ['buoys'] as const;

// The buoys that mark the shipping lanes and the channels, from NOAA's charts (decisions/034),
// because reports place whales by them: "by the yellow mid-channel buoy", "west of the green
// buoy off Scatchet Head". Each has the chart's shape as well as its colour, never a disc,
// which is how a site draws a sighting: a lane's is a yellow pillar, a channel's a red cone
// or a green can, banded where two channels meet. Each appears from its own zoom, and is
// always drawn from there; what is painted on it gives way to other names. They sit above
// the depths' and the ferry routes' names, which repeat along their lines, so one that a buoy
// pushes out is nearby again; and under the names of water, which come once and keep their places.
function buoyLayer(palette: Palette): LayerSpecification {
  const harbour = ['>', ['get', 'min_zoom'], 12];
  const painted = (lane: boolean, offshore: boolean, all: boolean) => ['case',
    ['==', ['get', 'kind'], 'lane'], lane ? ['coalesce', ['get', 'label'], ''] : '',
    harbour, all ? ['coalesce', ['get', 'label'], ''] : '',
    offshore ? ['coalesce', ['get', 'label'], ''] : ''];
  return {
    id: BUOY_LAYERS[0], type: 'symbol', source: 'routes', 'source-layer': 'buoys', minzoom: 9,
    filter: ['>=', ['zoom'], ['get', 'min_zoom']] as never,
    layout: {
      'icon-image': ['match', ['get', 'kind'], 'lane', 'landmarks:buoy-lane', 'red', 'landmarks:buoy-red', 'green', 'landmarks:buoy-green',
        'junction_red', 'landmarks:buoy-junction-red', 'landmarks:buoy-junction-green'],
      'icon-size': ['interpolate', ['linear'], ['zoom'], 9, 0.72, 12, ['case', harbour, 0.85, 1]],
      'icon-allow-overlap': true,
      'text-field': ['step', ['zoom'], painted(false, false, false), 11, painted(true, false, false), 12, painted(true, true, false), 14, painted(true, true, true)],
      'text-font': ['Noto Sans Medium'],
      'text-size': ['case', ['==', ['get', 'kind'], 'lane'], 11, 10],
      'text-anchor': 'left',
      'text-offset': [0.8, 0],
      'text-optional': true,
      // The lanes' buoys win a place over the channels'.
      'symbol-sort-key': ['get', 'min_zoom'],
    } as never,
    paint: { 'text-color': palette.landmark, 'text-halo-color': `rgba(${palette.landHalo},0.9)`, 'text-halo-width': 1.2 },
  };
}

// Landmarks a person on the water or the shore steers by, from OpenStreetMap (decisions/015):
// lighthouses, radio and television towers, and whatever else the charts mark as conspicuous.
// Each has its icon from the landmarks' own sprite; named ones are labelled under it from
// zoom 11. They sit just above Protomaps' points of interest, so they win a place first.
function landmarkLayer(palette: Palette): LayerSpecification {
  return {
    id: 'landmarks', type: 'symbol', source: 'landmarks', 'source-layer': 'landmarks',
    layout: {
      'icon-image': ['match', ['get', 'kind'], 'lighthouse', 'landmarks:lighthouse', 'tower', 'landmarks:tower', 'landmarks:landmark'],
      'icon-size': ['interpolate', ['linear'], ['zoom'], 9, 0.8, 12, 1],
      'text-field': ['step', ['zoom'], '', 11, ['coalesce', ['get', 'name'], '']],
      'text-font': ['Noto Sans Regular'],
      'text-size': 11,
      'text-anchor': 'top',
      'text-offset': [0, 0.9],
      'text-max-width': 8,
      'text-optional': true,
      'symbol-sort-key': ['match', ['get', 'kind'], 'lighthouse', 0, 'tower', 1, 2],
    },
    paint: { 'text-color': palette.landmark, 'text-halo-color': `rgba(${palette.landHalo},0.9)`, 'text-halo-width': 1.2 },
  };
}

// The salmon and steelhead runs on each named river that reaches the sea (decisions/020),
// by its mouth: its name, and under it its runs, "Chinook (spring, fall) · coho · chum (fall)",
// from zoom 10 for the longest rivers to 12 for creeks. They suggest why resident killer
// whales might be off a river's mouth in a given season. In the rivers' blue, small, and
// placed before the towns' names.
function salmonLayer(palette: Palette): LayerSpecification {
  return {
    id: 'salmon_runs', type: 'symbol', source: 'landmarks', 'source-layer': 'salmon',
    filter: ['>=', ['zoom'], ['get', 'min_zoom']],
    layout: {
      'text-field': ['format', ['get', 'name'], { 'text-font': ['literal', ['Noto Sans Medium']] }, '\n', {}, ['get', 'runs'], { 'font-scale': 0.9 }],
      'text-font': ['Noto Sans Regular'],
      'text-size': 11,
      'text-max-width': 16,
      'text-line-height': 1.25,
      'text-variable-anchor': ['top', 'bottom', 'left', 'right'],
      'text-radial-offset': 0.6,
      'text-justify': 'auto',
    } as never,
    paint: { 'text-color': palette.salmon, 'text-halo-color': `rgba(${palette.landHalo},0.85)`, 'text-halo-width': 1.2 },
  };
}

// Names of bays, straits, channels and points from the two countries' gazetteers, and
// the boundary between them through the water (decisions/006). The names script
// (scripts/names.py) gives each name the zoom it first appears at, `minzoom`; there
// is one layer per such zoom, as for the isobaths, and the earlier a name appears, the
// higher its layer, so that it wins a place before later ones.
const WATER_NAME_ZOOMS = [6, 7, 8, 9, 10, 11, 12, 13, 14];
const POINT_NAME_ZOOMS = [10, 11, 12, 13];

/** A water body's name size in pixels at the zoom it first appears. The names script assumes 12 when it fits them. */
function waterNameSize(zoom: number): number {
  return zoom <= 8 ? 14 : zoom <= 10 ? 13 : 12;
}

// Names that appear by this zoom, which are straits, sounds, inlets and the biggest
// bays, are placed before the islands' and peninsulas' names, so that an island's name
// gives way to the strait's beside it. Later ones give way to the islands. Both are placed
// before towns, roads and points of interest, and after cities.
const LEADING_WATER_ZOOM = 9;

function marineLayers(palette: Palette): { boundary: LayerSpecification[]; labels: LayerSpecification[]; leading: LayerSpecification[] } {
  const halo = { 'text-color': palette.seaLabel, 'text-halo-color': `rgba(${palette.seaHalo},0.8)`, 'text-halo-width': 1.2 };
  const points: LayerSpecification[] = POINT_NAME_ZOOMS.map((zoom) => ({
    id: `point_names_z${zoom}`, type: 'symbol', source: 'marine', 'source-layer': 'names', minzoom: zoom,
    filter: ['all', ['==', ['get', 'kind'], 'point'], ['==', ['get', 'minzoom'], zoom]],
    layout: {
      'text-field': ['get', 'name'],
      'text-font': ['Noto Sans Italic'],
      'text-size': ['interpolate', ['linear'], ['zoom'], zoom, 10, zoom + 3, 12],
      // Beside the point rather than over it, on whichever side has room.
      'text-variable-anchor': ['left', 'right', 'top', 'bottom'],
      'text-radial-offset': 0.3,
      'text-max-width': 8,
      'symbol-sort-key': ['get', 'rank'],
    },
    paint: { ...halo, 'text-opacity': 0.9 },
  }));
  // A water body's label is turned to run along it, as the names script measured. The
  // earlier a name appears, the bigger it starts, and each grows a little in the three
  // zooms after it appears.
  const water: LayerSpecification[] = WATER_NAME_ZOOMS.map((zoom) => ({
    id: `water_names_z${zoom}`, type: 'symbol', source: 'marine', 'source-layer': 'names', minzoom: zoom,
    filter: ['all', ['==', ['get', 'kind'], 'water'], ['==', ['get', 'minzoom'], zoom]],
    layout: {
      'text-field': ['get', 'name'],
      'text-font': ['Noto Sans Italic'],
      'text-size': ['interpolate', ['linear'], ['zoom'], zoom, waterNameSize(zoom), zoom + 3, waterNameSize(zoom) + 3],
      'text-letter-spacing': 0.08,
      'text-rotate': ['get', 'angle'],
      'text-rotation-alignment': 'map',
      // One line: the script fitted each name as a single line.
      'text-max-width': 40,
      'symbol-sort-key': ['get', 'rank'],
    },
    paint: halo,
  }));
  return {
    boundary: [{
      id: 'boundary_at_sea', type: 'line', source: 'marine', 'source-layer': 'boundary',
      paint: {
        'line-color': palette.boundary,
        'line-width': ['interpolate', ['linear'], ['zoom'], 5, 0.9, 12, 1.5],
        // Dash and dot, the usual mark of an international boundary, and unlike the
        // ferry routes' plain dashes.
        'line-dasharray': [5, 2, 1, 2],
      },
    }],
    labels: [...points, ...water.filter((l) => l.minzoom! > LEADING_WATER_ZOOM).reverse()],
    leading: water.filter((l) => l.minzoom! <= LEADING_WATER_ZOOM).reverse(),
  };
}

// The water regions (decisions/027): every water name's region, drawn only when a page asks,
// as SalishSea.io does to review them, by setting the two layers' visibility to 'visible'.
// Above inland water, so a region's reach onto the shore shows too.
export const WATER_REGION_LAYERS = ['water_regions_fill', 'water_regions_line'] as const;
function waterRegionLayers(palette: Palette): LayerSpecification[] {
  return [
    {
      id: WATER_REGION_LAYERS[0], type: 'fill', source: 'regions', 'source-layer': 'regions', layout: { visibility: 'none' },
      // A data colour: each region's own hue, so neighbours can be told apart.
      paint: { 'fill-color': ['to-color', ['concat', 'hsl(', ['to-string', ['get', 'hue']], ', 65%, 55%)']], 'fill-opacity': 0.3 },
    },
    {
      id: WATER_REGION_LAYERS[1], type: 'line', source: 'regions', 'source-layer': 'regions', layout: { visibility: 'none' },
      paint: { 'line-color': palette.regionLine, 'line-width': 0.7, 'line-opacity': 0.55 },
    },
  ] as LayerSpecification[];
}

/**
 * The kelp and eelgrass beds' layers (decisions/033), hidden in the style: a site that
 * offers them as one layer, "Habitat", sets all of these to visible.
 */
export const HABITAT_LAYERS = ['habitat_kelp', 'habitat_kelp_outline', 'habitat_eelgrass', 'habitat_eelgrass_outline', 'habitat_eelgrass_shore'] as const;

// Kelp in brown and eelgrass in olive green, from zoom 9, under the lanes and anchorages.
// A bed is tinted and outlined. Washington's eelgrass areas are only where eelgrass was
// recorded at a monitoring site, not a bed's outline, so they are tinted more faintly and
// not outlined: a hedge looks quieter than a plain mark. Eelgrass seen along the shore
// from the air is a line.
function habitatLayers({ kelp, eelgrass }: Palette): LayerSpecification[] {
  const hidden = { visibility: 'none' } as const;
  const polygons = ['in', ['geometry-type'], ['literal', ['Polygon', 'MultiPolygon']]];
  const bed = ['all', polygons, ['get', 'bed']];
  const outline = ['interpolate', ['linear'], ['zoom'], 9, 0.5, 13, 1.2];
  return [
    {
      id: HABITAT_LAYERS[0], type: 'fill', source: 'habitat', 'source-layer': 'kelp', minzoom: 9, layout: hidden,
      paint: { 'fill-color': kelp, 'fill-opacity': 0.45 },
    },
    {
      id: HABITAT_LAYERS[1], type: 'line', source: 'habitat', 'source-layer': 'kelp', minzoom: 9, layout: hidden,
      paint: { 'line-color': kelp, 'line-width': outline, 'line-opacity': 0.8 },
    },
    {
      id: HABITAT_LAYERS[2], type: 'fill', source: 'habitat', 'source-layer': 'eelgrass', minzoom: 9, layout: hidden, filter: polygons,
      paint: { 'fill-color': eelgrass, 'fill-opacity': ['case', ['get', 'bed'], 0.45, 0.3] },
    },
    {
      id: HABITAT_LAYERS[3], type: 'line', source: 'habitat', 'source-layer': 'eelgrass', minzoom: 9, layout: hidden, filter: bed,
      paint: { 'line-color': eelgrass, 'line-width': outline, 'line-opacity': 0.8 },
    },
    {
      id: HABITAT_LAYERS[4], type: 'line', source: 'habitat', 'source-layer': 'eelgrass', minzoom: 9, filter: ['in', ['geometry-type'], ['literal', ['LineString', 'MultiLineString']]],
      layout: { ...hidden, 'line-cap': 'round' },
      paint: { 'line-color': eelgrass, 'line-width': ['interpolate', ['linear'], ['zoom'], 9, 2, 13, 4], 'line-opacity': 0.75 },
    },
  ] as LayerSpecification[];
}

// Rivers are in the tiles from z9 and streams from z13, where Protomaps would wait
// until z14 to draw them. They are drawn under lakes and the rivers OpenStreetMap maps
// as areas, so they show on land and not as a line down the middle of the Fraser.
function riverLayers(protomaps: LayerSpecification[], palette: Palette): LayerSpecification[] {
  const like = (id: string) => protomaps.find((l) => l.id === id)!;
  return [
    {
      ...like('water_stream'), minzoom: 13,
      paint: { 'line-color': palette.river, 'line-width': ['interpolate', ['linear'], ['zoom'], 13, 0.6, 16, 1.2] },
    } as LayerSpecification,
    {
      ...like('water_river'),
      paint: { 'line-color': palette.river, 'line-width': ['interpolate', ['exponential', 1.6], ['zoom'], 9, 0.7, 12, 1.4, 15, 3, 18, 10] },
    } as LayerSpecification,
  ];
}

function reliefLayers(strength: number, overview: boolean, palette: Palette): LayerSpecification[] {
  const paint = {
    'hillshade-method': 'standard',
    // Fades out from z11.5 to z13: past z12 the 30 m grid is only being interpolated.
    'hillshade-exaggeration': ['interpolate', ['linear'], ['zoom'], 11.5, strength, 13, 0] as never,
    'hillshade-shadow-color': palette.reliefShadow,
    'hillshade-highlight-color': palette.reliefHighlight,
    'hillshade-accent-color': palette.reliefShadow,
  } as const;
  if (!overview) return [{ id: 'relief', type: 'hillshade', source: 'elevation', paint }];
  // Zoomed out, the whole Northeast Pacific is shaded from GEBCO; from zoom 5, the region
  // from its own grid. Past the region's edges from zoom 5 the land and seafloor are flat.
  return [
    { id: 'relief_zoomed_out', type: 'hillshade', source: 'overview_elevation', maxzoom: OVERVIEW_UNTIL, paint },
    { id: 'relief', type: 'hillshade', source: 'elevation', minzoom: OVERVIEW_UNTIL, paint },
  ];
}

/**
 * Rivers in OpenStreetMap that the dark map dims as it does lakes, by the ids of their ways.
 * Salmon Bay and the Fremont Cut in Seattle are one way, but they are the ship canal, fresh
 * water held up by the Ballard Locks, so the bright water should stop at the locks. Below
 * zoom 11 the tiles join that way to other rivers under one id, so a sliver of it stays bright.
 */
const DIMMED_RIVERS = [45470156];
/**
 * Whether a feature of Protomaps' `water` layer is lit like the sea in the dark map: rivers,
 * docks and basins are; lakes, ponds and canals are not. The tiles' ids are OpenStreetMap's
 * with a digit after them.
 */
const LIT_WATER = ['all',
  ['any', ['==', ['get', 'kind'], 'dock'], ['in', ['coalesce', ['get', 'kind_detail'], ''], ['literal', ['river', 'riverbank', 'stream', 'basin', 'dock']]]],
  ['!', ['in', ['floor', ['/', ['coalesce', ['id'], 0], 10]], ['literal', DIMMED_RIVERS]]],
];

/** Lakes and the rivers OpenStreetMap maps as areas. In a palette that sets lakes apart, they are drawn over the rivers: where OpenStreetMap has both, as in Salmon Bay, the lake shows. */
function inlandWaterLayer(layer: LayerSpecification, { inlandWater, depths, lake }: Palette): LayerSpecification {
  const colour = (lit: string) => (lake ? ['case', LIT_WATER, lit, lake.fill] : lit);
  return {
    ...layer,
    filter: ['all', ['==', ['geometry-type'], 'Polygon'], ['!', ['in', ['get', 'kind'], ['literal', MARINE_KINDS]]]],
    ...(lake && { layout: { 'fill-sort-key': ['case', LIT_WATER, 0, 1] } }),
    paint: { 'fill-color': ['interpolate', ['linear'], ['zoom'], 10, colour(inlandWater), 12, colour(depths[0]![1])] },
  } as LayerSpecification;
}

export function basemapStyle({ base, archives = {}, assets = `https://tiles.salishsea.io/${ASSETS_PATH}`, glyphs, theme = 'light', landmarkIcons = theme === 'dark' ? '/sprites/landmarks-dark' : '/sprites/landmarks', relief = true, overview = true, reliefStrength = DEFAULT_RELIEF_STRENGTH }: Options): StyleSpecification {
  const palette = PALETTES[theme];
  const url = (archive: Archive) => `pmtiles://${archives[archive] ?? `${base}${archive}.pmtiles`}`;
  // `lang` adds the label layers; Protomaps' type definitions leave it out.
  const protomaps = layers('protomaps', palette.flavor, { lang: 'en' } as { labelsOnly?: boolean }) as LayerSpecification[];
  const depth = depthLayers(palette);
  const ferries = ferryLayers(palette);
  const marine = marineLayers(palette);
  const routes = routeLayers(palette);
  const out: LayerSpecification[] = [];
  // The names of islands and peninsulas, kept back from where Protomaps draws its islands'
  // names to be drawn between the towns' and the cities' (decisions/023).
  const natural: LayerSpecification[] = [];
  for (const layer of protomaps) {
    if (isLandCover(layer.id)) continue;
    if (layer.id === 'landuse_park') {
      const paint = { 'fill-color': palette.park, 'fill-opacity': ['interpolate', ['linear'], ['zoom'], 8, 0, 10, 1] };
      out.push({ id: 'park_land', type: 'fill', source: 'osm', 'source-layer': 'park_land', paint } as LayerSpecification);
      continue;
    }
    if (layer.id === 'earth') out.push(...(overview ? overviewLayers(palette) : []), ...depth.bands);
    if (layer.id === 'water') {
      out.push(...riverLayers(protomaps, palette), inlandWaterLayer(layer, palette), ...waterRegionLayers(palette));
      continue;
    }
    if (layer.id === 'water_river' || layer.id === 'water_stream') continue;
    if (layer.id === 'roads_tunnels_other_casing') out.push(...(relief ? reliefLayers(reliefStrength, overview, palette) : []), ...depth.isobaths, ...habitatLayers(palette), ...routes.areas, ...ferries.lines);
    if (layer.id === 'boundaries_country') out.push(...marine.boundary);
    if (layer.id === 'pois') {
      out.push(pois(layer), parkLabels(layer), landmarkLayer(palette));
      continue;
    }
    if (layer.id === 'places_locality') {
      // Natural features before towns, roads and points of interest: an island's or a
      // strait's name wins its place over a town's or a park's, as Hope Island's over Hope
      // Island Marine State Park's. Cities come before them, so that Vancouver isn't lost to
      // Burrard Peninsula, nor Victoria to Esquimalt Peninsula (decisions/023).
      const filter = JSON.stringify((layer as { filter?: unknown }).filter);
      if (filter !== '["==","kind","locality"]') throw new Error(`Protomaps' places_locality filter has changed: ${filter}`);
      out.push(
        { ...layer, filter: ['all', ['==', ['get', 'kind'], 'locality'], ['!=', ['get', 'kind_detail'], 'city']] } as LayerSpecification,
        ...natural, ...marine.leading,
        { ...layer, id: 'places_city', filter: ['all', ['==', ['get', 'kind'], 'locality'], ['==', ['get', 'kind_detail'], 'city']] } as LayerSpecification,
      );
      continue;
    }
    if (layer.id === 'places_country') {
      // Above the towns' names: a town often stands at a river's mouth, as Cowichan Bay
      // does, and the runs are the point of the label there; the town's name gives way.
      out.push(salmonLayer(palette));
    }
    if (layer.id === 'earth_label_islands') {
      // Protomaps files islets and small islands under its points of interest, as the kind
      // `coastline`, and its style never draws them. They are drawn here as islands are,
      // from the zoom it gives each, because rocks and islets are how people say where
      // whales were, and the place search lists them (decisions/018).
      natural.push(layer, {
        ...layer,
        id: 'small_island_labels',
        'source-layer': 'pois',
        filter: ['all', ['==', ['get', 'kind'], 'coastline'], ['>=', ['zoom'], ['get', 'min_zoom']]],
      } as LayerSpecification, {
        // Protomaps keeps an islet only when it is also tagged as coastline, so Ben Ure and
        // Deception Islands, tagged only as islets, are named from OpenStreetMap by
        // scripts/islets.py. Drawn as the islands are, and above Protomaps' points, so that
        // where both name one islet, this one wins its place and the other gives way.
        ...layer,
        id: 'islet_labels',
        source: 'landmarks',
        'source-layer': 'islets',
        filter: ['>=', ['zoom'], ['get', 'min_zoom']],
      } as LayerSpecification, {
        // Protomaps keeps peninsulas only as points of interest, all from zoom 12, and never
        // draws them. They are named here from OpenStreetMap's outlines, as the islands are,
        // the biggest from zoom 6, by scripts/peninsulas.py (decisions/023).
        ...layer,
        id: 'peninsula_labels',
        source: 'landmarks',
        'source-layer': 'peninsulas',
        filter: ['>=', ['zoom'], ['get', 'min_zoom']],
      } as LayerSpecification);
      continue;
    }
    if (layer.id === 'water_label_ocean') {
      // The lanes' marks first, so that a depth's label or a water's name wins a place over them.
      out.push(...routes.marks, ...depth.labels, ...ferries.labels, buoyLayer(palette), ...marine.labels);
      // Our names replace Protomaps' for bays, straits and fjords; its names for the
      // ocean and seas stay, placed from OpenStreetMap's outlines (decisions/006).
      out.push({ ...layer, filter: ['in', 'kind', 'sea', 'ocean'] } as LayerSpecification);
      continue;
    }
    if (layer.id === 'water_label_lakes' && palette.lake) {
      out.push({ ...layer, paint: { ...(layer as { paint?: object }).paint, 'text-color': palette.lake.label, 'text-halo-color': palette.lake.fill } } as LayerSpecification);
      continue;
    }
    out.push(layer);
  }
  // The landmarks are placed beside Protomaps' points of interest; without them they'd be lost.
  if (!out.some((layer) => layer.id === 'landmarks')) throw new Error("Protomaps' style has no pois layer to place the landmarks beside");
  if (!out.some((layer) => layer.id === 'small_island_labels')) throw new Error("Protomaps' style has no island labels to draw the small islands' names beside");
  if (!out.some((layer) => layer.id === 'salmon_runs')) throw new Error("Protomaps' style has no country labels to place the rivers' runs before");

  const sources: StyleSpecification['sources'] = {
    protomaps: {
      type: 'vector', url: url('protomaps'),
      attribution: '<a href="https://protomaps.com">Protomaps</a> © <a href="https://openstreetmap.org/copyright">OpenStreetMap</a>',
    },
    osm: {
      type: 'vector', url: url('osm'),
      attribution: '© <a href="https://openstreetmap.org/copyright">OpenStreetMap</a>',
    },
    marine: {
      type: 'vector', url: url('marine'),
      attribution: 'Names: USGS GNIS, Natural Resources Canada. Boundary: NOAA',
    },
    depth: {
      type: 'vector', url: url('depth'),
      attribution: 'Depths: NOAA NCEI, Natural Resources Canada, GEBCO. Not for navigation',
    },
    landmarks: { type: 'vector', url: url('landmarks'), attribution: 'Salmon runs: WDFW and NWIFC, Fisheries and Oceans Canada' },
    routes: {
      type: 'vector', url: url('routes'),
      attribution: 'Shipping lanes and buoys: NOAA, Fisheries and Oceans Canada',
    },
    // From the governments' data alone (decisions/027).
    regions: {
      type: 'vector', url: url('regions'),
      attribution: 'Water regions: USGS GNIS, Natural Resources Canada, NOAA, Province of British Columbia',
    },
    // Shown in the map's credits only while its layers are (decisions/033).
    habitat: {
      type: 'vector', url: url('habitat'),
      attribution: 'Kelp and eelgrass: Kelp Forest Monitoring Alliance (Samish Indian Nation, Northwest Straits Commission, Washington DNR), Washington DNR, Province of British Columbia, Fisheries and Oceans Canada',
    },
  };
  if (relief) sources.elevation = { type: 'raster-dem', url: url('elevation'), tileSize: 512, encoding: 'terrarium' };
  if (overview) {
    sources.overview = { type: 'vector', url: url('overview') };
    if (relief) sources.overview_elevation = { type: 'raster-dem', url: url('overview_elevation'), tileSize: 512, encoding: 'terrarium' };
  }

  return {
    version: 8,
    glyphs: `${glyphs ?? `${assets}fonts/`}{fontstack}/{range}.pbf`,
    sprite: [{ id: 'default', url: `${assets}sprites/v4/${theme}` }, { id: 'landmarks', url: landmarkIcons }],
    sources,
    layers: out,
  };
}

/**
 * The style the image tiles are drawn from (decisions/014): the map's without its symbol
 * layers, the labels, icons and road shields, which a tile's edge would cut in half; and
 * without the landmarks' source and sprite, which only those layers use, so that a change
 * to the landmarks doesn't draw the tiles again. The shipping lanes and buoys are left out too, so
 * that preview cards and small maps stay about the sightings (decisions/019), and so are the
 * water regions and the kelp and eelgrass beds, which only a page that asks for them draws
 * (decisions/027, 033).
 */
export function imageStyle(options: Options): StyleSpecification {
  const style = basemapStyle(options);
  const { landmarks: _, routes: __, regions: ___, habitat: ____, ...sources } = style.sources;
  const sprite = Array.isArray(style.sprite) ? style.sprite.find((s) => s.id === 'default')!.url : style.sprite;
  const drawn = (layer: LayerSpecification) => layer.type !== 'symbol' && !('source' in layer && ['routes', 'regions', 'habitat'].includes(layer.source));
  return { ...style, sprite, sources, layers: style.layers.filter(drawn) };
}
