# /// script
# requires-python = ">=3.12"
# dependencies = ["rasterio>=1.4", "numpy>=2", "scipy>=1.14", "shapely>=2.1"]
# ///
"""The outlines of the Salish Sea's islands, and its towns' waterfronts, from government data only
(decisions/030, 031).

    uv run scripts/outlines.py LAND.geojsons MASK.png OUT.json --gnis=GNIS_WA.txt ... --cgn=CGN_BC.csv \\
        --bbox=W,S,E,N --land-bbox=W,S,E,N --waterfronts=waterfronts.json

Reads the charts' and the province's land (scripts/region_land.py), the water mask that
scripts/regions.py writes with the JSON beside it that places it, and the islands the two
gazetteers name. Writes a GeoJSON FeatureCollection with one outline per island, so a site can
measure how far a sighting was from the island a report names, to its shore rather than to its
point. Nothing comes from OpenStreetMap, so the file keeps the governments' terms.

Each island named in GNIS or CGNDB (English or undetermined names, as the regions read them)
whose point is inside the box takes the land its point is on, touching pieces merged:

- not a group's name ("Wasp Islands", "Deer Group"): the gazetteers give a group only a point,
  which lands on one of its islands;
- the point on the land, not off it: a rock the charts don't draw as land has no outline;
- not on land the box (with a margin) cuts: the mainland, where British Columbia's land holds
  islands in its rivers and lakes, or, on a small build, an island only partly in the box.
  Vancouver Island alone is published cut, at 126.3°W;
- land that touches the sea, in the water mask.

Land that several names share is cut at its narrowest neck between them, so that Maury Island
is its own and not Vashon's: the land is drawn on a grid of about 11 m (Vancouver Island's only
within REACH of each smaller name) and shrunk evenly, half a cell at a time, until that name's
point is on a different piece from the owner's; the pieces are then grown back through the
land, and any land left over joins the part it is nearest. A neck wider than NECK_M is no join, and the
smaller name has no outline: it is then a point inside the larger island's land, such as an
islet the province draws joined to Vancouver Island, an island in a lake that British
Columbia's land fills in, or Utah Rock, which GNIS calls an island in the middle of San Juan
Island. The land's owner is the name farthest from the sea, except that Vancouver Island owns
its own land, because islands in its lakes lie farther from the sea than its own point.

Outlines are simplified to about 90 m, the water mask's cell, those of one piece of land together
so that they still meet; an island under a hectare (about 100 m across) has none. Each island's
point is the gazetteer's, or, where simplifying has left it just outside the outline, the
nearest point inside.

Each waterfront in the hand-kept list (waterfronts.json, decisions/031) is the shore between its
two ends: both are moved to the nearest shore of the one piece of land they are both nearest, and
the shore is traced the shorter way round between them, simplified to about 90 m as the islands
are and widened about 50 m either side, so that it is a narrow band lying across the shore.
"""

import argparse
import json
import math
import os
import re
import sys

import numpy as np
import rasterio
import shapely
from rasterio.features import rasterize, shapes
from rasterio.transform import from_bounds
from scipy import ndimage
from shapely.geometry import box, mapping, shape
import shapely.ops
from shapely.ops import substring, unary_union

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from regions import gazetteer_places, km, lines  # noqa: E402

# A name for a group of islands, which the gazetteers give only a point.
GROUP = re.compile(r"\b(Islands|Islets|Rocks|Group)$")
# The widest neck at which joined land is cut between two names: wide enough for the isthmus
# at Portage between Vashon and Maury (about 111 m), narrow enough that a name whose point merely
# lies on a larger island's land (Johnstone Island, 289 m) takes none of it.
NECK_M = 150
# The land is cut on a grid of this many degrees of latitude, about 11 m.
CELL = 0.0001
# The land around a smaller name on Vancouver Island that is cut, in degrees: about 8 to 11 km.
REACH = 0.1
# Islands that own the land they are on whatever else is named on it (see above).
OWNERS = {"Vancouver Island"}
# The simplification, in degrees: about 90 m, the water mask's cell.
SIMPLIFY = 0.0008
# Coordinates are written to this many decimals: about 10 m.
DECIMALS = 4
# An island smaller than this, in km², has no outline: under about 100 m across, its point
# says as much.
MIN_KM2 = 0.01
# How far a waterfront's band reaches either side of the shore, and how far its hand-kept ends
# may be from the shore, in metres: the ends are kept on the charts' shore, so only a change in
# the land moves them.
BAND_M = 50
END_OFF_M = 50
# How far a waterfront's traced shore may differ from the length kept with it, as a fraction: a
# change in the land near an end, or a trace the wrong way round, stops the build rather than
# publishing a shape no one reviewed.
LENGTH_SLACK = 0.1

ABOUT = {
    "about": "Outlines of the Salish Sea's islands, the land each island named in the two gazetteers is on, "
             "cut at the narrowest neck where two named islands are joined; for measuring how far a point is "
             "from an island's shore. Names are the gazetteers' own, and not always the names people use; each "
             "point is the gazetteer's, or, for a few small islands whose point simplifying left outside, a point "
             "just inside the nearest shore. Islands with no land of their own, groups of islands and islands under about "
             "100 m across have no outline. Also the waterfronts of towns and neighbourhoods that reports name "
             "(kind 'waterfront'): the stretch of shore a report means by the name, between two ends chosen by hand, "
             "as a band about 100 m wide across the shore. A waterfront's name is spelt as the place lists spell it "
             "(Magnolia, which GNIS calls Magnolia Bluff); its point and id are the town's in GNIS, often inland",
    "sources": [
        "Geographic Names Information System, U.S. Geological Survey (public domain)",
        "Canadian Geographical Names Database, Natural Resources Canada (Open Government Licence – Canada)",
        "Land areas of NOAA's electronic navigational charts, through ENC Direct (public domain)",
        "British Columbia's terrestrial boundary, from the Freshwater Atlas, Province of British Columbia "
        "(Open Government Licence – British Columbia)",
    ],
    "licence": "Public domain in the US; Canadian names under the Open Government Licence – Canada; "
               "British Columbia's land under the Open Government Licence – British Columbia",
    "attribution": "Contains information licensed under the Open Government Licence – Canada "
                   "and the Open Government Licence – British Columbia",
}


class Sea:
    """The water mask (decisions/028), read with the JSON beside it that places it."""

    def __init__(self, png, window):
        """Only the part of the mask within `window`, a box in degrees."""
        grid = json.load(open(os.path.splitext(png)[0] + ".json"))
        W, _, _, N = grid["bbox"]
        self.cx, self.cy = grid["cell"]
        w, s, e, n = window.bounds
        r0, c0 = max(int((N - n) / self.cy), 0), max(int((w - W) / self.cx), 0)
        r1, c1 = int((N - s) / self.cy) + 1, int((e - W) / self.cx) + 1
        self.W, self.N = W + c0 * self.cx, N - r0 * self.cy
        with rasterio.open(png) as d:
            self.water = d.read(1, window=((r0, r1), (c0, c1)), boundless=False) == grid["water"]
        self.dist = None

    def cell(self, x, y):
        return int((self.N - y) / self.cy), int((x - self.W) / self.cx)

    def touches(self, g):
        """Whether water lies within one cell of the land's shore."""
        for poly in getattr(g, "geoms", [g]):
            for x, y in poly.exterior.coords:
                r, c = self.cell(x, y)
                if 0 <= r < self.water.shape[0] and 0 <= c < self.water.shape[1] and \
                        self.water[max(r - 1, 0):r + 2, max(c - 1, 0):c + 2].any():
                    return True
        return False

    def km_from(self, x, y):
        """How far a point is from the nearest water, in km, measured on the mask."""
        if self.dist is None:
            k = math.cos(math.radians(self.N - self.water.shape[0] * self.cy / 2))
            self.dist = ndimage.distance_transform_edt(~self.water, sampling=(self.cy * 111.32, self.cx * 111.32 * k))
        r, c = self.cell(x, y)
        r, c = min(max(r, 0), self.dist.shape[0] - 1), min(max(c, 0), self.dist.shape[1] - 1)
        return float(self.dist[r, c])


def cut(land, name_at, owner_at):
    """The land on `name_at`'s side of the narrowest neck between it and `owner_at`, as a polygon
    on the grid, with the neck's width in metres; or None if the neck is wider than NECK_M.
    `owner_at` None stands for the land farthest from the sea."""
    W, S, E, N = land.buffer(0.002).bounds
    k = math.cos(math.radians((S + N) / 2))
    cols, rows = math.ceil((E - W) / (CELL / k)), math.ceil((N - S) / CELL)
    T = from_bounds(W, S, E, N, cols, rows)
    grid = rasterize([(land, 1)], out_shape=(rows, cols), transform=T, dtype=np.uint8) == 1
    # How far each cell of land is from the land's edge, in cells, the same in every direction.
    inland = ndimage.distance_transform_edt(grid)

    def at(xy):
        return min(max(int((N - xy[1]) / (N - S) * rows), 0), rows - 1), min(max(int((xy[0] - W) / (E - W) * cols), 0), cols - 1)

    points = [at(name_at), at(owner_at) if owner_at else np.unravel_index(np.argmax(inland), grid.shape)]
    square = np.ones((3, 3), bool)
    cell_m = CELL * 111_320
    # Shrink the land half a cell at a time, by keeping only what lies farther than `t` from its
    # edge, until the two points are on separate pieces: a neck about 2t wide has then closed.
    for t in np.arange(0, NECK_M / 2 / cell_m + 0.5, 0.5):
        lab, count = ndimage.label(inland > t, structure=square)
        if not count:
            return None
        # Each point's piece: the one whose cell is nearest it.
        _, (ri, ci) = ndimage.distance_transform_edt(lab == 0, return_indices=True)
        mine, theirs = (lab[ri[y, x], ci[y, x]] for y, x in points)
        if mine != theirs:
            break
    else:
        return None
    neck = 2 * t * cell_m
    if neck > NECK_M:
        return None
    # Grow the two pieces back through the land, a ring at a time; the rest of the land, cut
    # off from both by the shrinking, joins whichever reaches it first.
    seeds = np.where(lab == mine, 1, np.where(lab == theirs, 2, 0)).astype(np.int32)
    while True:
        grown = ndimage.grey_dilation(seeds, footprint=square) * (grid & (seeds == 0))
        if not grown.any():
            break
        seeds = np.where(seeds == 0, grown, seeds)
    # A cell past the land's edge goes with the part beside it, so that the part keeps the
    # land's own shore when it is cut from the land below.
    part = (seeds == 1) | (ndimage.binary_dilation(seeds == 1, square) & ~grid)
    polys = [shape(g) for g, v in shapes(part.astype(np.uint8), mask=part, transform=T) if v == 1]
    return (unary_union(polys), neck) if polys else None


def km2(g):
    return g.area * 111.32 ** 2 * math.cos(math.radians(g.centroid.y))


def written(gs):
    """The outlines of one piece of land as they are published, simplified together to about
    90 m so that neighbours still meet, to about 10 m. None for an island under MIN_KM2, or one
    that the simplification doesn't keep half of."""
    # Only the polygons: cutting land can leave a shared edge or corner beside them.
    gs = [unary_union([p for p in getattr(g, "geoms", [g]) if p.geom_type in ("Polygon", "MultiPolygon")]) for g in gs]
    simple = shapely.coverage_simplify(np.array(gs), SIMPLIFY) if len(gs) > 1 else [shapely.simplify(gs[0], SIMPLIFY, preserve_topology=True)]
    out = []
    for g, s in zip(gs, simple):
        s = shapely.set_precision(s, 10 ** -DECIMALS)
        s = unary_union([p for p in getattr(s, "geoms", [s]) if p.geom_type == "Polygon" and not p.is_empty])
        out.append(s if km2(g) >= MIN_KM2 and not s.is_empty and s.area >= 0.5 * g.area else None)
    return out


def inside_point(g, x, y):
    """The gazetteer's point, or, where the simplified outline has left it just outside, the
    nearest point inside, so that a site can tell an island's point is on its outline."""
    here = shapely.Point(round(x, 5), round(y, 5))
    if g.covers(here):
        return here.x, here.y
    # The nearest point of the outline, then, if rounding leaves it outside, a step at a time
    # (about a metre each) toward a point well inside.
    near, deep = shapely.ops.nearest_points(g, here)[0], g.point_on_surface()
    for i in range(1000):
        f = i / max(near.distance(deep) / 0.00001, 1)
        at = shapely.Point(round(near.x + (deep.x - near.x) * min(f, 1), 5), round(near.y + (deep.y - near.y) * min(f, 1), 5))
        if g.covers(at):
            return at.x, at.y
    return round(deep.x, 5), round(deep.y, 5)


def to_metres(g, lat0):
    """A geometry in degrees, in metres on a plane about latitude `lat0`."""
    k = math.cos(math.radians(lat0)) * 111_320
    return shapely.transform(g, lambda c: np.column_stack([c[:, 0] * k, c[:, 1] * 111_320]))


def to_degrees(g, lat0):
    k = math.cos(math.radians(lat0)) * 111_320
    return shapely.transform(g, lambda c: np.column_stack([c[:, 0] / k, c[:, 1] / 111_320]))


def waterfront(parts, edge, entry):
    """A waterfront's band: the shore between its two ends, traced the shorter way round the piece
    of land both are nearest, simplified to about 90 m and widened BAND_M either side. Exits with
    a message, rather than publish a shape no one reviewed, for ends nearest different pieces of
    land or more than END_OFF_M from the shore, a shore that reaches the edge of the land that was
    read, or one whose length is not the length kept with it."""
    name = entry["name"]
    lat0 = sum(y for _, y in entry["ends"]) / 2
    a, b = (to_metres(shapely.Point(*p), lat0) for p in entry["ends"])
    near = [to_metres(p, lat0) for p in parts if any(p.distance(shapely.Point(*e)) < 0.05 for e in entry["ends"])]
    if not near:
        sys.exit(f"waterfronts: {name}'s ends are on no land that was read")
    piece, other = (min(near, key=lambda p: p.exterior.distance(end)) for end in (a, b))
    if piece is not other:
        sys.exit(f"waterfronts: {name}'s ends are nearest different pieces of land")
    ring = shapely.LineString(piece.exterior.coords)
    for end in (a, b):
        if ring.distance(end) > END_OFF_M:
            sys.exit(f"waterfronts: an end of {name} is {ring.distance(end):.0f} m from the shore")
    lo, hi = sorted((ring.project(a), ring.project(b)))
    if hi - lo < 1:
        sys.exit(f"waterfronts: {name}'s ends are the same point on the shore")
    # The ring's two ways between the ends; one that starts or stops at the ring's first point
    # has no part on that side of it.
    inner = substring(ring, lo, hi)
    arcs = [g for g in (substring(ring, hi, ring.length), substring(ring, 0, lo)) if g.geom_type == "LineString"]
    outer = shapely.line_merge(shapely.MultiLineString([g.coords for g in arcs])) if arcs else shapely.LineString()
    shore = inner if inner.geom_type == "LineString" and (outer.is_empty or inner.length <= outer.length) else outer
    if shore.is_empty or shore.geom_type != "LineString":
        sys.exit(f"waterfronts: {name}'s ends are the same point on the shore")
    if shore.distance(to_metres(edge, lat0)) < 1:
        sys.exit(f"waterfronts: {name}'s shore reaches the edge of the land that was read")
    km_ = shore.length / 1000
    if abs(km_ - entry["km"]) > LENGTH_SLACK * entry["km"]:
        sys.exit(f"waterfronts: {name}'s shore is {km_:.1f} km, not the {entry['km']} km kept with it; "
                 "look at it on a map, and correct its ends or its length")
    band = shore.simplify(SIMPLIFY * 111_320).buffer(BAND_M, cap_style="flat")
    return shapely.set_precision(to_degrees(band, lat0), 10 ** -DECIMALS), km_


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("land")
    ap.add_argument("mask")
    ap.add_argument("out")
    ap.add_argument("--gnis", action="append", required=True)
    ap.add_argument("--cgn", required=True)
    ap.add_argument("--bbox", required=True, help="the islands' points must lie in this box")
    ap.add_argument("--land-bbox", required=True, help="the box LAND was clipped to (scripts/region_land.py's --bbox)")
    ap.add_argument("--waterfronts", help="the hand-kept list of waterfronts (decisions/031)")
    a = ap.parse_args()
    W, S, E, N = map(float, a.bbox.split(","))
    inside = box(W, S, E, N)

    # The land within a margin of the box, and within the box the land was clipped to, its pieces merged.
    features = [f for f in lines(a.land) if f["properties"]["source"] != "lock"]
    drawn = box(*map(float, a.land_bbox.split(",")))
    window = inside.buffer(0.3, join_style="mitre").intersection(drawn)
    merged = unary_union([shape(f["geometry"]).intersection(window) for f in features])
    parts = [p for p in getattr(merged, "geoms", [merged]) if p.geom_type == "Polygon"]
    tree = shapely.STRtree(parts)
    sea = Sea(a.mask, window)

    # The islands on each piece of land; a name given twice within 2 km is one island (GNIS
    # lists a few twice), while two of one name farther apart are two.
    on = {}
    skipped = {"group": 0, "off the land": 0, "on land the box cuts, such as the mainland": 0, "inland": 0}
    towns = {}  # each town's point, by its id in the gazetteer, to check the waterfronts' against
    for name, x, y, kind, sid in gazetteer_places(a.gnis, a.cgn):
        if kind == "town":
            towns[sid] = (x, y)
        if kind != "island" or not inside.contains(shapely.Point(x, y)):
            continue
        if GROUP.search(name):
            skipped["group"] += 1
            continue
        hit = tree.query(shapely.Point(x, y), predicate="intersects")
        if not len(hit):
            skipped["off the land"] += 1
            continue
        names = on.setdefault(int(hit[0]), [])
        if not any(n[0] == name and km((n[1], n[2]), (x, y)) < 2 for n in names):
            names.append((name, x, y, sid))

    groups = []  # each piece of land's islands, as (island, land) pairs, published together
    necks = []
    for j, names in sorted(on.items()):
        land = parts[j]
        names.sort(key=lambda n: (n[0], n[3]))
        owner = next((n for n in names if n[0] in OWNERS), None)
        # Land the box cuts is not all there: the mainland, or, on a small build, part of an
        # island. Only Vancouver Island is published cut, at 126.3°W on the coast's build.
        if land.distance(window.exterior) < 1e-9 and owner is None:
            skipped["on land the box cuts, such as the mainland"] += len(names)
            continue
        if not sea.touches(land):
            skipped["inland"] += len(names)
            continue
        if len(names) == 1:
            groups.append([(names[0], land)])
            continue
        owner = owner or max(names, key=lambda n: sea.km_from(n[1], n[2]))
        # Each smaller name's side of its neck, found on the whole piece of land, so that in a
        # chain of three islands the middle one's cut doesn't hide the far one's.
        whole, cuts = land, []
        for n in names:
            if n is owner:
                continue
            # Vancouver Island is too big to draw at 11 m, so only the land near each smaller name
            # is cut; other land is cut whole.
            near = whole.intersection(shapely.Point(n[1], n[2]).buffer(REACH)) if owner[0] in OWNERS else whole
            found = cut(near, (n[1], n[2]), (owner[1], owner[2]) if near.contains(shapely.Point(owner[1], owner[2])) else None)
            if found is None:
                continue
            own = whole.intersection(found[0])
            if own.is_empty:
                continue
            cuts.append((n, own))
            necks.append((n[0], owner[0], round(found[1])))
        # Where one side holds another, as the middle island's side holds the far one's, the
        # smaller is taken out of the larger.
        cuts.sort(key=lambda c: c[1].area)
        cuts = [(n, unary_union([own] if not i else [own.difference(unary_union([g for _, g in cuts[:i]]))]))
                for i, (n, own) in enumerate(cuts)]
        cuts = [(n, g) for n, g in cuts if not g.is_empty]
        land = whole.difference(unary_union([g for _, g in cuts])) if cuts else whole
        # What is left is the owner's, except pieces the grid didn't draw, such as a pier
        # narrower than a cell, cut off from the rest: each goes with the part it is nearest.
        left = sorted(getattr(land, "geoms", [land]), key=lambda p: -p.area)
        body = next((p for p in left if p.covers(shapely.Point(owner[1], owner[2]))), left[0])
        shares = [[body]] + [[g] for _, g in cuts]
        for p in left:
            if p is not body:
                shares[min(range(len(shares)), key=lambda i: shares[i][0].distance(p))].append(p)
        groups.append([(owner, unary_union(shares[0]))] + [(n, unary_union(s)) for (n, _), s in zip(cuts, shares[1:])])
    for name, owner, neck in sorted(necks, key=lambda c: c[2]):
        print(f"{name} cut from {owner} at a neck of about {neck} m", file=sys.stderr)

    out, small = [], 0
    for group in groups:
        for ((name, x, y, sid), _), g in zip(group, written([g for _, g in group])):
            if g is None:
                small += 1
                continue
            lon, lat = inside_point(g, x, y)
            out.append({"type": "Feature",
                        "properties": {"name": name, "kind": "island", "lon": lon, "lat": lat, "id": sid},
                        "geometry": mapping(g)})
    fronts = json.load(open(a.waterfronts))["waterfronts"] if a.waterfronts else []
    if len({w["name"] for w in fronts}) < len(fronts):
        sys.exit("waterfronts: a name is given twice")
    published = 0
    for w in fronts:
        if not inside.contains(shapely.Point(*w["at"])):
            continue
        published += 1
        if w["id"] not in towns or km(towns[w["id"]], w["at"]) > 0.01:
            sys.exit(f"waterfronts: {w['name']}'s point is not that of {w['id']}, a town in the gazetteers")
        g, km_ = waterfront(parts, window.exterior, w)
        print(f"{w['name']}'s waterfront: {km_:.1f} km of shore, {w['between']}", file=sys.stderr)
        out.append({"type": "Feature",
                    "properties": {"name": w["name"], "kind": "waterfront", "lon": w["at"][0], "lat": w["at"][1], "id": w["id"]},
                    "geometry": mapping(g)})
    out.sort(key=lambda f: (f["properties"]["name"], f["properties"]["kind"], f["properties"]["id"]))
    with open(a.out + ".new", "w") as f:
        json.dump({"type": "FeatureCollection", **ABOUT, "features": out}, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(a.out + ".new", a.out)
    print(f"{len(out) - published} island outlines, {published} waterfront{'' if published == 1 else 's'}; {small} too small; no outline: " + ", ".join(f"{v} {k}" for k, v in skipped.items()))


if __name__ == "__main__":
    main()
