# 034 — The buoys that mark the shipping lanes and the channels are drawn, because reports place whales by them

**Status:** accepted · **Decided:** 2026-12-27, by Peter · **Follows:** SalishSea.io's `salish-3zok.27`

## Context

Watchers place whales by buoys, and the map showed none: "west of green buoy off Scatchet Head", "approaching yellow mid channel buoy". Scott, of Orca Network, asked for them: the yellow buoys along the shipping lanes first, and all the red and green ones from some zoom.

How often reports do so, from SalishSea.io's collection of 3,265 reports placed by Orca Network's staff: 28 say "buoy", and 23 of those mean a charted buoy. They name about 15 different ones, all in US waters: lane buoys (SC, SE, SF, T, TA) and large channel buoys (Scatchet Head, Possession Point, Meadow Point, Double Bluff, Partridge Bank, Ediz Hook). That is under 1% of reports. Seals and sea lions also haul out on buoys: of the 24 haul-outs that SalishSea.io lists by a buoy's name, 19 are within 330 m of a buoy on today's charts.

Eight more reports say "marker". Three of those are beside a beacon, a light or a sign on a pile rather than a buoy: Point White Light 10, Camano Head Light 1 and Gibson Point Light 6.

NOAA's electronic charts, through [ENC Direct](https://encdirect.noaa.gov/), hold every buoy the US charts draw, in the public domain, once at each chart scale. They are already the source of the lanes ([019](019-shipping-lanes-are-drawn-from-the-charts.md)). For Canada no current open list was found on 2026-12-27: the Coast Guard publishes its [List of Lights, Buoys and Fog Signals](https://www.notmar.gc.ca/publications/list-lights/pac/pacfront-en) as PDFs, the province's [Coastal BC Marine Navigation Aids](https://open.canada.ca/data/dataset/a0e533a3-583e-466a-9ce4-31a41f4dab48) dates from about 2004, and most of the 183 buoys that OpenStreetMap has in British Columbia's part of the Salish Sea have no source or cite a US list of 2010.

## Decision

**The map draws the buoys that mark the shipping lanes and the channels, always on, from NOAA's charts** ([scripts/buoys.py](../scripts/buoys.py), [style/style.ts](../style/style.ts), `buoyLayer`). In the Salish Sea:

| Buoys | Count | Drawn as | From zoom | What is painted on it, from |
|---|---|---|---|---|
| Shipping lane | 20 | yellow pillar | 9 | 11 ("SE") |
| Channel, on a coastal chart | 91 | red cone, green can | 10 | 13 ("1") |
| Channel, on a harbour's chart alone | 65 | the same, smaller | 13 | 14 |

- **Shapes, never discs.** SalishSea.io draws a sighting as a coloured disc with a white edge, and its colours for porpoises, sea lions and seals are close to a buoy's green, red and yellow. So each buoy has a chart's shape and a dark edge, and is about the size of a sighting or smaller. The shape also tells red from green for someone who can't see the difference. A buoy where two channels meet is banded in both colours. Peter chose the middle of three sizes, tried on the map beside made-up sightings.
- **The zoom comes from the charts.** A channel buoy that a coastal chart draws marks open water, and every channel buoy found in a report is one of these. The rest mark the way into a harbour, such as Shilshole's.
- **Always on,** unlike the anchorages ([032](032-anchorages-are-drawn-from-the-charts-and-canadas-list.md)): someone reading "by the green buoy" doesn't know there is a layer to switch on. A site can hide them, by the layer in `BUOY_LAYERS`.
- **A buoy is always drawn; its letters give way.** Buoys win a place over depth labels and ferry routes' names, which repeat along their lines, and not over the names of water, points and towns. In 138 views over the buoys at zooms 9 to 14, they pushed out two depth labels and no name.
- **Copies are joined across scales, never within one chart.** Copies of one name within 600 m, or within 60 m if a name is missing or differs, are one buoy, placed where the largest scale puts it. Joining everything within 60 m would lose one side of a harbour's gate, as at Kingston.
- **Not in fresh water behind Seattle's locks,** in Lake Union and Lake Washington.

**They share the lanes' archive, `routes`,** as the layer `buoys`, with `kind`, `name` (the chart's), `label` (what is painted on it) and `min_zoom`, so they are left out of the image tiles with the lanes, and no tile is drawn again.

**They are fetched again before each version,** because buoys are moved and taken away: the Makefile's `BUOYS_DATE` is moved forward, and `buoys.py compare` lists what changed.

## Rejected

- **Research and weather buoys.** One report names one.
- **Beacons.** Eight reports say "marker", three of them beside one, but the charts have 236 in the Salish Sea beside the channels, more than all the buoys. A later change could add the few that stand in open water.
- **Mooring, security and no-wake buoys, and those marking danger or safe water.** No report names one.
- **Lighted buoys first.** It would hold back Snatelum Point's, which reports name, and show marinas' entrances early; and the charts say a buoy is lighted only in its name.
- **OpenStreetMap's buoys in Canadian waters.** Old positions drawn as if they were current are worse than a gap.

## Known problems

- **Canadian waters are nearly empty.** NOAA's charts take in only a few buoys on the Canadian side of the Salish Sea and two between 49°N and 54°N, where they begin again at the Alaskan border, and nothing on the map says that the rest are missing. A current open list from the Canadian Coast Guard would fill the gap.
- A buoy can lie under the name of a water or a town, about one in ten at any one zoom, and is clear at the next.
- ENC Direct doesn't say which buoys are seasonal, so all are drawn all year.
- As with the lanes, a build without the fetched folder fetches the buoys as they are that day, under the old date's name.
