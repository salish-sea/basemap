# 030 — Islands are published as outlines, from government data

**Status:** accepted · **Decided:** 2026-11-30, by Peter, after a Fable review of the plan · **Context:** [#58](https://github.com/salish-sea/basemap/issues/58), SalishSea.io's `salish-quqf.8`

## Context

SalishSea.io wants to know how far a sighting was from the place its report names, measured to the place's edge, not to a point near its middle. Waters have edges already: the water regions ([027](027-every-water-name-has-a-region-and-the-regions-cover-the-water.md)). Islands, towns and parks have only points. Against Orca Network's staff's placement of 3,265 reports, SalishSea.io measured island readings at a median of 6.3 km from the island's point, only 2% within 1 km. For an island, most of that distance is the island's size.

#58 asked for outlines of islands, towns and parks in one build. The review found that islands need no new source, since the land and the islands' names are already in the build, and that they have the clearest gain. Towns and parks need several new sources each, and much of their remaining distance is reports that name a place other than where the animals were ("heading towards Colvos", "viewing from Point No Point"), which no outline fixes. **So islands come first,** scored before towns and parks are decided.

## Decision

**Each version publishes `places-outlines.json`,** beside the place lists and stored by its contents' hash as they are ([018](018-the-names-the-map-labels-are-published-as-lists.md)), and named in the style's metadata under `salishsea:places` as `outlines`. It is a GeoJSON FeatureCollection, like `places-regions.json`. Each feature is an island's outline, with the gazetteer's `name`, a `kind` of `island`, the gazetteer's point as `lon` and `lat`, and the gazetteer's own `id` (`GNIS <feature id>` or `CGNDB <key>`), because names repeat: there are three Smith Islands. It covers the search lists' box, 126–122°W and 47–50.5°N.

**Each island named in GNIS or CGNDB takes the land its point is on** ([scripts/outlines.py](../scripts/outlines.py)): the land the regions leave out ([027](027-every-water-name-has-a-region-and-the-regions-cover-the-water.md)), NOAA's chart land and British Columbia's terrestrial boundary, with touching pieces merged. CGNDB's names are read in English or an undetermined language only, as the regions read them. Some islands get no outline:

- **A group's name,** such as "Wasp Islands" or "Deer Group": the gazetteers give a group only a point, which falls on one of its islands.
- **A point off the land:** mostly rocks, which the charts don't draw as land.
- **Islands on the mainland and in lakes.** British Columbia's land fills in its rivers and lakes, so the river islands of the Fraser are part of the mainland, and Beauty Island, in a lake, is part of Vancouver Island's land. "Inland islands are not useful to anyone" (Peter). Land that doesn't touch the sea in the water mask ([028](028-the-water-mask-is-published.md)) is left out too.
- **An island under a hectare,** about 100 m across, or one the simplification to about 90 m doesn't keep half of. For it, a point says as much as an outline.
- **On the box's edge.** The land is read within about 30 km of the box, and land the edge of that cuts is not all there: the mainland, and on a small test build, islands only partly in it. Only Vancouver Island is published cut, at 126.3°W, since the readings it serves are in the box.

**Land that several names share is cut at its narrowest neck between them,** so each name has its own side. Peter, on giving Vashon and Maury one outline: "if someone says 'off of Maury', that means something specific". The land is drawn on a grid of about 11 m and shrunk evenly, keeping only what lies farther than a growing distance from its edge, until the names' points are on separate pieces; then the pieces grow back through the land, and any land the grid didn't reach, such as a pier narrower than a cell, joins the part it is nearest. A neck wider than 150 m is no join, and the smaller name gets no outline. Then its point merely lies on a larger island's land: Utah Rock, which GNIS calls an island, is on dry land in the middle of San Juan Island, and Bishop Islet is in a lake on Nelson Island. Over the Salish Sea that cuts:

| Islands | Neck, about |
|---|---|
| Fisgard, Large Bedford, Maud, Kiket and Fidalgo, Gooch and Rum | 22 m |
| Argyle and Heath Islets | 33 m |
| Hyphocus | 67 m |
| Canoe and Pass | 89 m |
| Vashon and Maury, at the isthmus at Portage | 111 m |

The widths are how far the land had shrunk when the two names' points came apart, to the nearest half cell. Maury comes out at 18 km² and Vashon at 74 km². The next widest necks, drawn with an earlier version of the shrinking, were Johnstone Island's (about 290 m), Skull Islet's (850 m) and Mainguy Island's (1.8 km), and are not real joins. Vancouver Island owns its own land whatever else is named on it, and only the land within about 8 km of each smaller name is cut, since the whole island is too large to draw at 11 m. Other land is cut whole; its owner, the name farthest from the sea, keeps only the land on its side of each neck. A name given twice within 2 km is one island, as GNIS gives Posey and Skipjack Islands; two of one name farther apart are two.

**Outlines are simplified to about 90 m,** the water mask's cell, the parts of one piece of land together so that they still meet without overlapping, with coordinates to about 10 m. **Each island's point lies inside its outline:** it is the gazetteer's, except for 9 small islands whose shore the simplification moved past their point, which take a point just inside the nearest shore: at most 57 m from the gazetteer's (Poyntz Island), most under 15 m. The 2026-11-30 coast build gives 503 outlines, 472 KB and 115 KB gzipped. 166 group names, 42 points off the land, 88 islands on land the box cuts (the mainland), one inland island and 225 islands under a hectare have none.

**Nothing in the file comes from OpenStreetMap,** so it keeps the governments' terms, as the regions and the water mask do ([027](027-every-water-name-has-a-region-and-the-regions-cover-the-water.md)): public domain for the US, the Open Government Licence – Canada for Canada's names, and the Open Government Licence – British Columbia for the province's land.

**The names and points are the gazetteers',** so the file can name an island without OpenStreetMap (Peter's choice). But they are not always the names reports use: GNIS's Hat Island is not the island reports call Hat Island, which GNIS names Gedney Island. So SalishSea.io still finds names with its own lists, and takes an outline where the kind and name match and the points are within 5 km.

## How it was measured

Scored with SalishSea.io's staff points (its `scripts/gold/staff-points-score.ts`, reading this file before publishing), with SalishSea.io matching an outline to a reading by the land the reading's point is on, else by name within 2 km of the outline, else by name within 5 km of its point. 317 of the 328 island readings match an outline. The other 11 are Smith and Ebey Islands in the Snohomish River's delta, on the mainland, which rightly have none. Measured to the shore, island readings are at a median of 1.4 km, down from 6.3 km to the island's point. 38% are within 1 km, up from 2%, and 89% within 5 km, up from 42%. Nine in ten of the staff's points fall within 4.5 km of the island when the margin is chosen on even years; on odd years, that margin holds 92%, and 2.5 km holds 80%.

Names alone would have matched only 151: OpenStreetMap's point for Whidbey Island is 17 km from GNIS's, Camano's 6 km, and OpenStreetMap's Hat Island is GNIS's Gedney Island.

## Rejected

- **Towns and parks in the same version,** as #58 asked. They wait for the islands' score. If they follow: towns from the Census Bureau's TIGER/Line places, census-designated places included, and British Columbia's legally defined municipalities, not Statistics Canada's census subdivisions, whose server answers a build with a bot check (027). Parks only on the shore, from PAD-US filtered to parks, British Columbia's parks and its Local and Regional Greenspaces, and CPCAD for national parks. Both clipped to the land.
- **One outline for joined land, marked as shared,** or a hand-kept list of which name owns it. A shared outline loses what "off Maury" means; the neck finds the cut a person would make, and the 150 m limit leaves out the names that merely sit on a larger island.
- **Giving the owner of joined land all that is left after the cuts.** Kiket's point is 20 m farther from the sea than Fidalgo's, so Kiket owns their land, and it took 14 scraps of Fidalgo's shore that the grid hadn't reached, up to 13 km away. The owner now keeps only its own side.
- **OpenStreetMap's islands.** As good, but under the ODbL, which would follow an island's name into SalishSea.io's Darwin Core archive (027).
- **An outline for a group of islands,** made from the islands near its point. The gazetteers don't say which islands a group holds.

## Known problems

- An islet the land draws joined to a larger island by a neck wider than 150 m has no outline, while one joined by a narrower neck does.
- A group's islands have outlines only under their own names, so a report that names "the Wasp Islands" is measured to a point.
- Islands outside 126–122°W, 47–50.5°N have no outline, though the regions reach farther, and Vancouver Island's outline stops at 126.3°W.
- The neck's width is found on a grid of about 11 m, so a neck close to 150 m could fall either side of the limit with a small change in the land.
