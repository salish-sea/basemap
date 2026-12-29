# Changelog

What changed in each version of the basemap, for someone using it, newest first. Each version since 2026.10.14 has an index page that links every file it is made of; from 2026.11.4 on, the page also shows the version's map and every name it labels.

## Unreleased

## 2026.12.6 — 2026-12-29

[Index page](https://tiles.salishsea.io/2026.12.6/index.html) · [Changes](https://github.com/salish-sea/basemap/compare/2026.12.5...2026.12.6)

- A new list, `places-basin.json`, holds one outline of the Salish Sea and the land that drains to it, for a site that wants to shade its map outside the Salish Sea, or tell whether a sighting was in it, by the watershed's real edge rather than by a rectangle. It runs from Olympia to the head of Bute Inlet and from Cape Flattery to the crest of the Cascades, with the Fraser only as far up as the top of its canyon, near Lytton. It is GeoJSON, about 14 KB compressed, from government data only, and is named in the style's metadata under `salishsea:places` as `basin`. Nothing on the map changes ([decision 036](decisions/036-the-salish-seas-basin-is-published-as-one-outline.md)).

## 2026.12.5 — 2026-12-27

[Index page](https://tiles.salishsea.io/2026.12.5/index.html) · [Changes](https://github.com/salish-sea/basemap/compare/2026.12.4...2026.12.5)

- A dark map, for looking at a screen in the evening: from this version on, each has a second style, `style-dark.json`, beside `style.json`. The land is nearly black and the water is lit, darker where deeper; lakes are dimmed so they don't stand out, and in Seattle the lit water stops at the Ballard Locks. It has the same layers as the light style, under the same names, and draws the same archives. The light style and the image tiles are unchanged. Your own marks, and MapLibre's controls and credits, need colours that suit a dark map ([decision 035](decisions/035-a-dark-map-is-published-beside-the-light-one.md)).
- The buoys that mark the shipping lanes and the channels are drawn, because sighting reports place whales by them ("west of the green buoy off Scatchet Head"). In the Salish Sea there are 20 lane buoys, as yellow pillars from zoom 9 with their letters from 11; 91 channel buoys in open water, as red cones and green cans from zoom 10 with their numbers from 12; and 65 at harbours' entrances, smaller, from zoom 13. They are always on; to hide them, set the layer `buoys` to not visible. They come from NOAA's charts, so Canadian waters have few. They are in `routes.pmtiles`, as the layer `buoys`, and are left out of the image tiles, as the lanes are. The credit for that archive now reads "Shipping lanes and buoys: NOAA, Fisheries and Oceans Canada" ([decision 034](decisions/034-the-charts-buoys-are-drawn-because-reports-name-them.md)).

## 2026.12.4 — 2026-12-27

[Index page](https://tiles.salishsea.io/2026.12.4/index.html) · [Changes](https://github.com/salish-sea/basemap/compare/2026.12.3...2026.12.4)

- Headlands that the gazetteers call cliffs are labelled on the map and listed, as points are. GNIS files Duwamish Head, Foulweather Bluff and Devils Head as cliffs, a class the basemap didn't read, so they were missing although sighting reports name them. A cliff is kept only if it is on the sea, and appears from zoom 10 to 13 by how much open water lies off it, by the same rules as a point. That adds 123 names along the coast, 32 of them to the gazetteers' list, as kind `point`. Double Bluff, kept by hand until now, is one of them, and its zoom in the list is now 11 rather than 13. Scatchet Head, which the map labels only from zoom 13, is added to the list by hand ([decision 006](decisions/006-marine-names-and-the-boundary-come-from-government-gazetteers.md)).
- The image tiles and the comparison page are drawn with MapLibre 6.23. The image tiles look the same. On a map, some names along lines, such as ferry routes and roads, sit in different places than with MapLibre 6.19, and a few give way to others.
- The water mask no longer closes some narrow channels that the charts leave open. Since 2026.11.4 it had closed the cut between Thetis and Penelakut Islands, about 15 km round by water, and a channel near Palmer Point in Barkley Sound, about 10 km round. The mask gains 896 cells of water along the whole coast and loses 9 ([decision 028](decisions/028-the-water-mask-is-published.md)). The water regions are grown through the mask, so about 195 of the 1,454 have a different outline, most by less than a hundredth of their area; about 20 change by more than a tenth, among them Burleith Arm, from 0.1 to 1.6 km², and Browning Passage, off Balaklava Island, from 2.9 to 5.4 km². Two change their names, which a site that looks them up by name must follow: Clam Bay (Porlier Pass) is now Clam Bay (Stuart Channel), and Margaret Bay (Boswell Inlet) is now Margaret Bay (Smith Sound).

## 2026.12.3 — 2026-12-16

[Index page](https://tiles.salishsea.io/2026.12.3/index.html) · [Changes](https://github.com/salish-sea/basemap/compare/2026.12.2...2026.12.3)

- Anchorages where tankers and cargo ships wait are in the style, hidden, for a site to offer as a layer to switch on: set the layers `anchorage_areas`, `anchorage_outlines`, `anchorage_names` and `anchorage_berths` to visible. Shown, they are tinted from zoom 9 in the shipping lanes' colour and named from zoom 11: in US waters the charts' anchorage areas, and in Canadian waters each berth of Fisheries and Oceans Canada's commercial anchorages as the circle a ship at anchor there swings through, joined into one area per anchorage, with the berth's letter or number from zoom 13. They are in `routes.pmtiles`, as the layers `anchorages`, `anchorage_names` and `anchorage_berths`, and are left out of the image tiles, as the lanes are ([decision 032](decisions/032-anchorages-are-drawn-from-the-charts-and-canadas-list.md)).
- Kelp and eelgrass beds are in the style, hidden, for a site to offer as one layer to switch on: set the layers `habitat_kelp`, `habitat_kelp_outline`, `habitat_eelgrass`, `habitat_eelgrass_outline` and `habitat_eelgrass_shore` to visible. Shown, they are drawn from zoom 9 under the lanes and labels, kelp in brown and eelgrass in olive green: Washington's monitored kelp beds and British Columbia's, Canada's surveyed eelgrass beds and the eelgrass its aerial video saw along the shore, and, fainter and not outlined, the areas where Washington's monitoring recorded eelgrass, which are not beds. They are in a new archive, `habitat.pmtiles`, with the layers `kelp` and `eelgrass`, and are left out of the image tiles ([decision 033](decisions/033-kelp-and-eelgrass-beds-are-one-hidden-layer-from-surveys.md)).

## 2026.12.2 — 2026-12-03

[Index page](https://tiles.salishsea.io/2026.12.2/index.html) · [Changes](https://github.com/salish-sea/basemap/compare/2026.12.1...2026.12.2)

- A new list, `places-ferries.json`, holds the Salish Sea's regular ferry routes (Washington State Ferries, BC Ferries, the Lummi Island ferry, Black Ball's Coho and the Victoria Clipper) as OpenStreetMap maps them and the map draws them, each with its name, its network, and the landings at its two ends, named as the OpenStreetMap list names them. It is for reading reports that place whales by a ferry lane, and is under the ODbL ([decision 018](decisions/018-the-names-the-map-labels-are-published-as-lists.md)).
- Parks are tinted only on their land. Many parks' boundaries take in the water around them, and the map tinted that too: Flores Island Provincial Park's tint covered Cow Bay, and Pacific Rim National Park Reserve's much of Barkley Sound. Every park is now tinted from its own outline less the sea, as the nature reserves named as parks already were, and a park the map doesn't name is no longer tinted ([decision 026](decisions/026-parks-are-named-at-their-headquarters-and-reserves-tinted-on-the-land.md)).

## 2026.12.1 — 2026-12-03

[Index page](https://tiles.salishsea.io/2026.12.1/index.html) · [Changes](https://github.com/salish-sea/basemap/compare/2026.11.5...2026.12.1)

- The gazetteers' list holds 13 more places that sighting reports name and the lists' rules left out, kept by hand in `places-added.json`: the waters Deception Pass, Boston Harbor and Cultus Bay; Baby Island; Double Bluff, Fox Spit and Deception Pass campground; the communities Vaughn, Seabeck, Titlow, Hidden Beach and Summerland; and Magnolia, as a `neighbourhood`. Alki Point is also called Alki, Harstine Island Harstene, Titlow Titlow Beach and Magnolia Magnolia Bluff. Two kinds are new to the lists: `community` and `neighbourhood` ([decision 018](decisions/018-the-names-the-map-labels-are-published-as-lists.md)).
- `places-outlines.json` also holds the waterfronts of towns that reports name, as kind `waterfront`: the stretch of shore a report means by the name, such as Edmonds's downtown waterfront and ferry landing rather than the city's limits. The first are Kingston, Edmonds, Mukilteo, Clinton, Langley, Tacoma, Everett, Seattle and Magnolia. Each is a band about 100 m wide across the shore, traced along the charts' shore between two ends kept by hand in `waterfronts.json`, with the town's point in GNIS ([decision 031](decisions/031-towns-waterfronts-are-traced-between-ends-kept-by-hand.md)).

## 2026.11.5 — 2026-11-30

[Index page](https://tiles.salishsea.io/2026.11.5/index.html) · [Changes](https://github.com/salish-sea/basemap/compare/2026.11.4...2026.11.5)

- A new list, `places-outlines.json`, holds the outlines of the Salish Sea's islands: 503 islands from the US and Canadian gazetteers, each the land its point is on, from NOAA's charts and British Columbia, simplified to about 90 m. Where the land joins two named islands, it is cut at the narrow neck between them, so Maury Island is apart from Vashon. A site can measure how far a sighting was from an island's shore rather than its middle. The style names it under `salishsea:places` as `outlines`. Nothing in it comes from OpenStreetMap ([decision 030](decisions/030-islands-are-published-as-outlines-from-government-data.md)).
- Work Sans Regular, Medium and Bold are published with the other fonts, so a site that draws its own labels on the map can set them in Work Sans, as SalishSea.io's are to be: name `Work Sans Regular`, `Work Sans Medium` or `Work Sans Bold` in a layer's `text-font`. They hold English text with ×, ·, °, en dashes and curly apostrophes. The basemap's own labels are unchanged ([decision 029](decisions/029-work-sans-is-published-for-salishsea-ios-own-labels.md)).

## 2026.11.4 — 2026-11-25

[Index page](https://tiles.salishsea.io/2026.11.4/index.html) · [Changes](https://github.com/salish-sea/basemap/compare/2026.11.3...2026.11.4)

- **Image tiles stop at zoom 14.** A site that asks for zoom-15 image tiles now gets none: enlarge zoom 14's instead, as SalishSea.io does since [salish-sea/salishsea-io#911](https://github.com/salish-sea/salishsea-io/pull/911). Zooms 11 to 14 cover the same ground as before, and the coast's set shrinks from 63,935 tiles to 28,066 ([decision 014](decisions/014-image-tiles-are-drawn-from-the-style-along-the-shore.md)).
- The index page shows the version's map, and a table of every name the map labels and every place in the place lists, with where each is and the zoom it first appears at; choose a name to see it on the map. Labels that come from Protomaps' own map, such as streets, aren't in it. The same table is in `names.tsv` beside the page, with a link to the map at each name.
- The water mask no longer shows spits and jetties narrower than one of its cells, about 90 m, as water, so a route by sea goes around them: a track at Port Angeles used to cross Ediz Hook, and now rounds its tip ([decision 028](decisions/028-the-water-mask-is-published.md)).
- The image tiles and the comparison page are drawn with MapLibre 6.19.

## 2026.11.3 — 2026-11-15

[Index page](https://tiles.salishsea.io/2026.11.3/index.html) · [Changes](https://github.com/salish-sea/basemap/compare/2026.11.2...2026.11.3)

- A third place list, `places-parks.json`, holds the Salish Sea's parks, nature reserves and national parks whose land comes within 100 m of the sea: 1,465 parks, including small ones the map names only at close zooms, such as Stamm Overlook Park. The style names it under `salishsea:places` as `parks`. A site's search should not load it; the two lists the search uses are unchanged ([decision 018](decisions/018-the-names-the-map-labels-are-published-as-lists.md)).
- The map uses OpenStreetMap data from Protomaps' build of 2026-11-15.

## 2026.11.2 — 2026-11-05

[Index page](https://tiles.salishsea.io/2026.11.2/index.html) · [Changes](https://github.com/salish-sea/basemap/compare/2026.11.1...2026.11.2)

- Mountains are shaded more lightly. The Olympics, the Cascades and the Coast Mountains had been the darkest part of the map at zooms 9 and 10, which made rivers hard to follow through them. Low islands such as the San Juans keep most of their shape, and the seafloor looks as before ([decision 002](decisions/002-the-relief-is-shaded-by-maplibre.md)).

## 2026.11.1 — 2026-11-05

[Index page](https://tiles.salishsea.io/2026.11.1/index.html) · [Changes](https://github.com/salish-sea/basemap/compare/2026.10.22...2026.11.1)

- The water mask is published: a 1-bit PNG of the water (5,600 by 11,405 cells over 129 to 122°W and 42 to 51.5°N) and a JSON file that gives its box, cell size, sources and licence. It lets a site measure the distance between two points by sea rather than in a straight line. The style names both under `salishsea:water`, and the index page lists them. A search for a route across the mask must allow diagonal steps between cells; with only straight steps, narrow passages such as Dodd Narrows are closed ([decision 028](decisions/028-the-water-mask-is-published.md)).
- The map uses OpenStreetMap data from Protomaps' build of 2026-11-05.
- The comparison page (`<version>/viewer/index.html`) now shows the map beside the same map without its relief, instead of beside Esri's ocean basemap.

## 2026.10.22 — 2026-10-29

[Index page](https://tiles.salishsea.io/2026.10.22/index.html) · [Changes](https://github.com/salish-sea/basemap/compare/2026.10.21...2026.10.22)

- This version restores the relief shading that 2026.10.21 lacked, and is otherwise the same map. The build now refuses to publish an archive that is empty or cut short.

## 2026.10.21 — 2026-10-29

[Index page](https://tiles.salishsea.io/2026.10.21/index.html) · [Changes](https://github.com/salish-sea/basemap/compare/2026.10.20...2026.10.21)

- **Don't use this version:** it was published with an empty elevation archive, so it has no relief shading. Use 2026.10.22 or later.
- This is the first published version with water regions: one region for each water name the map labels, together covering the water. They are in an archive of their own, `regions.pmtiles`, which the image tiles leave out and the style draws only when a page turns two hidden layers on, and in a list, `places-regions.json`, beside the place lists. The regions are made from government data only, so Lake Washington and Salmon Bay, which reach the sea only through a lock, are left out ([decision 027](decisions/027-every-water-name-has-a-region-and-the-regions-cover-the-water.md)).
- The map uses OpenStreetMap data from Protomaps' build of 2026-10-29.

## 2026.10.20 — 2026-10-29

[Changes](https://github.com/salish-sea/basemap/compare/2026.10.19...2026.10.20)

- **Never published:** its build failed while writing the index page. Its changes, the water regions, are in 2026.10.21.

## 2026.10.19 — 2026-10-22

[Index page](https://tiles.salishsea.io/2026.10.19/index.html) · [Changes](https://github.com/salish-sea/basemap/compare/2026.10.18...2026.10.19)

- Parks over 1 km across are named at their headquarters (a visitor centre, ranger station or office) rather than at any point inside them. Deception Pass State Park's name no longer sits in its quiet north end ([decision 026](decisions/026-parks-are-named-at-their-headquarters-and-reserves-tinted-on-the-land.md)).
- Nature reserves that are named as parks, about 545 of them, are tinted as parks on the land they cover. This includes many Washington state parks, which OpenStreetMap maps as nature reserves. Other reserves, such as state forests and wildlife areas, are not tinted.
- Peninsulas are named, from a zoom that depends on their size: Key, Kitsap and Miller Peninsulas had no names before ([decision 023](decisions/023-peninsulas-are-named-from-a-zoom-set-by-their-size.md)).
- Where labels collide, natural features such as islands now win over towns, and cities win over both, so a park's name no longer takes an island's place ([decision 024](decisions/024-natural-features-are-named-before-towns-and-cities-before-them.md)). Ketron Island is no longer labelled twice.
- The map uses OpenStreetMap data from Protomaps' build of 2026-10-22.

## 2026.10.18 — 2026-10-21

[Index page](https://tiles.salishsea.io/2026.10.18/index.html) · [Changes](https://github.com/salish-sea/basemap/compare/2026.10.17...2026.10.18)

- The image tiles are no longer drawn blank. About 190 of 2026.10.17's 63,935 image tiles were squares of plain background colour; none are now.
- The map uses OpenStreetMap data from Protomaps' build of 2026-10-21.

## 2026.10.17 — 2026-10-20

[Index page](https://tiles.salishsea.io/2026.10.17/index.html) · [Changes](https://github.com/salish-sea/basemap/compare/2026.10.16...2026.10.17)

- Washington's salmon labels are now whole river systems, labelled where each reaches the sea. The Duwamish, Black and Green labels at Tukwila used to appear at different zooms, and the Black's disappeared as you zoomed in ([decision 020](decisions/020-each-river-mouth-is-labelled-with-its-salmon-runs.md)).

## 2026.10.16 — 2026-10-19

[Index page](https://tiles.salishsea.io/2026.10.16/index.html) · [Changes](https://github.com/salish-sea/basemap/compare/2026.10.15...2026.10.16)

- Shipping lanes are fainter: outlines at 30% strength with precautionary areas dashed, arrows at half strength from zoom 10, names from zoom 12, and the separation zones no longer drawn. They had been the boldest thing on the water after the sightings ([decision 019](decisions/019-shipping-lanes-are-drawn-from-the-charts.md)).
- The Skeena, Nass, Stikine, Taku and Alsek are labelled with their salmon runs. The Peace and the Columbia, which reach the sea outside British Columbia, still are not.

## 2026.10.15 — 2026-10-19

[Index page](https://tiles.salishsea.io/2026.10.15/index.html) · [Changes](https://github.com/salish-sea/basemap/compare/2026.10.14...2026.10.15)

- Shipping lanes are drawn from NOAA's and Fisheries and Oceans Canada's charts, on the map but not in the image tiles ([decision 019](decisions/019-shipping-lanes-are-drawn-from-the-charts.md)).
- Each named river that reaches the sea is labelled at its mouth with the salmon and steelhead runs it carries, from WDFW, NWIFC and Fisheries and Oceans Canada ([decision 020](decisions/020-each-river-mouth-is-labelled-with-its-salmon-runs.md)).
- Islets that OpenStreetMap tags only as islets are labelled, such as Ben Ure and Deception Islands at Deception Pass, and so are named islands too small for Protomaps to label.
- Named forests are no longer labelled, because in Washington most are timberland named for its owner ([decision 016](decisions/016-points-of-interest-are-where-people-watch-from.md)).

## 2026.10.14 — 2026-10-19

[Index page](https://tiles.salishsea.io/2026.10.14/index.html) · [Changes](https://github.com/salish-sea/basemap/compare/2026.10.13...2026.10.14)

- Each version has an index page that links all of its files, and a GitHub release that links the page. The image tiles, place lists and archives are named for their contents, so their addresses cannot be guessed from a version number. The README lists the newest version's files.
- In the OpenStreetMap place list, a place that shares its name with another now says which island it is on. SalishSea.io's search used to put the Cattle Point on San Juan Island "near Lopez Island".

## 2026.10.13 — 2026-10-16

[Changes](https://github.com/salish-sea/basemap/compare/2026.10.12...2026.10.13)

- The place lists hold the Salish Sea's larger places, about 2,200, in place of the 17,725 names the whole coast labels: the bodies of water and points the map labels by zoom 12, the islands large enough to label at zoom 13, and the cities, towns, villages and ferry terminals. They shrink from 272 KB to 32 KB gzipped ([decision 018](decisions/018-the-names-the-map-labels-are-published-as-lists.md)).
- There is one ferry terminal for each landing the map's routes reach, named as most records name it: 218 OpenStreetMap records, which included berths and foot ramps, become 92 landings.

## 2026.10.12 — 2026-10-16

[Changes](https://github.com/salish-sea/basemap/compare/2026.10.11...2026.10.12)

- Each version now publishes two JSON lists of the places the map labels, so a site can search them: water bodies and points from the government gazetteers, and OpenStreetMap's islands, towns and ferry terminals. They are separate because their licences differ. The style names them in its metadata as `salishsea:places` ([decision 018](decisions/018-the-names-the-map-labels-are-published-as-lists.md)).
- Islets and small islands, which Protomaps files under points of interest and never draws, are labelled from the zoom Protomaps gives each.

## 2026.10.11 — 2026-10-15

[Changes](https://github.com/salish-sea/basemap/compare/2026.10.10...2026.10.11)

- Depth labels are set in Noto Serif and drawn level rather than turned along their lines. A serif 1 stands on its foot at any angle, so 150 m no longer reads as 750 m ([decision 017](decisions/017-depth-labels-are-set-in-a-serif.md)). The serif's glyphs are served with the other fonts from tiles.salishsea.io.

## 2026.10.10 — 2026-10-15

[Changes](https://github.com/salish-sea/basemap/compare/2026.10.9...2026.10.10)

- **Superseded by 2026.10.11.** Depth labels are set in Noto Sans Regular instead of Italic, so that a 1 stands upright, which didn't fully work.

## 2026.10.9 — 2026-10-15

[Changes](https://github.com/salish-sea/basemap/compare/2026.10.8...2026.10.9)

- Points of interest are limited to where people watch from: beaches, parks, forests, peaks, marinas, ferry terminals, aerodromes, museums and zoos, plus benches, toilets and drinking water at the closest zooms. Restaurants, cafes, shops and schools along the waterfront are no longer drawn ([decision 016](decisions/016-points-of-interest-are-where-people-watch-from.md)).

## 2026.10.8 — 2026-10-15

[Changes](https://github.com/salish-sea/basemap/compare/2026.10.7...2026.10.8)

- Landmarks are drawn from zoom 11: lighthouses, the landmarks the charts mark, and tall radio towers, with their own icons. They win over bay and depth labels where they collide ([decision 015](decisions/015-landmarks-are-what-the-charts-mark-and-tall-towers.md)).

## 2026.10.7 — 2026-10-14

[Changes](https://github.com/salish-sea/basemap/compare/2026.10.6...2026.10.7)

- This is the first published version with image tiles, for sites that stitch tiles into a picture, such as profile maps and preview cards. They are drawn from the style without its labels, in 256-pixel tiles each drawn at 512 pixels. Counting zoom in 256-pixel tiles, as Esri's are numbered, they cover zooms 0 to 5 over the coarse map, 6 to 10 over the coast and a little past it, and 11 to 15 only along the Salish Sea's shore. A version's style names them under `salishsea:images` ([decision 014](decisions/014-image-tiles-are-drawn-from-the-style-along-the-shore.md)).
- The tiles stay in Web Mercator ([decision 013](decisions/013-the-tiles-are-in-web-mercator.md)).

## 2026.10.6 — 2026-10-14

[Changes](https://github.com/salish-sea/basemap/compare/2026.10.5...2026.10.6)

- **Never published.** Its changes, to the build only, are in 2026.10.7.

## 2026.10.5 — 2026-10-14

[Changes](https://github.com/salish-sea/basemap/compare/2026.10.4...2026.10.5)

- The coarse map now has land. 2026.10.4 had its seafloor but no land.

## 2026.10.4 — 2026-10-14

[Changes](https://github.com/salish-sea/basemap/compare/2026.10.3...2026.10.4)

- A coarse map of the Northeast Pacific (180 to 90°W) lies under the detailed coast, so a map can zoom out or pan past the coast's edges without a blank. The relief no longer shades a cliff along the coast's edge ([decision 012](decisions/012-a-coarse-map-covers-the-northeast-pacific.md)).

## 2026.10.3 — 2026-10-14

[Changes](https://github.com/salish-sea/basemap/compare/2026.10.2...2026.10.3)

- The detailed coast is widened to 136 to 120°W and 36 to 54.8°N, to cover everywhere SalishSea.io takes killer whale sightings from ([decision 011](decisions/011-the-coast-covers-salishsea-ios-data.md)).

## 2026.10.2 — 2026-10-14

[Changes](https://github.com/salish-sea/basemap/compare/2026.10.1...2026.10.2)

- The style's fonts and icons are served from tiles.salishsea.io, not from Protomaps' site, so a page that uses the map needs to allow only that one site ([decision 010](decisions/010-fonts-and-icons-are-served-with-the-tiles.md)).

## 2026.10.1 — 2026-10-14

- The first version, published at tiles.salishsea.io as a MapLibre style with vector tiles. The sea is tinted by depth bands, with depth contours labelled at their depths, from Canada's depth grid where it has data and NOAA's elsewhere, and GEBCO in the deep ocean ([decision 001](decisions/001-canadas-depth-grid-comes-first.md), [decision 009](decisions/009-gebco-fills-the-deep-ocean.md)). Ground that dries at low tide is drawn as mud flats ([decision 004](decisions/004-ground-that-dries-at-low-tide-is-drawn.md)).
- Relief is shaded in the browser by MapLibre from elevation tiles ([decision 002](decisions/002-the-relief-is-shaded-by-maplibre.md)). Land is one flat colour except parks, which are tinted green ([decision 003](decisions/003-land-is-flat-except-parks.md)). Rivers are blue from zoom 9 and streams from zoom 13, and fade into the sea's tint by zoom 12.
- Named passenger ferry routes are drawn from zoom 9, as one line per channel up to zoom 12 and as mapped from zoom 13 ([decision 005](decisions/005-ferry-routes-are-drawn-from-zoom-9.md)).
- Names of bays, straits, channels and points come from the US and Canadian government gazetteers, moved toward open water and turned along it, with the Canada-US boundary at sea drawn as a grey dash and dot ([decision 006](decisions/006-marine-names-and-the-boundary-come-from-government-gazetteers.md)).
- Published versions are numbered in CalVer and never change once published ([decision 007](decisions/007-published-builds-are-dated-and-never-change.md)). Versions share unchanged archives, so each file is stored once.
