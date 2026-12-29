# 036 — The Salish Sea's basin is published as one outline

**Status:** accepted · **Decided:** 2026-12-28, by Peter, after an independent review of the plan · **Context:** SalishSea.io's `salish-7kxr`; bd `salish-3zok.40`

## Context

SalishSea.io shades its map outside the area it calls the Salish Sea, and shows only the sightings inside it. That area is a rectangle, 126–122°W and 47–50.5°N, whose edges mean nothing to a reader: it takes in Barkley Sound and the open Pacific, and its east side cuts through the foothills of the Cascades. Peter asked for the outline of the sea's watershed, as [Western Washington University's map](https://salishsea.wwu.edu/salish-sea-surrounding-basin) by Stefan Freelan draws it.

## Decision

**Each version publishes `places-basin.json`,** beside the place lists and stored by its contents' hash as they are ([018](018-the-names-the-map-labels-are-published-as-lists.md)), and named in the style's metadata under `salishsea:places` as `basin`. It is GeoJSON with one feature, a polygon without holes: the sea and the land that drains to it, 112,000 km², about 14 KB compressed. The map itself doesn't draw it.

**It joins two governments' watersheds** ([scripts/basin.py](../scripts/basin.py)): the USGS's Watershed Boundary Dataset, the 21 units whose codes start 1711, and British Columbia's Freshwater Atlas, 15 of its watershed groups whole and part of two more. Nothing is traced from Freelan's map, whose terms allow only non-commercial use.

**The Fraser is followed only to the top of its canyon,** near Lytton, which is about where Freelan's map stops. Its whole watershed is 231,500 km², twice the area of this whole outline, and reaches the Rockies.

**Three lines close it across open water:**

- **The mouth of the Strait of Juan de Fuca** (Peter): from Cape Flattery round the outside of Tatoosh Island, then across to just west of Carmanah Point's light. The island, the sea lion rocks beside it, the cape's viewpoint and the haul-out "Rock W of Carmanah Point" are inside. A line from the tip of the cape, tried first, put reports of the same sea lions on both sides of it.
- **The north end:** Chatham Point to Sonora Island, and Sonora Island to the mainland west of Phillips Arm. Johnstone Strait and the Thurlow Islands are outside.

**The two groups that lie across the edge are cut at a headland,** Carmanah Point and Chatham Point. The atlas's code for a stream says how far along its coast it meets the sea, so a river is in or out by its code, and the strip of shore at the headland is cut by the atlas's smallest watersheds.

**It is simplified to about 200 m, and to about 20 m near the shores where those lines end,** because people watch from those headlands, and at 200 m the simplifying would decide which side they are on.

**The build refuses a wrong outline.** It checks a list of known places, some far from the edge, which catch a missing watershed, and some beside it, which catch a line that has moved. The atlas has no sea in it, so a polygon laid over the water joins the shores, and the build fails if that polygon's own edge becomes part of the outline. In the prototype it did, over 35 km² of land behind Cape Flattery.

**The watersheds are fetched once,** into a folder named for the date (`BASIN_DATE` in the [Makefile](../Makefile)). Both sources are live services, and the USGS no longer updates its own.

## What it changes for SalishSea.io

Of the 27,371 reports the site showed inside its rectangle for 2025 and 2026, 1,236 (4.5%) are outside the basin: 713 on outer Vancouver Island, 267 around the mouth of the Strait of Juan de Fuca, 241 in outer Washington and 15 at the north end. One is inside the basin and outside the rectangle.

## Rejected

- **Tracing Freelan's map,** or asking to use his outline. The sources are open, and joining them gives an outline that anyone may use.
- **The whole Fraser watershed.** True to the word, but it would make the shaded map say that Prince George is in the Salish Sea.
- **HydroBASINS,** which crosses the border without a seam. Its first version's licence doesn't allow open redistribution, and its basins are coarser.
- **Drawing the outline in the map,** as a hidden layer in the tiles. A site needs the shape itself, to shade around it and to test points against it.

## Known problems

- North of 50.5°N the basin takes in the upper part of Bute Inlet, which SalishSea.io's rectangle doesn't reach.
- The outline is of watersheds, so a sighting on the sea side of a headland near one of the closing lines can be outside it while one a few hundred metres away is inside.
