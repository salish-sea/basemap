# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""The buoys that mark the shipping lanes and the channels, from NOAA's charts (decisions/034).

  buoys.py fetch DIR
      downloads the charts' lateral and special-purpose buoys over the coast region from
      NOAA's ENC Direct (public domain), at every scale the charts are drawn at, one GeoJSON
      file each;
  buoys.py build DIR buoys.geojsons --bbox=W,S,E,N
      writes the lanes' and the channels' buoys as one GeoJSON point a line, for tippecanoe;
  buoys.py compare OLD_DIR NEW_DIR
      lists the buoys that came, went, moved or changed colour between two fetches;
  buoys.py selftest
      checks the matching, the colours and the labels on made-up buoys.

A chart of each scale draws the same buoy again, so its copies are joined into one, placed
where the largest scale puts it. Two buoys of one chart are never joined, however close: the
red and the green buoy of a harbour's gate can be 50 m apart.

Each buoy has its `kind`: `lane`, `red` or `green`, or `junction_red` or `junction_green` for
one banded in both colours, by the colour at its top. `label` is what is painted on it ("SE",
"1"), and `name` the chart's name. `min_zoom` is the zoom it appears from: the lanes' buoys
first, then the channel buoys that a coastal chart shows, which mark the open water, and last
those that only a harbour's chart does.
"""

import argparse
import http.client
import json
import math
import re
import sys
import time
import urllib.parse
import urllib.request

# The coast region (Makefile), which every region's box lies within.
COAST = (-136.0, 36.0, -120.0, 54.8)
NOAA = "https://encdirect.noaa.gov/arcgis/rest/services/encdirect"
# Each scale band's service, smallest scale first, and the numbers of its layers of lateral
# buoys, which mark a channel's sides, and of special-purpose ones, the lanes' among them.
# The berthing charts, larger still, draw no such buoy on this coast.
BANDS = {"general": (5, 7), "coastal": (5, 7), "approach": (8, 10), "harbour": (6, 8)}
KINDS = ("lateral", "special")
# The scales a navigator uses offshore. A channel buoy on one of these charts marks open water.
OFFSHORE = ("general", "coastal")
# S-57's category (CATSPM) of a special-purpose buoy that marks a traffic separation scheme.
LANE = "19"
# S-57's colours (COLOUR): the first of a list is the top band's.
COLOURS = {"3": "red", "4": "green"}
# Copies of one buoy at two scales are at most this far apart, in metres, when both charts
# name it alike, and this far when the names differ or are missing.
SAME_NAME = 600
NEAR = 60
# The zooms the buoys appear from. The tiles stop at the archive's last zoom, from which the
# map draws the harbours' buoys closer in.
LANE_ZOOM, OFFSHORE_ZOOM, HARBOUR_ZOOM, LAST_TILES = 9, 10, 13, 12
# How many times a request is made before the fetch fails.
TRIES = 5
# Fresh water behind Seattle's locks, where no whale goes: Lake Union and Lake Washington, as
# west, south, east and north.
LAKES = [(-122.36, 47.622, -122.19, 47.78), (-122.30, 47.49, -122.19, 47.78)]


def fetch(out: str) -> None:
    west, south, east, north = COAST
    envelope = json.dumps({"xmin": west, "ymin": south, "xmax": east, "ymax": north, "spatialReference": {"wkid": 4326}})
    for band, layers in BANDS.items():
        for kind, layer in zip(KINDS, layers):
            # The number is checked against the layer's name: another layer's points would
            # answer the same query.
            about = get(f"{NOAA}/enc_{band}/MapServer/{layer}?f=json", "name")
            wanted = {"lateral": "Buoy_Lateral_point", "special": "Buoy_Special_Purpose_General_point"}[kind]
            if not str(about["name"]).endswith(wanted):
                raise SystemExit(f"{band}: layer {layer} is {about['name']}, not {wanted}")
            features, offset = [], 0
            while True:
                query = urllib.parse.urlencode({
                    "geometry": envelope, "geometryType": "esriGeometryEnvelope", "inSR": 4326,
                    "spatialRel": "esriSpatialRelIntersects", "outFields": "OBJNAM,COLOUR,CATSPM,DSNM" if kind == "special" else "OBJNAM,COLOUR,DSNM",
                    "outSR": 4326, "resultOffset": offset, "f": "geojson",
                })
                page = get(f"{NOAA}/enc_{band}/MapServer/{layer}/query?{query}", "features")
                features += page["features"]
                # As scripts/anchorages.py does: servers say there is more in either place.
                if not (page.get("properties") or {}).get("exceededTransferLimit", page.get("exceededTransferLimit")):
                    break
                offset = len(features)
            with open(f"{out}/{kind}_{band}.geojson", "w", encoding="utf-8") as f:
                json.dump({"type": "FeatureCollection", "features": features}, f)
            print(f"{kind}_{band}: {len(features)}")


def get(url: str, wanted: str) -> dict:
    """The service's JSON answer, which must have the field `wanted`. Some days it takes a minute or more over each, or gives up,
    so one that fails is asked for again."""
    for attempt in range(TRIES):
        try:
            with urllib.request.urlopen(url, timeout=180) as response:
                answer = json.load(response)
            if isinstance(answer, dict) and answer.get(wanted) is not None:
                return answer
            problem = answer.get("error", f"no {wanted}") if isinstance(answer, dict) else "not a JSON object"
        except (OSError, http.client.HTTPException, json.JSONDecodeError) as e:
            problem = e
        if attempt < TRIES - 1:
            print(f"retry {url}: {problem}", file=sys.stderr)
            time.sleep(15 + 15 * attempt)
    raise SystemExit(f"{url}: {problem}")


def metres(a: tuple[float, float], b: tuple[float, float]) -> float:
    return math.hypot((a[0] - b[0]) * 111320 * math.cos(math.radians(a[1])), (a[1] - b[1]) * 110540)


def kind_of(kind: str, colour: str) -> str | None:
    """What a buoy is drawn as, or None for one that isn't drawn."""
    if kind == "lane":
        return "lane"
    bands = colour.split(",")
    top = COLOURS.get(bands[0])
    if top is None:
        return None
    return top if len(bands) == 1 else f"junction_{top}"


def label(kind: str, name: str) -> str:
    """What is painted on a buoy, as its chart name ends: "Puget Sound Traffic Lane Separation
    Lighted Buoy SE" is "SE", "Scatchet Head Lighted Gong Buoy 1" is "1", and Canada's "V29"
    is itself. A junction buoy's name seldom ends in one, so it has none."""
    last = name.split(" ")[-1] if name else ""
    pattern = r"[A-Z]{1,2}" if kind == "lane" else r"[A-Z]{0,2}[0-9]{1,3}[A-Z]?"
    return last if not kind.startswith("junction") and re.fullmatch(pattern, last) else ""


def join(drawn: list[dict]) -> list[dict]:
    """One buoy for each group of a buoy's copies, placed, named and coloured as at the
    largest scale. `drawn` has each copy's `band`, `cell`, `name`, `kind` and `at`."""
    buoys: list[dict] = []
    # The largest scale first, so that a buoy's place is settled before its copies are met.
    for band in reversed(BANDS):
        copies = [copy for copy in drawn if copy["band"] == band]
        # Those that name their buoy first, so that an unnamed neighbour doesn't take its place.
        unplaced = [copy for copy in copies if not place(copy, buoys, by_name=True)]
        for copy in unplaced:
            if not place(copy, buoys, by_name=False):
                buoys.append({"kind": copy["kind"], "name": copy["name"], "at": copy["at"],
                              "bands": [band], "cells": [(band, copy["cell"])]})
    return buoys


def place(copy: dict, buoys: list[dict], by_name: bool) -> bool:
    """Adds a copy to the nearest buoy it is of, one it names before one it is only near, or
    with `by_name` only one it names; False if there is none."""
    nearest = None
    for buoy in buoys:
        apart = metres(buoy["at"], copy["at"])
        alike = bool(copy["name"]) and copy["name"] == buoy["name"]
        # One chart draws a buoy once, so another on it is another buoy, even of the same name.
        if copy["kind"] != buoy["kind"] or (copy["band"], copy["cell"]) in buoy["cells"]:
            continue
        if copy["band"] in buoy["bands"]:
            # Two charts of one scale overlap at their edges, and each draws the buoy there.
            same = alike and apart <= NEAR
        else:
            same = apart <= SAME_NAME if alike else not by_name and apart <= NEAR
        if same and (nearest is None or (not alike, apart) < nearest[0]):
            nearest = ((not alike, apart), buoy)
    if nearest is None:
        return False
    nearest[1]["bands"].append(copy["band"])
    nearest[1]["cells"].append((copy["band"], copy["cell"]))
    nearest[1]["name"] = nearest[1]["name"] or copy["name"]
    return True


def read(src: str) -> list[dict]:
    """The lanes' and the channels' buoys in a fetched folder, one each."""
    drawn = []
    for band in BANDS:
        for kind in KINDS:
            with open(f"{src}/{kind}_{band}.geojson", encoding="utf-8") as f:
                features = json.load(f)["features"]
            for feature in features:
                p = feature["properties"]
                if kind == "special" and str(p.get("CATSPM") or "").strip() != LANE:
                    continue
                drawn_as = kind_of("lane" if kind == "special" else "channel", str(p.get("COLOUR") or "").strip())
                lon, lat = feature["geometry"]["coordinates"][:2]
                if drawn_as is None or any(w <= lon <= e and s <= lat <= n for w, s, e, n in LAKES):
                    continue
                name = re.sub(r"\s+", " ", p.get("OBJNAM") or "").strip()
                drawn.append({"band": band, "cell": str(p.get("DSNM") or ""), "kind": drawn_as, "name": name, "at": (lon, lat)})
    return join(drawn)


def min_zoom(buoy: dict) -> int:
    if buoy["kind"] == "lane":
        return LANE_ZOOM
    return OFFSHORE_ZOOM if any(band in OFFSHORE for band in buoy["bands"]) else HARBOUR_ZOOM


def build(src: str, out: str, bbox: tuple[float, float, float, float]) -> None:
    west, south, east, north = bbox
    counts: dict[int, int] = {}
    with open(out, "w", encoding="utf-8") as f:
        for buoy in read(src):
            lon, lat = buoy["at"]
            if not (west <= lon <= east and south <= lat <= north):
                continue
            zoom = min_zoom(buoy)
            counts[zoom] = counts.get(zoom, 0) + 1
            properties = {"kind": buoy["kind"], "name": buoy["name"], "label": label(buoy["kind"], buoy["name"]), "min_zoom": zoom}
            f.write(json.dumps({"type": "Feature", "properties": {k: v for k, v in properties.items() if v != ""},
                                "geometry": {"type": "Point", "coordinates": [round(lon, 6), round(lat, 6)]},
                                "tippecanoe": {"layer": "buoys", "minzoom": min(zoom, LAST_TILES)}}, ensure_ascii=False) + "\n")
    print(f"{out}: {counts.get(LANE_ZOOM, 0)} lane buoys, {counts.get(OFFSHORE_ZOOM, 0)} channel buoys on the coastal charts, "
          f"{counts.get(HARBOUR_ZOOM, 0)} on harbour charts alone")


def compare(old: str, new: str) -> None:
    """Prints what a new fetch would change on the map."""
    before, after = read(old), read(new)
    left = list(after)
    matches = []
    # Those of one name first, so that a buoy that went isn't matched to its neighbour.
    unmatched = []
    for buoy in before:
        near = [b for b in left if b["name"] == buoy["name"] and metres(b["at"], buoy["at"]) <= (SAME_NAME if b["name"] else NEAR)]
        if near:
            matches.append((buoy, min(near, key=lambda b: metres(b["at"], buoy["at"]))))
            left.remove(matches[-1][1])
        else:
            unmatched.append(buoy)
    for buoy in unmatched:
        near = [b for b in left if metres(b["at"], buoy["at"]) <= NEAR]
        if near:
            matches.append((buoy, min(near, key=lambda b: metres(b["at"], buoy["at"]))))
            left.remove(matches[-1][1])
        else:
            print("gone   ", describe(buoy))
    for buoy, match in matches:
        moved = metres(match["at"], buoy["at"])
        if match["kind"] != buoy["kind"] or match["name"] != buoy["name"] or moved > 20 or min_zoom(match) != min_zoom(buoy):
            print("changed", describe(buoy), "is now", describe(match), f"({moved:.0f} m away)")
    for buoy in left:
        print("new    ", describe(buoy))
    print(f"{len(before)} buoys before, {len(after)} after")


def describe(buoy: dict) -> str:
    return f"{buoy['name'] or 'unnamed'} ({buoy['kind']}, from zoom {min_zoom(buoy)}) at {buoy['at'][1]:.4f}, {buoy['at'][0]:.4f}"


def selftest() -> None:
    def copy(band: str, name: str, east: float, kind: str = "green", cell: str = "A") -> dict:
        return {"band": band, "cell": cell, "name": name, "kind": kind, "at": (-122.4 + east / 75000, 47.7)}

    def joined(*copies: dict) -> list[tuple[str, int]]:
        return [(b["name"], len(b["bands"])) for b in join(list(copies))]

    # One buoy on two scales' charts, 300 m apart by the smaller one's rounding.
    assert joined(copy("coastal", "Point Buoy 1", 300), copy("harbour", "Point Buoy 1", 0)) == [("Point Buoy 1", 2)]
    # It is placed where the harbour's chart puts it.
    assert join([copy("coastal", "Point Buoy 1", 300), copy("harbour", "Point Buoy 1", 0)])[0]["at"][0] == -122.4
    # A harbour's gate, two buoys of one chart 50 m apart.
    assert len(joined(copy("harbour", "Harbor Buoy 2", 0, "red"), copy("harbour", "Harbor Buoy 3", 50))) == 2
    assert len(joined(copy("harbour", "", 0), copy("harbour", "", 50))) == 2
    # The gate again, with the coastal chart's copy of each: each copy goes to its own buoy.
    assert joined(copy("harbour", "Harbor Buoy 1", 0), copy("harbour", "Harbor Buoy 3", 50),
                  copy("coastal", "Harbor Buoy 3", 10), copy("coastal", "Harbor Buoy 1", 40)) == [("Harbor Buoy 1", 2), ("Harbor Buoy 3", 2)]
    # One buoy where two charts of one scale overlap.
    assert joined(copy("harbour", "Point Buoy 1", 0), copy("harbour", "Point Buoy 1", 5, cell="B")) == [("Point Buoy 1", 2)]
    # But two of one name on one chart are two buoys.
    assert len(joined(copy("harbour", "Entrance Buoy", 0), copy("harbour", "Entrance Buoy", 50))) == 2
    # An unnamed buoy beside a named one, on the smaller scale's chart too, takes nothing from it.
    assert joined(copy("harbour", "Point Buoy 1", 0), copy("coastal", "", 50), copy("coastal", "Point Buoy 1", 0)) == [("Point Buoy 1", 2), ("", 1)]
    # An unnamed copy near a named buoy is that buoy, unless it is the other colour.
    assert joined(copy("harbour", "", 0), copy("coastal", "Point Buoy 1", 30)) == [("Point Buoy 1", 2)]
    assert len(joined(copy("harbour", "", 0, "red"), copy("coastal", "Point Buoy 1", 30))) == 2
    assert [kind_of("channel", c) for c in ("3", "4", "3,4,3", "4,3,4", "6", "")] == ["red", "green", "junction_red", "junction_green", None, None]
    assert label("lane", "Puget Sound Traffic Lane Separation Lighted Buoy SE") == "SE"
    assert label("green", "Scatchet Head Lighted Gong Buoy 1") == "1"
    assert label("red", "V26") == "V26" and label("green", "") == "" and label("red", "Entrance Buoy") == ""
    assert label("junction_red", "Alden Bank Junction Lighted Gong Buoy A") == ""
    print("ok")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="step", required=True)
    sub.add_parser("fetch").add_argument("dir")
    b = sub.add_parser("build")
    b.add_argument("dir")
    b.add_argument("out")
    b.add_argument("--bbox", required=True)
    c = sub.add_parser("compare")
    c.add_argument("old")
    c.add_argument("new")
    sub.add_parser("selftest")
    args = parser.parse_args()
    if args.step == "fetch":
        fetch(args.dir)
    elif args.step == "build":
        build(args.dir, args.out, tuple(float(x) for x in args.bbox.split(",")))
    elif args.step == "compare":
        compare(args.old, args.new)
    else:
        selftest()


if __name__ == "__main__":
    main()
