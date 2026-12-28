# 035 — A dark map is published beside the light one

**Status:** accepted · **Decided:** 2026-12-27, by Peter, after trying a prototype on a phone · **Follows:** SalishSea.io's `salish-3zok.39`

![The San Juan Islands and Haro Strait on the dark map: near-black islands, the water lit in blues that darken with depth, pale names, and white lighthouses.](../docs/images/dark.webp)

## Context

People look at SalishSea.io and Orcasound in the evening, often on a phone in a dim room, where a mostly white and pale blue map is a lamp in the face. In a phone-sized view of Haro Strait, the light map gives off about 66% of the light of a white screen, and the dark one about 4%.

It is for that, and not for keeping night vision on a boat, which wants red light and far less of it.

## Decision

**Each version after 2026.12.4 has a second style, `style-dark.json`,** beside `style.json`. It draws the same archives, so it adds only the style itself and two small sets of icons, and nothing in the archives is built twice.

**Both styles come from the same code and have the same layers,** under the same names and in the same order, drawn from two palettes ([style/palette.ts](../style/palette.ts)). A site can change from one to the other and still find the layers it switches on, such as the anchorages and the kelp beds. What it does to the light style's layers it must do again after changing, since MapLibre starts afresh with each style.

**The land is nearly black and the water is lit,** the shallows most, so that deeper is darker, as it is by day, and the shore is the strongest line on the map. The sightings are on the water, and so is the light.

**Lakes, ponds and canals are dimmed** to a little above the land. At the sea's brightness they were what the eye went to first, and no sighting is on one. Rivers stay lit, because salmon runs are why they are on the map. OpenStreetMap maps Seattle's ship canal, from Salmon Bay to the Fremont Cut, as a river, but it is fresh water held up by the Ballard Locks, so the style dims it by its id and the lit water stops at the locks. Below zoom 11 the tiles join it to other rivers, and a sliver of it stays lit.

**The icons are Protomaps' dark ones,** and the landmarks' own drawn pale with a dark edge. The buoys keep the charts' colours, which are what reports name them by, with a pale outline in place of the dark one, without which a green can all but vanished on dark water ([010](010-fonts-and-icons-are-served-with-the-tiles.md), [015](015-landmarks-are-what-the-charts-mark-and-tall-towers.md), [034](034-the-charts-buoys-are-drawn-because-reports-name-them.md)).

**The image tiles stay light.** The dark style names the same ones in its metadata. They are for preview cards, which are seen on other people's pages, and a dark set would mean drawing and storing all of them a second time.

A site has its own part to do: its marks on the map need colours for a dark ground, as a black mark for a killer whale would vanish on this one, and so do MapLibre's own controls and credits, which are white.

## Rejected

- **Land lighter than the water,** in slate, the way round it is by day. It was the other prototype. It is the brighter of the two, and it lights the part of the map with nothing on it.
- **Darkening the light map in the browser,** with a CSS filter. It needs nothing published, but inverting the colours makes deep water bright and shallow water dark, and any filter on the map changes the sightings' colours too, which carry their meaning.
- **One style that changes with the device's setting.** A MapLibre style can't read it, and a site may want to let people choose. Which to load is the site's to decide.
- **A site recolouring the light style's layers itself.** Every site would have to follow each new layer, and would have to tell lakes from rivers, which are in one layer, by what each feature is.
