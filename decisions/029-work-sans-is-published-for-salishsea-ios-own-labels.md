# 029 — Work Sans is published for SalishSea.io's own labels

**Status:** accepted · **Decided:** 2026-11-30 · **Context:** [#56](https://github.com/salish-sea/basemap/issues/56), SalishSea.io's `salish-mmio`

## Context

SalishSea.io is set in Work Sans, the typeface of Orcasound's brand guidelines (its [decision 094](https://github.com/salish-sea/salishsea-io/blob/main/docs/decisions/094-the-site-follows-orcasounds-typography.md)). Its own labels on the map, such as a track's "Biggs / Seen 4× over 4h", are drawn by MapLibre, which takes the glyphs of every font in a style from the one place the style names. SalishSea.io draws on a published version's style ([010](010-fonts-and-icons-are-served-with-the-tiles.md)), so its labels can only use fonts published here, and they were in Noto Sans. When the site put a hydrophone's label, an HTML box in Work Sans, beside a track's label, the two faces sat side by side and looked like a mistake.

## Decision

**Work Sans Regular, Medium and Bold are published with the other fonts,** in `assets/fonts-<hash>/` with Protomaps' fonts and the depth labels' serif, as [017](017-depth-labels-are-set-in-a-serif.md) did for the serif. Regular is the style guide's weight for labels, and Bold its weight for titles. Medium is not in Orcasound's guide, but it is the weight the site's track labels have in Noto Sans today, so it is published too, at Peter's request. The basemap's own style doesn't use them: its labels, of places, roads, waters and depths, stay in Noto, so SalishSea.io's reports, in the site's face, stand apart from the geography beneath them.

**Two blocks of 256 characters are built for each weight,** checked in at [style/fonts/](../style/fonts/) and made by [scripts/glyphs.sh](../scripts/glyphs.sh) from the Work Sans project's static fonts at one commit, each checked against its hash:

- **0–255,** for English letters and digits, and the ×, ·, ° and no-break space that the site's labels use.
- **8192–8447,** for the en dash and the curly apostrophe (as in "Bigg’s"), which come into labels from the reports themselves.

The six files come to about 320 KB. Work Sans's licence, the SIL Open Font Licence with its own copyright line, is published beside them as `OFL-WorkSans.txt`.

The same script builds the serif, which it replaces [017](017-depth-labels-are-set-in-a-serif.md)'s `serif_glyphs.sh` for; the serif's glyphs come out byte for byte as before.

## Rejected

- **Only the first block.** It holds everything the site's code writes, but not the en dashes and curly apostrophes that observers type, which MapLibre would leave out of a label without saying so.
- **Latin Extended-A (256–511) and beyond,** for names with accents beyond Western European ones. No label the site draws needs them today; adding a block later only changes the folder's hash.
- **Work Sans's variable font,** the one Google Fonts publishes. Each weight would first have to be cut out of it; the project publishes a static font for each weight, which needs no such step.
- **Light,** the guide's weight for running text. The map has no running text, and SalishSea.io's decision 094 found Light too thin at 12px, and the map's labels are 10px and 11px.
