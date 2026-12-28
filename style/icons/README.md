# Icons

The landmarks' icons (decisions/015), from [Maki](https://github.com/mapbox/maki) 8.2.0, which its authors dedicated to the public domain under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). `make` draws them into a sprite of their own, `build/sprites/landmarks`, and another in the dark map's colours, `build/sprites/landmarks-dark`, with [scripts/sprite.ts](../../scripts/sprite.ts).

The buoys' icons (`buoy-*.svg`, [decision 034](../../decisions/034-the-charts-buoys-are-drawn-because-reports-name-them.md)) are our own, after the shapes charts use: a pillar, a cone and a can. They carry their own colours, and go into the same sprites; on the dark map their outlines are pale, so that a green can shows on dark water.
