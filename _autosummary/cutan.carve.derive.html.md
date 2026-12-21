# cutan.carve.derive

Derive another drawing of a carved object from the carving itself (cutan#116).

A state of a prop is often not on any frame: a mug without its lettering, a head
without its mouth. [`paint_out()`](#cutan.carve.derive.paint_out) fills a region from what surrounds it and
returns a new [`Carving`](cutan.carve.html.md#cutan.carve.Carving) that says it was derived, ready for
`write_prop(states={...})`.

### Module Attributes

| [`PAINT_GROW_PX`](#cutan.carve.derive.PAINT_GROW_PX)   | How far a painted region is widened, to take the soft edge of what it covers.   |
|------------------------------------------------------------------|---------------------------------------------------------------------------------|
| [`PAINT_RADIUS_PX`](#cutan.carve.derive.PAINT_RADIUS_PX) | How far the inpainting looks for the colour to continue.                        |
| [`KEEP_EDGE_PX`](#cutan.carve.derive.KEEP_EDGE_PX)    | The rim of the part left as it is, so painting never eats a drawn outline.      |

### Functions

| [`paint_out`](#cutan.carve.derive.paint_out)(carving, region, \*[, grow, ...])   | `carving` with `region` painted over from its surroundings.   |
|------------------------------------------------------------------------------------------------|---------------------------------------------------------------|

### cutan.carve.derive.KEEP_EDGE_PX *: [int](https://docs.python.org/3/builtins/functions.html#int)* *= 3*

The rim of the part left as it is, so painting never eats a drawn outline.

### cutan.carve.derive.PAINT_GROW_PX *: [int](https://docs.python.org/3/builtins/functions.html#int)* *= 2*

How far a painted region is widened, to take the soft edge of what it covers.

### cutan.carve.derive.PAINT_RADIUS_PX *: [int](https://docs.python.org/3/builtins/functions.html#int)* *= 7*

How far the inpainting looks for the colour to continue.

### cutan.carve.derive.paint_out(carving, region, `*`, grow=2, radius=7, keep_edge=3)

`carving` with `region` painted over from its surroundings.

region: a polygon in the **source’s** pixels (as `write_prop`’s landmarks
: are), or a mask the size of the part (non-zero is painted)

grow: source pixels to widen it by (lettering’s anti-aliased edge); this
: and the two below are in source pixels, so an upscaled carving is treated
  like the drawing it came from

radius: how far the fill looks for its colour (OpenCV’s inpainting)
keep_edge: pixels at the part’s rim never painted (its drawn outline)

The alpha, the size and the anchor are unchanged, so as a state it stays in
place. The result keeps the carving’s source and records the edit in
`meta["derived"]`, which its provenance carries: the pixels are no longer
only what the recipe cuts.

* **Return type:**
  [`Carving`](cutan.carve.core.html.md#cutan.carve.core.Carving)
