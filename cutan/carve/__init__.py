"""Carve: a photo or a video frame in, a matted, normalised, provenance-carrying cut-out part out (cutan#10).

Every production that carves parts re-wrote the same pipeline by hand:
locate → crop → matte → cut → de-spill → normalise → publish with provenance.
This is that pipeline once, with the matte as a strategy seam, because no
single method wins: a colour key beats a neural matte on flat cartoon frames,
a neural matte wins on photos, GrabCut on a single prop in a rough box.

>>> import numpy as np
>>> frame = np.full((90, 120, 3), 245, np.uint8)            # a flat backdrop
>>> frame[20:70, 30:90] = (40, 110, 200)                    # a prop on it
>>> part = carve(frame, point=(60, 45))                     # flat_colour, the default
>>> part.size, part.anchor, part.quality.warnings()
((70, 60), (0.5, 0.5), [])

- **One part:** :func:`carve` (``matte=`` a name from :data:`MATTES` or a
  :class:`Matte`; ``Polygon(points) & FlatColour()`` is a hand outline cleaned
  by a key). A video frame comes from :func:`grab_frame`.
- **A low-resolution frame:** ``superres=`` (:mod:`cutan.carve.superres`)
  makes new pixels before the matte and the part keeps them:
  ``"realesr-animevideov3"`` (x4, for cartoon frames, ``cutan[superres]``)
  turns a 3 px blade into a 12 px one; coordinates stay in the source's pixels.
- **A head:** :func:`carve_head` cuts the neck under the jaw and puts the face
  on a fixed canvas (512², the face centre as origin); the face is a hand box
  or found by a locator (``insightface``, ``pip install "cutan[faces]"``).
- **Moving parts:** :func:`split_parts` lifts parts off a carving, each with a
  pivot (clock hands off the face), painting the base in under them.
- **A reference sheet:** :func:`~cutan.carve.sheet.sheet_to_package` carves
  regions of a sheet onto a factory character's attachments (``an character
  from-sheet``), with every part's quality warnings in the report.
- **Provenance:** :func:`frame_source` (a licence is required, a YouTube URL
  gets its ``&t=`` deep link); :func:`write_prop` writes ``prop.json`` +
  ``parts/`` with the source in the descriptor, recipe and quality included,
  so ``an library publish`` gets the rights by construction.
- **Quality:** every :class:`Carving` carries :class:`CarveQuality` (coverage,
  backdrop left on the rim, how much de-spill repainted, a see-through
  interior, glyphs left attached or cut off, a subject cut off by the crop);
  ``quality.warnings()`` says which look wrong.
- **Data, not code:** every coordinate is in the source's pixels, and a
  carving's ``recipe`` is its arguments by name, the matte as its recipe
  (``as_matte`` reads one back): ``carve(frame, **part.recipe)`` replays it,
  so a batch of carves is a list of recipes.

Needs OpenCV: ``pip install "cutan[carve]"`` (``check_requirements()`` lists
what is installed). Nothing here is imported by ``import cutan``.
"""

from cutan.carve._deps import MissingDependencyError, check_requirements
from cutan.carve.core import (
    CarveQuality,
    Carving,
    carve,
    carve_head,
    grab_frame,
    load_rgb,
)
from cutan.carve.head import Face, InsightFaceLocator, neck_cut, pick_face
from cutan.carve.mattes import (
    MATTES,
    Chroma,
    FlatColour,
    Focus,
    GrabCut,
    Hint,
    Levels,
    Matte,
    Polygon,
    Rembg,
    as_matte,
    border_colours,
    register_matte,
)
from cutan.carve.framing import DropShadow, framed, nine_slice, open_frame
from cutan.carve.parts import Part, PartSet, PartSpec, split_parts
from cutan.carve.plate import FILLS, PlateQuality, plate
from cutan.carve.derive import paint_out
from cutan.carve.prop import STATE_SET, PropState, add_landmark, write_prop
from cutan.carve.provenance import frame_source, youtube_id
from cutan.carve.superres import (
    SUPERRES,
    RealESRGAN,
    Resample,
    SuperRes,
    as_superres,
    register_superres,
)

__all__ = [
    "MATTES",
    "SUPERRES",
    "CarveQuality",
    "Carving",
    "Chroma",
    "DropShadow",
    "Face",
    "FlatColour",
    "framed",
    "plate",
    "nine_slice",
    "open_frame",
    "Focus",
    "GrabCut",
    "Hint",
    "InsightFaceLocator",
    "Levels",
    "Matte",
    "MissingDependencyError",
    "FILLS",
    "Part",
    "PartSet",
    "PlateQuality",
    "PartSpec",
    "Polygon",
    "RealESRGAN",
    "Rembg",
    "Resample",
    "SuperRes",
    "as_matte",
    "as_superres",
    "border_colours",
    "carve",
    "carve_head",
    "check_requirements",
    "frame_source",
    "grab_frame",
    "load_rgb",
    "neck_cut",
    "pick_face",
    "register_matte",
    "register_superres",
    "split_parts",
    "PropState",
    "STATE_SET",
    "write_prop",
    "add_landmark",
    "paint_out",
    "youtube_id",
]
