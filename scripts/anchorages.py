# /// script
# requires-python = ">=3.12"
# dependencies = ["shapely>=2"]
# ///
"""Where tankers and cargo ships anchor, from the two countries' charts and lists (decisions/032).

  anchorages.py fetch DIR
      downloads the charts' anchorage areas over the coast region from NOAA's ENC Direct
      (US waters, public domain), at every scale the charts are drawn at, one GeoJSON
      file each, and Fisheries and Oceans Canada's list of active commercial anchorages
      (Open Government Licence – Canada) as the zipped geodatabase it is published as;
      the Makefile turns that into DIR/dfo.geojson;
  anchorages.py build DIR anchorages.geojsons --bbox=W,S,E,N
      writes them as one GeoJSON feature a line, for tippecanoe: each anchorage's area, and
      a point for its name; and for Canada's, a point for each numbered berth in it.

NOAA's charts draw each regulated anchorage as an area, often once at each scale and in
more than one chart cell. The copies are matched by where they lie, not by name, since one
chart names two neighbouring areas alike; the largest scale's drawing is kept. Areas the
charts leave unnamed are left out: they are the small-boat anchorages in harbours, not
where ships anchor.

Canada's list gives a point for each berth, with the radius a ship at anchor there can
swing through. Each berth is drawn as a circle of that radius, and the circles of one
anchorage are joined into one area, so that Cowichan Bay's six berths read as one
anchorage, as a chart's area does. A berth the list gives no radius is drawn at a quarter
of a nautical mile, the radius most of the list's berths have.
"""

import argparse
import json
import math
import re
import urllib.parse
import urllib.request

from shapely.geometry import Point, Polygon, box, mapping, shape
from shapely.ops import unary_union

# The coast region (Makefile), which every region's box lies within.
COAST = (-136.0, 36.0, -120.0, 54.8)
NOAA = "https://encdirect.noaa.gov/arcgis/rest/services/encdirect"
# Each scale band's service and the number of its anchorage-area layer.
BANDS = {"general": 94, "coastal": 132, "approach": 191, "harbour": 186, "berthing": 87}
DFO = ("https://api-proxy.edh-cde.dfo-mpo.gc.ca/catalogue/records/2ccbf2d7-0b1c-4ee5-8d8f-43acc16ef1e1"
       "/attachments/Pacific_Canada_Anchorages.gdb.zip")
# Kinds of anchorage (S-57's CATACH) that small boats and seaplanes use, not ships.
SMALL = ("small craft", "seaplane")
# A quarter of a nautical mile, in metres: the swing radius most of Canada's berths have,
# used for those the list gives none.
QUARTER_MILE = 463.3
# Two drawings are of the same area when they share this much of the smaller one.
SAME = 0.5
# The gap between two cells' pieces of one area that is closed, in degrees: about a metre.
SEAM = 1e-5
# A piece smaller than this, in square metres, is a sliver where two cells overlap, not an
# anchorage: a ship swinging at anchor sweeps a hundred times as much.
SLIVER = 5000
# The zooms the names appear from in the tiles: each anchorage's, then each of Canada's
# berths', at the archive's last zoom, from which the map draws them closer in.
NAME_ZOOM = 11
BERTH_ZOOM = 12


def fetch(out: str) -> None:
    west, south, east, north = COAST
    envelope = json.dumps({"xmin": west, "ymin": south, "xmax": east, "ymax": north, "spatialReference": {"wkid": 4326}})
    for band, layer in BANDS.items():
        features, offset = [], 0
        while True:
            query = urllib.parse.urlencode({
                "geometry": envelope, "geometryType": "esriGeometryEnvelope", "inSR": 4326,
                "spatialRel": "esriSpatialRelIntersects", "outFields": "OBJNAM,CATACH,DSNM", "outSR": 4326,
                "resultOffset": offset, "f": "geojson",
            })
            with urllib.request.urlopen(f"{NOAA}/enc_{band}/MapServer/{layer}/query?{query}", timeout=120) as response:
                page = json.load(response)
            if "error" in page:
                raise SystemExit(f"{band}: {page['error']}")
            features += page["features"]
            # More to fetch: ENC Direct says so at the top of a GeoJSON answer, and some ArcGIS
            # servers under its `properties`, so both are read, as scripts/salmon.py does.
            if not (page.get("properties") or {}).get("exceededTransferLimit", page.get("exceededTransferLimit")):
                break
            offset = len(features)
        with open(f"{out}/noaa_{band}.geojson", "w", encoding="utf-8") as f:
            json.dump({"type": "FeatureCollection", "features": features}, f)
        print(f"noaa_{band}: {len(features)}")
    with urllib.request.urlopen(DFO, timeout=120) as response, open(f"{out}/dfo.gdb.zip", "wb") as f:
        f.write(response.read())


def metres_per_degree(lat: float) -> tuple[float, float]:
    return 111320 * math.cos(math.radians(lat)), 110540


def label(name: str) -> str:
    """The part of a chart's name that names the anchorage: "Columbia River, Rice Island
    Anchorage" is labelled "Rice Island Anchorage"; spaces as the rest of the chart's."""
    name = re.sub(r"\s+", " ", re.sub(r"(\w)\(", r"\1 (", name)).strip()
    parts = [p for p in name.split(", ") if "anchorage" in p.lower()]
    return parts[0] if parts else name


def noaa(src: str, region) -> list[dict]:
    """The US charts' named anchorages within `region`, one each, at the largest scale drawn."""
    pieces: dict[tuple[int, str, str], list] = {}
    for scale, band in enumerate(BANDS):
        with open(f"{src}/noaa_{band}.geojson", encoding="utf-8") as f:
            for feature in json.load(f)["features"]:
                p, g = feature["properties"], feature["geometry"]
                kind = (p.get("CATACH") or "").strip()
                if not g or any(word in kind for word in SMALL):
                    continue
                # Clipped to the region only at the end, so that an anchorage the region's edge
                # cuts small isn't taken for a sliver.
                geometry = shape(g).buffer(0)
                if geometry.is_empty or geometry.area == 0 or not geometry.intersects(region):
                    continue
                pieces.setdefault((scale, (p.get("OBJNAM") or "").strip(), kind), []).append(geometry)
    # Pieces of one area that the charts cut at their cells' edges, joined, as the lanes' are;
    # a hair's breadth either way closes the seams between cells.
    drawings = []  # (band's scale, name, kind, geometry)
    for (scale, name, kind), geometries in pieces.items():
        union = unary_union([g.buffer(SEAM) for g in geometries]).buffer(-SEAM)
        for polygon in getattr(union, "geoms", [union]):
            mx, my = metres_per_degree(polygon.centroid.y) if not polygon.is_empty else (0, 0)
            if polygon.area * mx * my >= SLIVER:
                drawings.append((scale, name, kind, polygon))
    # Group the drawings of one area, across cells and scales.
    groups: list[list[tuple]] = []
    for drawing in sorted(drawings, key=lambda d: -d[0]):
        for group in groups:
            if any(same(drawing[3], other[3]) for other in group):
                group.append(drawing)
                break
        else:
            groups.append([drawing])
    # A name the charts give more than one area ("Bellingham Bay Anchorages", for two) is
    # used only when no drawing of the area has a name of its own.
    shared = {name for name in {d[1] for d in drawings if d[1]}
              if sum(any(d[1] == name for d in group) for group in groups) > 1}
    out = []
    for group in groups:
        names = [d[1] for d in group if d[1]]
        own = [n for n in names if n not in shared]
        if not names:
            continue
        name = label((own or names)[0])
        largest = max(d[0] for d in group)
        geometry = unary_union([d[3] for d in group if d[0] == largest]).intersection(region)
        if geometry.is_empty:
            continue
        said = " ".join([d[2] for d in group] + names).lower()
        kind = "explosives" if "explosive" in said else "emergency" if "emergency" in said else "general"
        out.append({"name": name, "kind": kind, "source": "noaa", "geometry": geometry})
    return out


def same(a, b) -> bool:
    return a.intersects(b) and a.intersection(b).area >= SAME * min(a.area, b.area)


def circle(lon: float, lat: float, radius: float) -> Polygon:
    """A circle of `radius` metres around a point, in degrees."""
    mx, my = metres_per_degree(lat)
    steps = 64
    return Polygon([(lon + radius * math.cos(2 * math.pi * i / steps) / mx, lat + radius * math.sin(2 * math.pi * i / steps) / my)
                    for i in range(steps)])


def dfo(src: str, region) -> tuple[list[dict], list[dict]]:
    """Canada's commercial anchorages within `region`: each anchorage's berths' circles,
    joined, and each berth as a point with its designation."""
    with open(f"{src}/dfo.geojson", encoding="utf-8") as f:
        features = json.load(f)["features"]
    anchorages: dict[str, list] = {}
    berths = []
    for feature in features:
        p = feature["properties"]
        lon, lat = feature["geometry"]["coordinates"][:2]
        name = re.sub(r"\s+", " ", p["Anchorage_name"]).strip()
        # "Cowichan Bay Anchorage C" is berth C of Cowichan Bay Anchorage; "Kitimat Anchorage" has one.
        words = name.split(" ")
        numbered = len(words) > 1 and re.fullmatch(r"[0-9]+[a-z]?|[A-Z]", words[-1]) is not None
        anchorage = " ".join(words[:-1]) if numbered else name
        if "anchorage" not in anchorage.lower():
            anchorage += " Anchorage"
        try:
            radius, estimated = float(p["Swing_Radius__m_"]), False
        except (TypeError, ValueError):
            radius, estimated = QUARTER_MILE, True
        # A berth whose circle reaches into the region is drawn, clipped to it; its letter only
        # if its centre is in the region too.
        swing = circle(lon, lat, radius)
        if not swing.intersects(region):
            continue
        anchorages.setdefault(anchorage, []).append(swing)
        if not region.contains(Point(lon, lat)):
            continue
        berths.append({"name": words[-1] if numbered else "", "anchorage": anchorage, "radius": round(radius),
                       "estimated": estimated, "depth": number(p.get("Depth__m_")), "length": number(p.get("LOA__m_")),
                       "geometry": Point(lon, lat)})
    areas = [{"name": name, "kind": "general", "source": "dfo", "geometry": unary_union(circles).intersection(region)}
             for name, circles in anchorages.items()]
    return areas, berths


def number(value) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def build(src: str, out: str, bbox: tuple[float, float, float, float]) -> None:
    region = box(*bbox)
    us = noaa(src, region)
    canada, berths = dfo(src, region)
    with open(out, "w", encoding="utf-8") as f:
        def write(layer: str, properties: dict, geometry, minzoom: int | None = None) -> None:
            tippecanoe = {"layer": layer} | ({"minzoom": minzoom} if minzoom else {})
            f.write(json.dumps({"type": "Feature", "properties": properties, "geometry": mapping(geometry),
                                "tippecanoe": tippecanoe}, ensure_ascii=False) + "\n")
        for area in us + canada:
            geometry = area.pop("geometry")
            write("anchorages", area, geometry)
            write("anchorage_names", {"name": area["name"]}, geometry.representative_point(), NAME_ZOOM)
        for berth in berths:
            geometry = berth.pop("geometry")
            write("anchorage_berths", {k: v for k, v in berth.items() if v is not None}, geometry, BERTH_ZOOM)
    print(f"{out}: {len(us)} anchorages from NOAA, {len(canada)} from Canada with {len(berths)} berths")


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
