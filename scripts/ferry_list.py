# /// script
# requires-python = ">=3.12"
# dependencies = ["shapely>=2", "pyproj>=3.6"]
# ///
"""Writes the Salish Sea's ferry routes as a list, for reading reports that place whales by a
ferry lane ("in the Mukilteo/Clinton ferry lanes"): where each route runs, and the landings at
its ends (decisions/018, amended 2026-12-03).

  ferry_list.py ferry_routes.geojsons places-osm.json places-ferries.json

The routes are the map's (scripts/ferries.py, decisions/005), every named route as
OpenStreetMap maps it, not the one line per channel drawn at low zooms. They reach the map
as pieces cut at tile edges, which meet within a metre or so; this joins them back up. Each
route is clipped to the area a search looks in. Its terminals are the two landings in the
OpenStreetMap list within ROUTE_REACH of it that lie furthest apart, named as that list names
them, or null where fewer are in reach; its ends are its points nearest them (ends()). Two routes of
one name whose ends lie together are one route, as where two operators each map one crossing.

The routes are OpenStreetMap's, so the list is under the ODbL, kept apart from the outlines
(places-outlines.json), which hold only government data.
"""

import argparse
import itertools
import json

import numpy as np
from pyproj import Transformer
from shapely import LineString, MultiLineString, Point, box, line_merge, snap, transform, unary_union
from shapely.geometry import mapping, shape
from shapely.ops import nearest_points

# Where a search looks (scripts/places.py, SEARCH_AREA).
SEARCH_AREA = (-126.0, 47.0, -122.0, 50.5)
# How far, in metres, a landing may be from a route's end and still be its terminal: as far
# as scripts/places.py lets a landing be from a route (ROUTE_REACH).
ROUTE_REACH = 1000
# Pieces of a route whose ends are this close, in degrees (about 2 m), are joined.
JOIN = 0.00002
# Two routes of one name whose ends are each this close, in metres, are one route.
SAME_ROUTE = 300
HEADER = {
    "about": "The Salish Sea's ferry routes, as OpenStreetMap maps them and the basemap draws them: each route's line, "
             "its name and network, its two ends, and the landings at them, named as the OpenStreetMap list "
             "(places-osm.json) names them, or null where no landing is listed within 1 km; for reading where a "
             "report placing whales by a ferry lane means",
    "sources": ["OpenStreetMap"],
    "licence": "Open Database License (ODbL) 1.0",
    "attribution": "© OpenStreetMap contributors",
}

TO_METRES = Transformer.from_crs("EPSG:4326", "EPSG:32610", always_xy=True).transform
TO_DEGREES = Transformer.from_crs("EPSG:32610", "EPSG:4326", always_xy=True).transform


def metres(lon: float, lat: float) -> Point:
    return Point(TO_METRES(lon, lat))


def in_metres(geom):
    return transform(geom, lambda xy: np.column_stack(TO_METRES(xy[:, 0], xy[:, 1])))


def joined(geom) -> list[LineString]:
    """A route's pieces joined where their ends meet, longest first."""
    merged = line_merge(unary_union(snap(geom, geom, JOIN)))
    lines = list(merged.geoms) if hasattr(merged, "geoms") else [merged]
    lines = [ln for ln in lines if isinstance(ln, LineString) and ln.length > 0]
    return sorted(lines, key=lambda ln: -ln.length)


def ends(lines: list[LineString], landings: list[tuple[str, Point]]) -> list[tuple[tuple, str | None]]:
    """A route's two ends, each with its landing or None, west first so that a route reads the
    same whichever way it was mapped. Its landings are the two within ROUTE_REACH of its line
    furthest apart, so that a stop along the way isn't taken for an end, and each end is the
    route's point nearest its landing. Not the ends of its lines: many routes are mapped out and
    back, as a loop that starts and ends at one landing. Where fewer than two landings are in
    reach, an end without one is the route's point furthest from the other end."""
    route = in_metres(MultiLineString(lines))
    near = [(n, p) for n, p in landings if route.distance(p) <= ROUTE_REACH]
    hull = route.convex_hull
    corners = [Point(c) for c in (hull.exterior.coords if hull.geom_type == "Polygon" else hull.coords)]
    if len(near) >= 2:
        pair = max(itertools.combinations(near, 2), key=lambda e: e[0][1].distance(e[1][1]))
        found = [(nearest_points(route, p)[0], n) for n, p in pair]
    elif near:
        n, p = near[0]
        a = nearest_points(route, p)[0]
        found = [(a, n), (max(corners, key=a.distance), None)]
    else:
        a, b = max(itertools.combinations(corners, 2), key=lambda e: e[0].distance(e[1]))
        found = [(a, None), (b, None)]
    found = [(TO_DEGREES(pt.x, pt.y), n) for pt, n in found]
    return sorted(found, key=lambda e: e[0])


def together(these: tuple, those: tuple) -> bool:
    """Whether two routes' ends lie together, either way round: a crossing that runs north and
    south can have either end the further west, depending on how each was mapped."""
    near = lambda p, q: metres(*p).distance(metres(*q)) <= SAME_ROUTE
    (a, b), (c, d) = these, those
    return (near(a, c) and near(b, d)) or (near(a, d) and near(b, c))


def rounded(c) -> list:
    return [round(c[0], 5), round(c[1], 5)]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("routes", help="the map's ferry routes, from scripts/ferries.py")
    parser.add_argument("osm", help="the OpenStreetMap list, places-osm.json, for its landings")
    parser.add_argument("out")
    args = parser.parse_args()

    osm = json.load(open(args.osm, encoding="utf-8"))
    i = {c: k for k, c in enumerate(osm["columns"])}
    landings = [(p[i["name"]], metres(p[i["lon"]], p[i["lat"]])) for p in osm["places"] if p[i["kind"]] == "ferry_terminal"]

    area = box(*SEARCH_AREA)
    routes: list[dict] = []
    with open(args.routes, encoding="utf-8") as f:
        for line in f:
            feature = json.loads(line)
            name = feature["properties"].get("name")
            geom = shape(feature["geometry"]).intersection(area)
            if not name or geom.is_empty:
                continue
            lines = joined(geom)
            if not lines:
                continue
            (a, ta), (b, tb) = ends(lines, landings)
            network = feature["properties"].get("network") or ""
            same = next((r for r in routes if r["name"] == name and together(r["ends"], (a, b))), None)
            if same:
                # One route mapped twice: its ends and terminals are worked out again from both lines.
                same["lines"] = joined(unary_union(same["lines"] + lines))
                (a, ta), (b, tb) = ends(same["lines"], landings)
                same.update(ends=(a, b), terminals=[ta, tb])
                if network and network not in same["networks"]:
                    same["networks"].append(network)
                continue
            routes.append({"name": name, "networks": [network] if network else [], "ends": (a, b), "terminals": [ta, tb],
                           "lines": lines})

    features = []
    for r in sorted(routes, key=lambda r: (r["name"].casefold(), r["ends"])):
        geom = r["lines"][0] if len(r["lines"]) == 1 else MultiLineString(r["lines"])
        g = mapping(geom)
        coords = [rounded(c) for c in g["coordinates"]] if g["type"] == "LineString" else \
            [[rounded(c) for c in part] for part in g["coordinates"]]
        features.append({
            "type": "Feature",
            "properties": {
                "name": r["name"],
                "network": "; ".join(sorted(r["networks"])) or None,
                "ends": [rounded(e) for e in r["ends"]],
                "terminals": r["terminals"],
            },
            "geometry": {"type": g["type"], "coordinates": coords},
        })
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", **HEADER, "features": features}, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")


if __name__ == "__main__":
    main()
