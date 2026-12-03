# 031 — Towns' waterfronts are traced between ends kept by hand

**Status:** accepted · **Decided:** 2026-12-02, by Peter · **Context:** [#58](https://github.com/salish-sea/basemap/issues/58), SalishSea.io's [decision 131](https://github.com/salish-sea/salishsea-io/blob/main/docs/decisions/131-a-towns-area-is-its-waterfront-drawn-by-hand.md) and bd `salish-i1a.3.18.2` · **Extends:** [030](030-islands-are-published-as-outlines-from-government-data.md)

## Context

SalishSea.io turns the place a sighting report names into an area of water the animals were in: the place's shape, widened by a margin, kept to water. An island has its outline ([030](030-islands-are-published-as-outlines-from-government-data.md)); a town had only its point, which is often inland. A circle round that point missed where reports put the animals (Tacoma's misses Point Defiance and the Narrows) or took the next town's water (Mukilteo's takes Clinton's). A town's legal boundary was tried and rejected in SalishSea.io's decision 131: Edmonds's and Mukilteo's limits run far along the shore, Everett's reach the shore south of Mukilteo, and Kingston's reach Port Madison at Indianola. What a reporter means by a town is its waterfront, and that is a judgement, so a person makes it.

## Decision

**The waterfronts are a hand-kept list,** [waterfronts.json](../waterfronts.json), as the regions' corrections are ([027](027-every-water-name-has-a-region-and-the-regions-cover-the-water.md)). Each entry gives the town's or neighbourhood's name as the place lists spell it (Magnolia, which GNIS calls Magnolia Bluff), its point and id in GNIS, two ends on the charts' shore, the ends in words, the length of shore between them, and who asked and why. Peter reviews each on a map, over the published basemap with the points Orca Network's staff placed for reports that name it, before a version publishes it. The first nine are Kingston, Edmonds, Mukilteo, Clinton, Langley, Tacoma, Everett, Seattle and the Seattle neighbourhood of Magnolia.

**The build traces the shore between the ends** ([scripts/outlines.py](../scripts/outlines.py)), on the land the island outlines use: NOAA's chart land and British Columbia's terrestrial boundary. Both ends move to the nearest shore of the one piece of land they are both nearest, and the shore is followed the shorter way round between them. The build stops, rather than publish a shape no one reviewed, if the two ends are nearest different pieces of land, if an end is more than 50 m from the shore, if the shore reaches the edge of the land it read, if the entry's point is not its GNIS id's, or if the shore traced is more than a tenth longer or shorter than the length kept with the entry. That last check catches a change in the charts' land near an end, such as a new breakwater, and a trace that goes the wrong way round, which the shorter way would on a small island whose waterfront wraps most of it; the entry's ends or length are then corrected by hand after a look at a map.

**Each is published in `places-outlines.json`** beside the islands, with the town's `name`, a `kind` of `waterfront`, the town's GNIS point as `lon` and `lat`, and its GNIS `id`. Its geometry is a polygon: the shore, simplified to about 90 m (the islands' simplification, though not done together with theirs, so Clinton's and Langley's bands do not follow Whidbey's published outline exactly), widened about 50 m either side, so a band about 100 m wide across the shore. A band rather than a line, because SalishSea.io marks every cell of the water mask that a shape's edge crosses and measures from those cells, so a band gives the same area a line would and is read as the islands are; and rather than the land alone, because the simplified shore runs a little off the land in places, where a strip of land only would break into pieces. Unlike an island's, the town's point is usually not inside its waterfront.

**Nothing in it comes from OpenStreetMap,** so the file keeps the governments' terms ([030](030-islands-are-published-as-outlines-from-government-data.md)).

## Rejected

SalishSea.io's decision 131 records why a circle round the town's point, the town's legal boundary, and areas cut where another place is nearer were rejected. Here:

- **The shore as a line.** SalishSea.io's code reads polygons only.
- **Ends named by the gazetteer's points** (Apple Cove Point, President Point) rather than coordinates. Many ends have no name (the south end of Lighthouse Park), and a cape's point is not always on the charts' shore.
- **Bridging the mouths of basins and marinas,** so that Everett's waterfront is not 14 km of shore round the naval station's basins for about 5 km of waterfront. The margin SalishSea.io adds takes in the basins anyway, and closing gaps in the land would join Jetty Island to Everett.

## Known problems

- A waterfront follows every pier and basin the charts draw that is wider than about 90 m, so its length in kilometres says little about how far it runs along the coast.
- A waterfront is used only for a name that is also in the place lists. Magnolia is not yet ([#62](https://github.com/salish-sea/basemap/issues/62)).
- A name has one waterfront, on one piece of land: a town on both sides of a channel, or Seattle with Harbor Island, can't be given both.
- The points and ids are GNIS's, so a British Columbia town can't yet be entered; it would need CGNDB's.
- A waterfront across a river mouth that the charts draw inland would be traced up one bank and down the other.
- On a build of a smaller area, a waterfront whose shore its box cuts stops the build, where an island in the same place is skipped.
