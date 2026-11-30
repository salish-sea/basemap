#!/usr/bin/env bash
# Builds the glyphs of the fonts this repository adds to Protomaps' own, into style/fonts/:
#   scripts/glyphs.sh
# - Noto Serif Regular, for the depth labels (decisions/017). Only the first block of 256
#   characters is kept: a depth is digits, a space and "m".
# - Work Sans Regular, Medium and Bold, for SalishSea.io's own labels on the map (decisions/029).
#   The first block holds × · ° and the no-break space; the block from 8192 holds en
#   dashes and curly apostrophes.
# Each font is fetched from its project at one commit and checked against its hash.
# Needs build_pbf_glyphs (cargo install build_pbf_glyphs). The output is checked in, so a
# build doesn't need it; run this again only to change a font.
set -euo pipefail

noto=https://raw.githubusercontent.com/notofonts/notofonts.github.io/28b15b4b43b7bed62b5cf6e6b0b5ff5846270535
work_sans=https://raw.githubusercontent.com/weiweihuanghuang/Work-Sans/b35c81086186162164947bd39574683073d9b268

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

# font <name in the style> <URL of its TTF> <its SHA-256> <block>...
font() {
  local name=$1 url=$2 sha256=$3 file
  shift 3
  file=$(basename "$url" .ttf)
  rm -rf "$tmp/ttf" "$tmp/out" && mkdir "$tmp/ttf" "$tmp/out"
  curl -sSfL -o "$tmp/ttf/$file.ttf" "$url"
  echo "$sha256  $tmp/ttf/$file.ttf" | shasum -a 256 -c --quiet
  build_pbf_glyphs "$tmp/ttf" "$tmp/out" >/dev/null
  rm -rf "style/fonts/$name" && mkdir -p "style/fonts/$name"
  for block in "$@"; do
    cp "$tmp/out/$file/$block.pbf" "style/fonts/$name/$block.pbf"
    echo "style/fonts/$name/$block.pbf"
  done
}

font "Noto Serif Regular" "$noto/fonts/NotoSerif/hinted/ttf/NotoSerif-Regular.ttf" \
  19e72cd8d595fae5bd74a5206f5d938512e1183d4fed7abb1ec1be1d7efa5f88 0-255
font "Work Sans Regular" "$work_sans/fonts/ttf/WorkSans-Regular.ttf" \
  c4df840f74d05fddda0e716c9991f6d176bb278e43c39c8817760bbcbfdad3c5 0-255 8192-8447
font "Work Sans Medium" "$work_sans/fonts/ttf/WorkSans-Medium.ttf" \
  46bd48f4185ed341f24600527a7506aa84263cfe2f1a61fa9485076b5c95026f 0-255 8192-8447
font "Work Sans Bold" "$work_sans/fonts/ttf/WorkSans-Bold.ttf" \
  e32ca4477095e3b259915d3db0b2acd1091e9d142706a54ba3eb2dcc54184c41 0-255 8192-8447

# Work Sans's own licence, beside the Noto fonts' OFL.txt from Protomaps.
curl -sSfL -o "style/fonts/OFL-WorkSans.txt" "$work_sans/OFL.txt"
echo "style/fonts/OFL-WorkSans.txt"
