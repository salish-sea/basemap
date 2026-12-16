# /// script
# requires-python = ">=3.12"
# dependencies = ["shapely>=2"]
# ///
"""Kelp and eelgrass beds, from surveys in Washington and British Columbia (decisions/033).

  habitat.py fetch DIR
      downloads, over the coast region: the Kelp Forest Monitoring Alliance of Washington's
      kelp beds in their most recent survey, and Washington DNR's eelgrass monitoring areas,
      from their ArcGIS services; British Columbia's kelp beds (CRIMS), from its WFS; and
      Fisheries and Oceans Canada's eelgrass dataset (NETForce), the zipped geodatabases for
      the Pacific, which the Makefile turns into one GeoJSON file each layer, DIR/netforce-*.geojson;
  habitat.py build DIR habitat.geojsons --bbox=W,S,E,N
      writes them as one GeoJSON feature a line, for tippecanoe, in two layers, `kelp` and
      `eelgrass`, each feature with its `source` and, where the source gives it, its `year`.

Washington's eelgrass areas are DNR's monitoring sites where eelgrass was recorded, not
outlines of beds: DNR says they "should not be interpreted as areas of continuous eelgrass
beds". Each carries `bed: false`, so a page can say so; an outline of a bed carries `bed: true`.
Of NETForce's features, only those it records eelgrass as present in are kept; its surveys from
the air are lines along the shore, with no `bed`.
"""

import argparse
import glob
import json
import re
import urllib.parse
import urllib.request

from shapely.geometry import box, mapping, shape
from shapely.ops import unary_union

# The coast region (Makefile), which every region's box lies within.
COAST = (-136.0, 36.0, -120.0, 54.8)
AGOL = "https://services.arcgis.com/4x406oNViizbGo13/arcgis/rest/services"
# Washington's layers: the file each is kept in, and its ArcGIS layer.
WASHINGTON = {
    # The beds in the most recent year surveyed; the layer's name gives the year.
    "kelpforestswa": f"{AGOL}/KelpForestsWA_Floating_Kelp_Indicator_Dataset/FeatureServer/2",
    # The Submerged Vegetation Monitoring Program's generalised eelgrass areas.
    "svmp": "https://gis.dnr.wa.gov/site3/rest/services/Aquatics/Puget_Sound_Seagrass_Monitoring/MapServer/6",
}
CRIMS = "pub:WHSE_WILDLIFE_MANAGEMENT.CRIMS_KELP_BEDS"
WFS = "https://openmaps.gov.bc.ca/geo/pub/ows"
NETFORCE = ("https://api-proxy.edh-cde.dfo-mpo.gc.ca/catalogue/records/a733fb88-ddaf-47f8-95bb-e107630e8e62/attachments/"
            "National_Eelgrass_Dataset_Canada_NETForce_{}")
# NETForce's Pacific files, and each one's name as published.
NETFORCE_FILES = {"strait_georgia": "Strait_Georgia.zip", "southern_shelf": "Southern_Shelf.gdb.zip",
                  "northern_shelf": "Northern_Shelf.gdb.zip"}


def get(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=180) as response:
        return json.load(response)


def arcgis(url: str) -> dict:
    """A layer's features over the coast, page by page, with the layer's name."""
    west, south, east, north = COAST
    envelope = json.dumps({"xmin": west, "ymin": south, "xmax": east, "ymax": north, "spatialReference": {"wkid": 4326}})
    features = []
    while True:
        query = urllib.parse.urlencode({
            "where": "1=1", "geometry": envelope, "geometryType": "esriGeometryEnvelope", "inSR": 4326,
            "spatialRel": "esriSpatialRelIntersects", "outFields": "*", "outSR": 4326,
            "resultOffset": len(features), "f": "geojson",
        })
        page = get(f"{url}/query?{query}")
        if "error" in page:
            raise SystemExit(f"{url}: {page['error']}")
        features += page["features"]
        # More to fetch: some ArcGIS servers say so under a GeoJSON answer's `properties`,
        # others at its top, so both are read, as scripts/routes.py does.
        if not page["features"] or not (page.get("properties") or {}).get("exceededTransferLimit", page.get("exceededTransferLimit")):
            break
    return {"type": "FeatureCollection", "name": get(f"{url}?f=json")["name"], "features": features}


def wfs(typename: str) -> dict:
    """A layer of British Columbia's WFS over the coast, 10,000 features a request."""
    west, south, east, north = COAST
    features = []
    while True:
        query = urllib.parse.urlencode({
            "service": "WFS", "version": "2.0.0", "request": "GetFeature", "typeNames": typename,
            "outputFormat": "application/json", "srsName": "EPSG:4326", "count": 10000, "startIndex": len(features),
            "sortBy": "OBJECTID", "bbox": f"{south},{west},{north},{east},urn:ogc:def:crs:EPSG::4326",
        })
        page = get(f"{WFS}?{query}")
        features += page["features"]
        if len(page["features"]) < 10000:
            break
    return {"type": "FeatureCollection", "features": features}


def fetch(out: str) -> None:
    for name, url in WASHINGTON.items():
        layer = arcgis(url)
        if not layer["features"]:
            raise SystemExit(f"{name}: no features over the coast")
        with open(f"{out}/{name}.geojson", "w", encoding="utf-8") as f:
            json.dump(layer, f)
        print(f"{name}: {len(layer['features'])} ({layer['name']})")
    crims = wfs(CRIMS)
    if not crims["features"]:
        raise SystemExit("crims: no features over the coast")
    with open(f"{out}/crims.geojson", "w", encoding="utf-8") as f:
        json.dump(crims, f)
    print(f"crims: {len(crims['features'])}")
    for name, file in NETFORCE_FILES.items():
        with urllib.request.urlopen(NETFORCE.format(file), timeout=300) as response, open(f"{out}/netforce-{name}.zip", "wb") as f:
            f.write(response.read())


# Shapes are simplified to about 2 m, which a tile at zoom 12, the archive's deepest, can't
# show, and coordinates are kept to about 10 cm: the Hakai Institute's eelgrass beds, mapped
# from drones, are otherwise most of a quarter of a gigabyte.
SIMPLIFY = 2e-5


def rounded(coordinates):
    if isinstance(coordinates[0], (int, float)):
        return [round(coordinates[0], 6), round(coordinates[1], 6)]
    return [rounded(c) for c in coordinates]


# CRIMS names a bed's kelp in two ways, by common name and by genus.
SPECIES = {"bull kelp": "bull kelp", "nereocystis": "bull kelp", "giant kelp": "giant kelp", "macrocystis": "giant kelp",
           "mixed": "mixed"}


def year(value) -> int | None:
    match = re.search(r"\b(19|20)\d\d\b", str(value or ""))
    return int(match.group(0)) if match else None


def features(path: str):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def build(src: str, out: str, bbox: tuple[float, float, float, float]) -> None:
    region = box(*bbox)
    counts: dict[str, int] = {}
    with open(out, "w", encoding="utf-8") as f:
        def write(layer: str, properties: dict, geometry: dict) -> None:
            g = shape(geometry)
            polygonal = g.geom_type in ("Polygon", "MultiPolygon")
            # Polygons drawn by hand are sometimes invalid; a line needs no repair.
            g = (g.buffer(0) if polygonal else g).intersection(region).simplify(SIMPLIFY)
            # The region's edge can leave a polygon with stray lines or points beside its area,
            # in a collection; only the parts of the shape's own kind are kept.
            kind = ("Polygon", "MultiPolygon") if polygonal else ("LineString", "MultiLineString")
            parts = [p for p in getattr(g, "geoms", [g]) if p.geom_type in kind and not p.is_empty]
            if not parts:
                return
            g = parts[0] if len(parts) == 1 else unary_union(parts)
            source = properties["source"]
            counts[source] = counts.get(source, 0) + 1
            geometry = mapping(g)
            geometry = {"type": geometry["type"], "coordinates": rounded(geometry["coordinates"])}
            f.write(json.dumps({"type": "Feature", "properties": {k: v for k, v in properties.items() if v is not None},
                                "geometry": geometry, "tippecanoe": {"layer": layer}}, ensure_ascii=False) + "\n")

        kelpforests = features(f"{src}/kelpforestswa.geojson")
        surveyed = year(kelpforests["name"])
        for feature in kelpforests["features"]:
            write("kelp", {"source": "kelpforestswa", "year": surveyed, "bed": True}, feature["geometry"])
        for feature in features(f"{src}/crims.geojson")["features"]:
            species = SPECIES.get((feature["properties"].get("SPECIES") or "").strip().lower())
            write("kelp", {"source": "crims", "species": species, "bed": True}, feature["geometry"])
        for feature in features(f"{src}/svmp.geojson")["features"]:
            write("eelgrass", {"source": "svmp", "bed": False}, feature["geometry"])
        for path in sorted(glob.glob(f"{src}/netforce-*.geojson")):
            for feature in features(path)["features"]:
                p = feature["properties"]
                if p.get("Eelgrass_Observation") != "Presence" or not feature["geometry"]:
                    continue
                # Its surveys from the air are lines along the shore, not beds' outlines.
                bed = True if feature["geometry"]["type"].endswith("Polygon") else None
                write("eelgrass", {"source": "netforce", "year": year(p.get("Year")), "surveyor": p.get("Institution_Code"),
                                   "bed": bed}, feature["geometry"])
    print(f"{out}: " + ", ".join(f"{n} from {s}" for s, n in counts.items()))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="step", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("dir")
    b = sub.add_parser("build")
    b.add_argument("dir")
    b.add_argument("out")
    b.add_argument("--bbox", required=True)
    args = parser.parse_args()
    if args.step == "fetch":
        fetch(args.dir)
    else:
        build(args.dir, args.out, tuple(float(x) for x in args.bbox.split(",")))


if __name__ == "__main__":
    main()
