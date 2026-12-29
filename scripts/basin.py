# /// script
# requires-python = ">=3.12"
# dependencies = ["shapely>=2", "pyproj>=3"]
# ///
"""The outline of the Salish Sea and the land that drains to it, as one polygon (decisions/036).

  basin.py fetch DIR
  basin.py build DIR OUT.json

`fetch` downloads the watersheds once into DIR: the USGS Watershed Boundary Dataset's 8-digit
units of Puget Sound and the straits, and British Columbia's Freshwater Atlas.

`build` joins them. Three things need more than joining:

- **Two of the atlas's groups lie across the edge,** and are cut at a headland (HEADLANDS): the
  atlas numbers the streams along a coast in order, so what drains to the coast before the
  headland is kept.
- **The atlas holds land, not sea.** A polygon laid over the sea joins the two shores (`sea_ring`).
  Its edge matters only at the three lines across open water; elsewhere it runs through land that
  is in the basin anyway, and the build fails if it comes to the surface.
- **The US units run out into the ocean** and over part of Vancouver Island, and are trimmed.

The build fails if the outline isn't one valid polygon or a place in PLACES is on the wrong side.
"""

import argparse
import json
import os
import sys
import time
import urllib.parse
import urllib.request

import shapely
from pyproj import Transformer
from shapely.geometry import LineString, Point, Polygon, shape
from shapely.geometry.polygon import orient
from shapely.ops import nearest_points, unary_union

WBD = "https://hydro.nationalmap.gov/arcgis/rest/services/wbd/MapServer/4/query"
WFS = "https://openmaps.gov.bc.ca/geo/pub/ows"
FWA = "WHSE_BASEMAPPING.FWA_"

# Puget Sound, Hood Canal, and what drains to the straits from the US side.
US_REGION, US_UNITS = "1711", 21
# The atlas's groups that lie wholly in the basin. The Fraser is followed only to the top of the
# Fraser Canyon, near Lytton: its whole watershed reaches the Rockies.
GROUPS = {
    "HOMA": "Homathko River", "TOBA": "Toba Inlet", "JERV": "Jervis Inlet", "SQAM": "Squamish",
    "LILL": "Lillooet", "HARR": "Harrison River", "FRCN": "Fraser Canyon", "LFRA": "Lower Fraser",
    "CHWK": "Chilliwack River", "SKGT": "Skagit River", "VICT": "Victoria", "COWN": "Cowichan",
    "PARK": "Parksville", "COMX": "Comox", "CAMB": "Campbell River",
}
# Its neighbour to the north-west, read only for where the two groups' shared edge meets the sea.
KNIGHT = "KNIG"

CARMANAH, CHATHAM = (-124.7508, 48.6117), (-125.445, 50.333)
# The two groups that lie across the edge: the headland each is cut at, and the last code before
# it. A stream's code starts with its coast's (930 is Vancouver Island's south-west coast, 920 its
# east), then how far along that coast it meets the sea.
HEADLANDS = {
    "SANJ": (CARMANAH, "930", "068138"),  # past it, the Cheewhat and the Nitinat meet the open Pacific
    "SALM": (CHATHAM, "920", "674440"),  # past it, Johnstone Strait
}

# The mouth of the Strait of Juan de Fuca (Peter, 2026-12-28), from the divide on Cape Flattery
# round the outside of Tatoosh Island, so that the island, its sea lion rocks and the cape's
# viewpoint are inside, then across to just west of Carmanah Point's light and the haul-out "Rock W
# of Carmanah Point", and ashore.
MOUTH = [(-124.706, 48.3825), (-124.711, 48.3795), (-124.7255, 48.3795), (-124.741, 48.382), (-124.753, 48.3865),
         (-124.753, 48.3975), (-124.777, 48.616), (-124.7655, 48.6255)]
# Points inside Sonora Island and on the mainland north of it, which carry the northern line.
SONORA, MAINLAND = (-125.28, 50.38), (-125.2, 50.55)

# Known places and the side each is on: far ones, which catch a missing watershed, and near ones,
# which catch a line that has moved.
PLACES = {
    True: {
        "Olympia": (-122.90, 47.045), "Seattle": (-122.33, 47.60), "Neah Bay": (-124.625, 48.368),
        "Port Renfrew": (-124.42, 48.555), "Campbell River": (-125.245, 50.02), "Squamish": (-123.155, 49.70),
        "Hope": (-121.44, 49.38), "the head of Bute Inlet": (-124.87, 50.90), "Ross Lake": (-121.05, 48.85),
        "Tatoosh Island": (-124.7365, 48.3915), "Cape Flattery's viewpoint": (-124.7184, 48.3816),
        "Carmanah Point's light": CARMANAH, "Rock W of Carmanah Point": (-124.76033, 48.616),
        "Discovery Passage south of Chatham Point": (-125.42, 50.325), "Phillips Arm": (-125.375, 50.52),
    },
    False: {
        "Tofino": (-125.905, 49.153), "Port Alberni": (-124.805, 49.234), "the Nitinat's valley": (-124.61, 48.886),
        "the Salmon River's valley": (-125.873, 50.142), "Sayward": (-125.96, 50.38), "Lillooet": (-121.94, 50.686), "Forks": (-124.385, 47.95),
        "Aberdeen": (-123.815, 46.975), "Leavenworth": (-120.66, 47.596),
        "the ridge behind Makah Bay": (-124.66, 48.355), "Swiftsure Bank": (-125.0, 48.55),
        "the shore 4 km past Carmanah Point": (-124.80, 48.64), "Johnstone Strait": (-125.60, 50.37),
        "East Thurlow Island": (-125.44, 50.40),
    },
}

ABOUT = {
    "about": "The outline of the Salish Sea and the land that drains to it, with the Fraser only up to the top of its "
             "canyon: one polygon, closed across the mouth of the Strait of Juan de Fuca and at the south end of Johnstone Strait",
    "licence": "US watersheds in the public domain; British Columbia's under the Open Government Licence – British Columbia",
    "attribution": "USGS; Province of British Columbia",
}

# Web Mercator, whose metre is about 0.66 m on the ground here. The outline is simplified to about
# 200 m, and to about 20 m within about 4 km of where a line across the sea meets a shore: people
# watch from those headlands, and at 200 m the simplifying would decide which side they are on.
COARSE, FINE, NEAR = 300, 30, 6000
# Wide enough to close the hairline gaps between the two countries' data, about 100 m.
SEAM = 150


def get(url: str, query: dict) -> dict:
    for attempt in range(5):
        try:
            with urllib.request.urlopen(f"{url}?{urllib.parse.urlencode(query)}", timeout=180) as r:
                answer = json.load(r)
            # ArcGIS reports a failure in an ordinary response.
            if "error" not in answer:
                return answer
            problem = answer["error"]
        except (OSError, ValueError) as e:
            problem = e
        print(f"retry {url}: {problem}", file=sys.stderr)
        time.sleep(3 + 4 * attempt)
    raise SystemExit(f"{url}: {problem}")


def atlas(layer: str, **where: str) -> list:
    answer = get(WFS, {"service": "WFS", "version": "2.0.0", "request": "GetFeature", "typeNames": f"{FWA}{layer}",
                       "outputFormat": "application/json", "srsName": "EPSG:4326", **where})
    if answer.get("numberMatched") != len(answer["features"]):
        raise SystemExit(f"{layer}: {len(answer['features'])} of {answer.get('numberMatched')} features")
    return answer["features"]


def fetch(out: str) -> None:
    def write(name: str, features: list, expected: int | None = None) -> None:
        if not features or (expected and len(features) != expected):
            raise SystemExit(f"{name}: {len(features)} features, not {expected or 'any'}")
        with open(f"{out}/{name}.geojson", "w", encoding="utf-8") as f:
            json.dump({"type": "FeatureCollection", "features": features}, f)
        print(f"{name}: {len(features)}")

    # Simplified by the server to about 10 m.
    units = get(WBD, {"where": f"huc8 LIKE '{US_REGION}%'", "outFields": "name,huc8", "outSR": 4326,
                      "maxAllowableOffset": 0.0001, "geometryPrecision": 6, "f": "geojson"})
    write("us", units["features"], US_UNITS)
    codes = ",".join(f"'{c}'" for c in [*GROUPS, KNIGHT])
    write("groups", atlas("WATERSHED_GROUPS_POLY", CQL_FILTER=f"WATERSHED_GROUP_CODE IN ({codes})"), len(GROUPS) + 1)
    for group, ((x, y), _, _) in HEADLANDS.items():
        write(f"units-{group}", atlas("ASSESSMENT_WATERSHEDS_POLY", CQL_FILTER=f"WATERSHED_GROUP_CODE='{group}'"))
        # The atlas's smallest watersheds around the headland; this reference system puts latitude first.
        near = f"{y - .2},{x - .12},{y + .1},{x + .12},urn:ogc:def:crs:EPSG::4326"
        write(f"headland-{group}", atlas("WATERSHEDS_POLY", bbox=near,
                                         propertyName="WATERSHED_FEATURE_ID,FWA_WATERSHED_CODE,LOCAL_WATERSHED_CODE,GEOMETRY"))


def before(code: str, coast: str, last: str) -> bool:
    """Whether a stream's code meets this coast no farther along it than `last`."""
    at, along = code.split("-")[:2]
    return at == coast and along <= last


def cut_at_headland(units: list, small: list, headland, coast: str, last: str) -> list:
    """The parts of a group that drain to the coast before the headland. A river's units have its
    code. The strips of shore between rivers have only the coast's, and the strip at the headland
    is cut by the atlas's smallest watersheds, which say how far along each of them drains."""
    kept = []
    strips = 0
    for f in units:
        code, local = f["properties"]["FWA_WATERSHED_CODE"], f["properties"]["LOCAL_WATERSHED_CODE"]
        g = shape(f["geometry"])
        if code.split("-")[1] != "000000":
            if before(code, coast, last):
                kept.append(g)
        elif g.distance(Point(headland)) < 0.001:
            strips += 1
            pieces = [p for s in small if before(s["properties"]["LOCAL_WATERSHED_CODE"], coast, last)
                      and g.contains((p := shape(s["geometry"])).representative_point())]
            if not pieces:
                raise SystemExit(f"no small watersheds before {headland}")
            kept += pieces
        elif before(local, coast, last):
            kept.append(g)
    if strips != 1:
        raise SystemExit(f"{strips} strips of shore at {headland}, not one")
    return kept


def part_at(group, at):
    return next(p for p in shapely.get_parts(group) if p.contains(Point(at)))


def project(g, source: int, target: int):
    t = Transformer.from_crs(source, target, always_xy=True)
    return shapely.transform(g, lambda c: shapely.get_coordinates(shapely.points(*t.transform(c[:, 0], c[:, 1]))))


def outline(src: str):
    def load(name: str) -> list:
        return json.load(open(f"{src}/{name}.geojson", encoding="utf-8"))["features"]

    groups = {f["properties"]["WATERSHED_GROUP_CODE"]: shapely.force_2d(shape(f["geometry"])) for f in load("groups")}
    straddling = {g: load(f"units-{g}") for g in HEADLANDS}
    canada = [groups[c] for c in GROUPS]
    for g, (headland, coast, last) in HEADLANDS.items():
        canada += cut_at_headland(straddling[g], load(f"headland-{g}"), headland, coast, last)

    # The northern line, south of Johnstone Strait: Chatham Point to the nearest of Sonora Island,
    # through the island, and from its north-west corner to the mainland west of Phillips Arm, both
    # of whose shores are the Toba group's.
    sonora, toba = part_at(groups["COMX"], SONORA), part_at(groups["TOBA"], MAINLAND)
    sonora_sw = nearest_points(sonora, Point(CHATHAM))[0].coords[0]
    sonora_nw = max(sonora.exterior.coords, key=lambda c: c[1] * 1.57 - c[0])
    ashore = min(map(tuple, shapely.get_coordinates(toba.intersection(groups[KNIGHT]))), key=lambda c: c[1])
    north = [CHATHAM, sonora_sw, SONORA, sonora_nw, ashore]

    # Up Vancouver Island, then from the northern line round the mainland and Puget Sound, and out
    # along the US shore, where it keeps to the water, which the US units hold.
    island = [(-124.5, 48.65), (-124.0, 48.8), (-124.4, 49.2), (-125.0, 49.55), (-125.35, 49.95), (-125.43, 50.2)]
    mainland = [(-125.405, 50.525), (-125.37, 50.57), (-125.2, 50.57), (-125.1, 50.6), (-125.05, 51.0), (-124.6, 51.0),
                (-123.9, 50.6), (-123.6, 50.3), (-123.0, 49.8), (-122.5, 49.3), (-122.3, 49.0), (-122.1, 48.5),
                (-121.9, 47.9), (-122.1, 47.2), (-122.6, 47.0), (-122.9, 47.06), (-123.05, 47.15), (-123.15, 47.4), (-123.0, 47.8),
                (-123.2, 48.16), (-124.0, 48.18), (-124.3, 48.28), (-124.62, 48.39), (-124.70, 48.395)]
    sea = Polygon([*MOUTH, *island, *north, *mainland])

    # The US units less Vancouver Island, whose watersheds are the atlas's to say, and less the
    # ocean outside the mouth.
    ocean = Polygon([*MOUTH, (-124.7, 48.75), (-125.5, 48.75), (-125.5, 48.2), (MOUTH[0][0], 48.2)])
    vancouver_island = unary_union([shape(f["geometry"]) for f in straddling["SANJ"]])
    us = unary_union([shapely.make_valid(shape(f["geometry"])) for f in load("us")]).difference(vancouver_island)

    whole = unary_union([unary_union([us, sea]).difference(ocean), *map(shapely.make_valid, canada)])
    whole = project(whole, 4326, 3857).buffer(SEAM).buffer(-SEAM)
    pieces = sorted(shapely.get_parts(whole), key=lambda p: -p.area)
    if len(pieces) > 1 and pieces[1].area > 1e6:
        raise SystemExit(f"the basin is in pieces: the second is {pieces[1].area / 1e6:.1f} km² in Web Mercator")
    full = Polygon(pieces[0].exterior)

    # Where the sea polygon's edge should be buried, it must not have become the outline.
    ends = [MOUTH[2], MOUTH[-1], CHATHAM, sonora_sw, sonora_nw, ashore]
    lines = shapely.union_all([LineString([MOUTH[-1], *island, CHATHAM]), LineString([ashore, *mainland, MOUTH[0]])])
    around = unary_union([project(Point(p), 4326, 3857).buffer(NEAR) for p in ends])
    surfaced = full.exterior.intersection(project(lines, 4326, 3857).buffer(20)).difference(around)
    if not surfaced.is_empty:
        x, y = project(surfaced.representative_point(), 3857, 4326).coords[0]
        raise SystemExit(f"the polygon laid over the sea makes {surfaced.length:.0f} m of the outline, near {x:.3f}, {y:.3f}")

    simple = unary_union([full.simplify(COARSE).difference(around), full.simplify(FINE).intersection(around)])
    simple = Polygon(max(shapely.get_parts(simple.buffer(1).buffer(-1)), key=lambda p: p.area).exterior).simplify(5)
    return shapely.set_precision(project(simple, 3857, 4326), 1e-4)


def build(src: str, out: str) -> None:
    basin = outline(src)
    if basin.geom_type != "Polygon" or not basin.is_valid or basin.interiors:
        raise SystemExit(f"the outline is a {basin.geom_type}, not one polygon without holes")
    wrong = [f"{name} should be {'inside' if inside else 'outside'}"
             for inside, places in PLACES.items() for name, at in places.items() if basin.contains(Point(at)) != inside]
    if wrong:
        raise SystemExit("; ".join(wrong))
    ring = [[round(x, 4), round(y, 4)] for x, y in orient(basin).exterior.coords]
    feature = {"type": "Feature", "properties": {"name": "Salish Sea"}, "geometry": {"type": "Polygon", "coordinates": [ring]}}
    with open(out + ".new", "w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", **ABOUT, "features": [feature]}, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(out + ".new", out)
    # BC Albers, an equal-area projection.
    print(f"{out}: {len(ring)} points, {project(basin, 4326, 3005).area / 1e6:,.0f} km²")


def main() -> None:
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("fetch").add_argument("dir")
    b = commands.add_parser("build")
    b.add_argument("dir")
    b.add_argument("out")
    args = parser.parse_args()
    if args.command == "fetch":
        fetch(args.dir)
    else:
        build(args.dir, args.out)


if __name__ == "__main__":
    main()
