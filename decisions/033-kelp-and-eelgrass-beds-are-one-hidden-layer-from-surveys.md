# 033 — Kelp and eelgrass beds are drawn from each side's surveys, as one hidden layer

**Status:** accepted · **Decided:** 2026-12-16, by Peter · **Follows:** SalishSea.io's `salish-3zok.37` (kelp) and `salish-3zok.38` (eelgrass)

## Context

Kelp forests and eelgrass meadows are where herring spawn and young salmon feed, so they are part of the whales' food web, and kelp beds are landmarks that watchers name: "foraging along the kelp line off Lime Kiln". The map showed neither.

Every open source we could find was laid over the published basemap on one page, so its coverage could be seen and compared, on 2026-12-15 and 16:

- **Kelp in Washington:**
  - **The [Kelp Forest Monitoring Alliance of Washington State](https://services.arcgis.com/4x406oNViizbGo13/arcgis/rest/services/KelpForestsWA_Floating_Kelp_Indicator_Dataset/FeatureServer) (KelpForestsWA).** It has floating kelp beds at its monitoring sites from south Puget Sound to the outer coast: 149 beds in the latest year surveyed (2024), and 159 in the largest extent ever recorded. The data comes from partners including the Samish Indian Nation, the Northwest Straits Commission and county marine resources committees, and Washington DNR.
  - **DNR's aerial survey** of the Strait of Juan de Fuca and the outer coast, flown every year since 1989.
  - **DNR's line segments along the shore** where kelp was present, from surveys between 1995 and 2024.
  - **ShoreZone**, which records kelp along every stretch of shore, from surveys flown between 1994 and 2000.
- **Kelp in British Columbia:**
  - **[CRIMS kelp beds](https://catalogue.data.gov.bc.ca/dataset/kelp-beds-coastal-resource-information-management-system-crims)**, under the Open Government Licence – British Columbia. They are bed outlines with the kelp species, 39,000 on the coast. They were compiled from surveys since 1979 and carry no dates, and the province plans no updates. The Gulf Islands are covered, but there are few beds east of Haro Strait.
  - **ShoreZone's kelp lines**, which cover the whole shore.
  - **The Hakai Institute's Landsat series**, which is open (CC BY 4.0) but sits behind an access form.
- **Eelgrass in Washington:**
  - **DNR's [Submerged Vegetation Monitoring Program](https://gis.dnr.wa.gov/site3/rest/services/Aquatics/Puget_Sound_Seagrass_Monitoring/MapServer/6)**: 688 generalised areas where eelgrass was recorded at a monitoring site, between 2000 and 2020. DNR warns that they "should not be interpreted as areas of continuous eelgrass beds".
  - **ShoreZone's eelgrass lines**, from 1994 to 2000.
- **Eelgrass in British Columbia:**
  - **Fisheries and Oceans Canada's [National Eelgrass Dataset](https://open.canada.ca/data/en/dataset/a733fb88-ddaf-47f8-95bb-e107630e8e62) (NETForce)**, under the Open Government Licence – Canada, last updated in March 2026. It holds bed outlines surveyed by Moran Coastal and Ocean Resources (CORI) in 2014–2021, by the Mayne Island Conservancy in 2009–2024 and, on the Central Coast, by the Hakai Institute. It also has lines along the shore where CORI's aerial video saw eelgrass, from Howe Sound to the north coast. Its records name each surveyor's contact by email address.
  - **ShoreZone's eelgrass lines.**
  - **CRIMS eelgrass**, mostly from 1998.

## Decision

**Kelp and eelgrass are in one archive, `habitat`, which the style draws hidden. A site shows the layers together as one layer to switch on: SalishSea.io calls it "Habitat" and leaves it off by default** (Peter). The data is fetched and built by [scripts/habitat.py](../scripts/habitat.py) and drawn by `habitatLayers` in [style/style.ts](../style/style.ts):

- **The sources are each side's best outlines of beds:**
  - Kelp: KelpForestsWA's beds in its latest year, and CRIMS's beds.
  - Eelgrass: NETForce's surveyed beds and its lines from aerial video, and DNR's monitoring areas.
- **Washington's eelgrass is marked as not a bed.** Each of DNR's areas carries `bed: false`, and is tinted at 30% with no outline. NETForce's beds are tinted at 45% and outlined, so a reader can see that the evidence is weaker. A hedge should look quieter than a plain mark.
- **Kelp is brown and eelgrass olive green,** from zoom 9, above the depth contours and under the shipping lanes, the anchorages and every label. Neither is close to SalishSea.io's sighting colours: kelp is at least 36 apart from the nearest (CIE76 ΔE), its orange, and eelgrass at least 44. Kelp is drawn at 45% and outlined. Eelgrass seen from the air is a line 2–4 px wide.
- **Each feature carries its `source`.** Where the source gives them, it also carries its `year`, the kelp `species` (bull kelp, giant kelp or mixed, which CRIMS spells two ways) and NETForce's `surveyor`. The surveyors' email addresses are not copied.
- **Crediting is enough** (Peter). KelpForestsWA and DNR publish under a disclaimer with no licence, so the map credits them by name, as it credits WDFW's salmon data ([020](020-each-river-mouth-is-labelled-with-its-salmon-runs.md)). The style's credit for the archive shows only while its layers do.
- **The shapes are simplified to about 2 m,** which a tile at zoom 12, the archive's deepest, can't show. Without that, the Hakai Institute's drone-mapped beds alone are a quarter of a gigabyte of GeoJSON. The archive is 0.7 MB for the window region and 6.9 MB for the coast.

**The archive is new rather than added to another one,** so that a change to kelp or eelgrass never draws the image tiles again, which leave it out as they leave out the water regions ([027](027-every-water-name-has-a-region-and-the-regions-cover-the-water.md)), and so that the lanes' archive keeps only public-domain and Canadian government data.

## Rejected

- **ShoreZone on both sides,** the only source that covers the whole shore by one method. It is 25 to 30 years old, and it is lines along the shore, not beds, so mixing it with the outlines would confuse the layer. It could fill gaps in a later decision.
- **KelpForestsWA's largest extent ever recorded.** It shows where kelp has been, not where it is.
- **DNR's aerial survey of the Strait of Juan de Fuca.** It is one shape for the whole Strait and the outer coast, while KelpForestsWA's beds already reach the Strait's monitoring sites.
- **CRIMS eelgrass.** It is mostly from 1998, and NETForce's surveys are newer where both exist.
- **Two layers, kelp and eelgrass, each switched on alone** (Peter). A watcher wants to see the shallow habitat at once, not choose between plants.

## Known problems

- **Puget Sound's kelp is only at KelpForestsWA's monitoring sites.** The rest of the shore shows none, whether or not kelp grows there.
- **Washington's eelgrass is sampled areas, not beds.** They are often bands along the whole shore of a site.
- **British Columbia's kelp outlines are old and undated,** and some beds will have gone or moved.
- **NETForce's surveyed beds are mostly in the Gulf Islands.** Elsewhere in the Strait of Georgia there are only the aerial video's lines.
- **The sources serve only the current data.** A build without the fetched folder fetches them as they are that day, under the old date's name (`HABITAT_DATE`), as with the lanes.
