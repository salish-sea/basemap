# /// script
# requires-python = ">=3.12"
# dependencies = ["rasterio>=1.4", "numpy>=2", "scipy>=1.14", "shapely>=2.1"]
# ///
"""The outlines of the Salish Sea's islands, from government data only (decisions/030).

    uv run scripts/outlines.py LAND.geojsons MASK.png OUT.json --gnis=GNIS_WA.txt ... --cgn=CGN_BC.csv --bbox=W,S,E,N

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
- not on the mainland (the land that reaches the box's eastern edge), where British Columbia's
  land holds islands in its rivers and lakes;
- land that touches the sea, in the water mask.

Land that several names share is cut at its narrowest neck between them, so that Maury Island
is its own and not Vashon's: the land is drawn on a grid of about 11 m (Vancouver Island's only
within REACH of each smaller name) and shrunk a cell at a time until that name's point is on a different piece from the owner's;
the pieces are then grown back through the land. A neck wider than NECK_M is no join, and the
smaller name has no outline: it is then a point inside the larger island's land, such as an
islet the province draws joined to Vancouver Island, an island in a lake that British
Columbia's land fills in, or Utah Rock, which GNIS calls an island in the middle of San Juan
Island. The land's owner is the name farthest from the sea, except that Vancouver Island owns
its own land, because islands in its lakes lie farther from the sea than its own point.

Outlines are simplified to about 90 m, the water mask's cell, and an island that doesn't
survive that, under about 100 m across, has none.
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
from shapely.ops import unary_union

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from regions import gazetteer_places, lines  # noqa: E402

# A name for a group of islands, which the gazetteers give only a point.
GROUP = re.compile(r"\b(Islands|Islets|Rocks|Group)$")
# The widest neck at which joined land is cut between two names: wide enough for the isthmus
# at Portage between Vashon and Maury (134 m), narrow enough that a name whose point merely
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

ABOUT = {
    "about": "Outlines of the Salish Sea's islands, the land each island named in the two gazetteers is on, "
             "cut at the narrowest neck where two named islands are joined; for measuring how far a point is "
             "from an island's shore. Names and points are the gazetteers' own: they are not always the names "
             "people use, and islands with no land of their own, groups of islands and islands under about "
             "100 m across have no outline",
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


def km2(g):
    return g.area * 111.32 ** 2 * math.cos(math.radians(g.centroid.y))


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
        return float(self.dist[r, c])


def cut(land, name_at, owner_at):
    """The part of `land` beyond its narrowest neck from `owner_at`, on `name_at`'s side, or None
    if the neck is wider than NECK_M. `owner_at` None stands for the land farthest from the sea."""
    W, S, E, N = land.buffer(0.002).bounds
    k = math.cos(math.radians((S + N) / 2))
    cols, rows = math.ceil((E - W) / (CELL / k)), math.ceil((N - S) / CELL)
    T = from_bounds(W, S, E, N, cols, rows)
    grid = rasterize([(land, 1)], out_shape=(rows, cols), transform=T, dtype=np.uint8) == 1

    def at(xy):
        return min(max(int((N - xy[1]) / (N - S) * rows), 0), rows - 1), min(max(int((xy[0] - W) / (E - W) * cols), 0), cols - 1)

    points = [at(name_at), at(owner_at) if owner_at else np.unravel_index(np.argmax(ndimage.distance_transform_edt(grid)), grid.shape)]
    cross = ndimage.generate_binary_structure(2, 1)
    core = grid
    for r in range(math.floor(NECK_M / (2 * CELL * 111_320)) + 1):
        if r:
            core = ndimage.binary_erosion(core, cross)
        lab, count = ndimage.label(core)
        if not count:
            return None
        # Each point's piece: the one whose cell is nearest it.
        _, (ri, ci) = ndimage.distance_transform_edt(lab == 0, return_indices=True)
        mine, theirs = (lab[ri[y, x], ci[y, x]] for y, x in points)
        if mine != theirs:
            break
    else:
        return None
    # Grow the two pieces back through the land, a ring at a time; the rest of the land, cut
    # off from both by the shrinking, joins whichever reaches it first.
    seeds = np.where(lab == mine, 1, np.where(lab == theirs, 2, 0)).astype(np.int32)
    while True:
        grown = ndimage.grey_dilation(seeds, footprint=cross) * (grid & (seeds == 0))
        if not grown.any():
            break
        seeds = np.where(seeds == 0, grown, seeds)
    # A cell past the land's edge goes with the part beside it, so that the part keeps the
    # land's own shore when it is cut from the land below.
    part = (seeds == 1) | (ndimage.binary_dilation(seeds == 1, cross) & ~grid)
    polys = [shape(g) for g, v in shapes(part.astype(np.uint8), mask=part, transform=T) if v == 1]
    return land.intersection(unary_union(polys)) if polys else None


def written(g):
    """The outline as it is published: simplified to about 90 m, to about 10 m; None if too small."""
    out = shapely.set_precision(shapely.simplify(g, SIMPLIFY, preserve_topology=True), 10 ** -DECIMALS)
    out = unary_union([p for p in getattr(out, "geoms", [out]) if p.geom_type == "Polygon" and not p.is_empty])
    return out if not out.is_empty and out.area >= 0.5 * g.area else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("land")
    ap.add_argument("mask")
    ap.add_argument("out")
    ap.add_argument("--gnis", action="append", required=True)
    ap.add_argument("--cgn", required=True)
    ap.add_argument("--bbox", required=True, help="the islands' points must lie in this box")
    a = ap.parse_args()
    W, S, E, N = map(float, a.bbox.split(","))
    inside = box(W, S, E, N)

    # The land within a margin of the box, clipped to where the land was drawn, its pieces merged.
    features = [f for f in lines(a.land) if f["properties"]["source"] != "lock"]
    drawn = box(*shapely.total_bounds([shape(f["geometry"]) for f in features]))
    window = inside.buffer(0.3, join_style="mitre").intersection(drawn)
    merged = unary_union([shape(f["geometry"]).intersection(window) for f in features])
    parts = [p for p in getattr(merged, "geoms", [merged]) if p.geom_type == "Polygon"]
    tree = shapely.STRtree(parts)
    east = shapely.LineString([(window.bounds[2], window.bounds[1]), (window.bounds[2], window.bounds[3])])
    sea = Sea(a.mask, window)

    # The islands on each piece of land.
    on = {}
    skipped = {"group": 0, "off the land": 0, "mainland": 0, "inland": 0}
    for name, x, y, kind, sid in gazetteer_places(a.gnis, a.cgn):
        if kind != "island" or not inside.contains(shapely.Point(x, y)):
            continue
        if GROUP.search(name):
            skipped["group"] += 1
            continue
        hit = tree.query(shapely.Point(x, y), predicate="intersects")
        if not len(hit):
            skipped["off the land"] += 1
            continue
        j = int(hit[0])
        names = on.setdefault(j, {})
        names.setdefault(name, (name, x, y, sid))  # GNIS lists a few islands twice
    islands = []
    for j, names in on.items():
        land = parts[j]
        if land.distance(east) < 1e-9:
            skipped["mainland"] += len(names)
            continue
        if not sea.touches(land):
            skipped["inland"] += len(names)
            continue
        names = sorted(names.values())
        if len(names) == 1:
            islands.append((names[0], land))
            continue
        owner = next((n for n in names if n[0] in OWNERS), None) or max(names, key=lambda n: sea.km_from(n[1], n[2]))
        rest, joined = land, 0
        for n in names:
            if n is owner:
                continue
            # Vancouver Island is too big to draw at 11 m, so only the land near each smaller name
            # is cut; other land is cut whole, so that which name owns it doesn't matter.
            near = land.intersection(shapely.Point(n[1], n[2]).buffer(REACH)) if owner[0] in OWNERS else land
            own = cut(near, (n[1], n[2]), (owner[1], owner[2]) if near.contains(shapely.Point(owner[1], owner[2])) else None)
            if own is None or own.is_empty:
                continue
            islands.append((n, own))
            rest = rest.difference(own)
            joined += 1
        islands.append((owner, rest))
        print(f"{owner[0]}: cut from {joined} of {len(names) - 1} other names on its land", file=sys.stderr)

    out, small = [], 0
    for (name, x, y, sid), g in sorted(islands, key=lambda i: (i[0][0], i[0][3])):
        g = written(g)
        if g is None:
            small += 1
            continue
        out.append({"type": "Feature",
                    "properties": {"name": name, "kind": "island", "lon": round(x, 5), "lat": round(y, 5), "id": sid},
                    "geometry": mapping(g)})
    with open(a.out + ".new", "w") as f:
        json.dump({"type": "FeatureCollection", **ABOUT, "features": out}, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(a.out + ".new", a.out)
    print(f"{len(out)} island outlines; {small} too small; no outline: " + ", ".join(f"{v} {k}" for k, v in skipped.items()))


if __name__ == "__main__":
    main()
