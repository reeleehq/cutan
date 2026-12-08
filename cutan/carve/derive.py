"""Derive another drawing of a carved object from the carving itself (cutan#116).

A state of a prop is often not on any frame: a mug without its lettering, a head
without its mouth. :func:`paint_out` fills a region from what surrounds it and
returns a new :class:`~cutan.carve.Carving` that says it was derived, ready for
``write_prop(states={...})``.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Sequence

import numpy as np
from PIL import Image

from cutan.carve._deps import cv2 as _cv2
from cutan.carve.core import Carving
from cutan.carve.refine import SUBJECT

__all__ = ["KEEP_EDGE_PX", "PAINT_GROW_PX", "PAINT_RADIUS_PX", "paint_out"]

#: How far a painted region is widened, to take the soft edge of what it covers.
PAINT_GROW_PX: int = 2
#: How far the inpainting looks for the colour to continue.
PAINT_RADIUS_PX: int = 7
#: The rim of the part left as it is, so painting never eats a drawn outline.
KEEP_EDGE_PX: int = 3


def paint_out(
    carving: Carving,
    region: Sequence[tuple[float, float]] | np.ndarray,
    *,
    grow: int = PAINT_GROW_PX,
    radius: int = PAINT_RADIUS_PX,
    keep_edge: int = KEEP_EDGE_PX,
) -> Carving:
    """``carving`` with ``region`` painted over from its surroundings.

    region: a polygon in the **source's** pixels (as ``write_prop``'s landmarks
        are), or a mask the size of the part (non-zero is painted)
    grow: source pixels to widen it by (lettering's anti-aliased edge); this
        and the two below are in source pixels, so an upscaled carving is treated
        like the drawing it came from
    radius: how far the fill looks for its colour (OpenCV's inpainting)
    keep_edge: pixels at the part's rim never painted (its drawn outline)

    The alpha, the size and the anchor are unchanged, so as a state it stays in
    place. The result keeps the carving's source and records the edit in
    ``meta["derived"]``, which its provenance carries: the pixels are no longer
    only what the recipe cuts.
    """
    if grow < 0 or keep_edge < 0 or radius <= 0:
        raise ValueError("grow and keep_edge are 0 or more, and radius more than 0")
    cv2 = _cv2()
    rgba = np.array(carving.image.convert("RGBA"))
    height, width = rgba.shape[:2]

    def part_px(source_px: float) -> int:
        return max(1, round(source_px * carving.scale)) if source_px else 0

    given = np.asarray(region)
    if given.shape == (height, width):
        mask = (given != 0).astype(np.uint8)
        ys, xs = np.nonzero(mask)
        box = (
            [int(v) for v in (xs.min(), ys.min(), xs.max(), ys.max())]
            if xs.size
            else []
        )
        where = {"mask_px": int(mask.sum()), "mask_box_in_part": box}
    elif given.ndim == 2 and given.shape[1] == 2 and len(given) >= 3:
        points = [(float(x), float(y)) for x, y in given]
        mask = np.zeros((height, width), np.uint8)
        corners = np.round(carving.to_part(points)).astype(np.int32)
        cv2.fillPoly(mask, [corners], 1)
        where = {"polygon_in_source": [list(p) for p in points]}
    else:
        raise ValueError(
            "a region is a polygon of at least three (x, y) points, or a mask of "
            f"the part's size {(height, width)}; got an array of shape {given.shape}"
        )
    if grow:
        mask = cv2.dilate(mask, np.ones((2 * part_px(grow) + 1,) * 2, np.uint8))
    subject = (rgba[..., 3] > SUBJECT * 255).astype(np.uint8)
    inner = subject
    if keep_edge:
        inner = cv2.erode(
            subject,
            np.ones((2 * part_px(keep_edge) + 1,) * 2, np.uint8),
            borderType=cv2.BORDER_CONSTANT,
            borderValue=0,
        )
    paint = (mask > 0) & (inner > 0)
    if not paint.any():
        raise ValueError(
            "the region covers none of the part inside its edge (a polygon in the "
            "part's pixels where the source's belong?)"
        )
    if not (subject.astype(bool) & ~paint).any():
        raise ValueError("the region covers the whole part: nothing to fill from")
    # what is not the subject is unknown too: its hidden colour must not bleed in
    unknown = (paint | (subject == 0)).astype(np.uint8) * 255
    filled = cv2.inpaint(
        np.ascontiguousarray(rgba[..., :3]), unknown, part_px(radius), cv2.INPAINT_TELEA
    )
    rgba[..., :3][paint] = filled[paint]
    edit = {
        "op": "paint_out",
        "method": "telea",
        "grow": int(grow),
        "radius": int(radius),
        "keep_edge": int(keep_edge),
        **where,
    }
    before = carving.meta.get("derived") or []
    if not isinstance(before, list):  # a note left by another step (``framed``)
        before = [{"op": "note", "note": str(before)}]
    return dataclasses.replace(
        carving,
        image=Image.fromarray(rgba, "RGBA"),
        meta={**carving.meta, "derived": [*before, edit]},
    )
