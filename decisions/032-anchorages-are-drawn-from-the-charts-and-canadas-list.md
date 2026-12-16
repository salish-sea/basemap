# 032 — Anchorages are drawn from the US charts and Canada's list of commercial anchorages, with the lanes

**Status:** accepted · **Decided:** 2026-12-15, by Peter · **Follows:** SalishSea.io's `salish-3zok.33`

## Context

Tankers and cargo ships wait at anchor for a berth, and the Gulf Islands' anchorages in particular have grown busy: Clear Seas found that time at anchor in the Canadian Salish Sea rose 90% from 2016 to 2023 while traffic fell 14% ([report](https://clearseas.org/wp-content/uploads/Salish-Sea-Anchorages-Report_Clear-Seas_FINAL.pdf)). A ship at anchor makes noise in water the whales use. It is also a point of reference that watchers use: an anchored ship is large, stays put for days and is easy to see, so reports place whales by it ("passing the freighter anchored off Thetis", "off the Cowichan Bay anchorage"). The map showed no anchorages.

Open sources, each opened and counted on 2026-12-15:

- **NOAA's electronic charts**, through [ENC Direct](https://encdirect.noaa.gov/), as for the lanes ([019](019-shipping-lanes-are-drawn-from-the-charts.md)): the anchorage areas, in the public domain. In the Salish Sea they are the anchorages set by regulation in 33 CFR 110.230, drawn once at each chart scale and cut at the edges of the chart cells, and some unnamed small-boat anchorages in harbours.
- **NOAA MarineCadastre's anchorages** (Anchorage.zip): the same regulated anchorages, 22 here, one of them under an older name (Yukon Harbor, which the charts call Orchard Point), plus Port Angeles's restricted area and the Bangor submarine base's security zone, which aren't anchorages.
- **Fisheries and Oceans Canada's [Active Commercial Shipping Anchorages in Pacific Canada](https://open.canada.ca/data/en/dataset/2ccbf2d7-0b1c-4ee5-8d8f-43acc16ef1e1)**, Open Government Licence – Canada: 117 numbered berths on the coast, 85 in the Salish Sea (Cowichan Bay A to F, English Bay 1 to 18, Plumper Sound, Trincomali and others), each a point with its depth, the longest ship it takes and the radius a ship at anchor there swings through. It downloads from DFO's catalogue as a zipped geodatabase.
- **Fisheries and Oceans Canada's [Canadian Anchorages and Anchorage Areas](https://open.canada.ca/data/en/dataset/622a7f72-4a00-4f9e-b04f-af6551c77db3)**, from Canada's charts: the outlines of anchorage areas and the chart's anchor berths, with a name and a note each, but no depth, ship length or radius. It is served only from egisp.dfo-mpo.gc.ca, which on 2026-12-15 completed each connection's handshake and then reset it, from Hostess and from 40 countries including a Canadian address in Vancouver, while the department's other sites on the same address answered. No other copy was found.
- **OpenStreetMap's sea marks**: 61 anchorage points in British Columbia, most copied from the Port of Vancouver's list, under the ODbL.

## Decision

**The style holds each anchorage where tankers and cargo ships anchor, hidden, for a site to show as a layer people switch on; shown, it is drawn from zoom 9 in the lanes' raspberry and named from zoom 11** ([scripts/anchorages.py](../scripts/anchorages.py), [style/style.ts](../style/style.ts), `routeLayers`):

- **In US waters, the charts' named anchorage areas,** from ENC Direct, as the lanes come from it. A chart cell's pieces of one area are joined, and the copies of an area at each scale are matched by where they lie, not by name, since the harbour chart calls both of Bellingham Bay's areas "Bellingham Bay Anchorages"; the largest scale's drawing is kept. The name drops the river or bay it is prefixed with ("Columbia River, Rice Island Anchorage" is labelled "Rice Island Anchorage"). Unnamed areas, and those the charts class as for small craft or seaplanes, are left out: they are where boats anchor, not ships. A piece under 5,000 m² is a sliver where two cells overlap, and is dropped.
- **In Canadian waters, the commercial anchorages list,** each berth drawn as a circle of its swing radius, which is the water a ship anchored there can sweep, and the circles of one anchorage joined, so that the outline reads as one anchorage, as a chart's area does. Three berths with no radius in the list (Royal Roads's, Qlawdzeet and Kitimat) are drawn at a quarter of a nautical mile, 463 m, the radius most of the list's berths have, and marked `estimated`. From zoom 13 each berth's letter or number is written at its centre, "C" in Cowichan Bay, since that is how a ship's place is given.
- **Hidden until switched on, and then plain to see** (Peter): the style sets the layers, listed as `ANCHORAGE_LAYERS`, to `visibility: none`, as it does the water regions ([027](027-every-water-name-has-a-region-and-the-regions-cover-the-water.md)), and SalishSea.io offers them among its reference layers, off by default. A person who switches them on is looking for them, so they are tinted at 12% and outlined at 60%, the strongest of three strengths drawn side by side. A dotted outline alone disappeared against the depth bands at zoom 10, and a faint tint (6%, outlined at 30%) suited a layer always on, which this isn't.
- **The names give way** to depth labels and water names, as the lanes' do, so that sightings and the names people place them by stay clearest.

**The anchorages share the lanes' archive, `routes`,** as the layers `anchorages`, `anchorage_names` and `anchorage_berths`, so they are left out of the image tiles with the lanes ([019](019-shipping-lanes-are-drawn-from-the-charts.md)): the image tiles' style is unchanged, and no tile is drawn again. They are fetched into a folder of their own, named for the date (the Makefile's `ANCHORAGES_DATE`), so the lanes aren't fetched again for them, nor they for the lanes.

## Rejected

- **MarineCadastre's regulated anchorages for the US side.** They are the charts' anchorages less Orchard Point's current name, plus two areas that aren't anchorages; the charts are already a source, and keep the US side from one.
- **Canada's chart outlines in place of the list, or with it.** The server was unreachable; and since they give no radius, the list would still be needed for the swing circles. If the server returns, adding the outlines is a later change: the harbour and small-boat anchorages they would add matter less for whales.
- **Each berth's circle drawn alone.** Where circles don't touch they are still drawn apart, but one outline per anchorage, with the berths' letters from zoom 13, keeps English Bay readable at zoom 11.
- **OpenSeaMap's tags in OpenStreetMap.** Mostly copies of the Port of Vancouver's list, under the ODbL, as with the lanes.
- **Berths and terminals.** The sources are weaker: the US Army Corps of Engineers' docks list has nothing newer than 2015, the US charts hold almost none, and British Columbia's Ports and Terminals are points without berths. Left for a decision of their own.

## Known problems

- ENC Direct and DFO's catalogue serve the current data only; a build without the fetched folder fetches the anchorages as they are that day, under the old date's name, as with the lanes.
- An anchorage's name is placed at one point inside its outline; where Canada's circles are apart, as Captain's Pass's two are, it names one of them.
- Where a name or a berth's letter collides with a depth label, a point's name or a water's name, it gives way, so some are missing at some zooms (Smith Cove's at zoom 12, next to Magnolia's piers).
- Port Angeles, where ships often anchor in the harbour, has no regulated anchorage, so nothing is drawn there.
