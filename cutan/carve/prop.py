"""Write a carving (or a carving split into parts) as a library-ready prop folder.

The folder is the layout every ``an`` project store and the library read:
``prop.json`` (a :class:`~an.stage.props.PropDescriptor`) and ``parts/*.png``.
The descriptor's ``source`` is the carving's provenance, recipe and quality
included, so publishing it records the rights without a single flag::

    from an.library import open_library, publish_dir
    publish_dir(open_library("cutan"), folder, "prop.wall-clock", origin="carved")

(``an library publish <folder> prop.wall-clock --package cutan --origin carved``
from a shell.) One pixel of the carving is one view_box unit times ``unit``,
and each part declares its size, so the prop draws the same whatever the
resolution the art was carved at.

**Where a hand holds it.** ``landmarks=`` names points of the prop (a sabre's
grip and its tip, a mug's handle) in the source's pixels, the same frame as
``point``. Each is written as a bone with no slot, hung from the root: what
``an`` reads as a rig's named point (``an.stage.rig.rig_structure``'s
``anchors``), so a scene addresses it as ``<prop>@<name>`` (a joint's
``wheel@grip``), and a bone called :data:`GRIP` is where the hold verbs take
the prop by default (an#502). Two landmarks give an axis: ``grip`` and ``tip``
say which way the blade points from the hand. :func:`add_landmark` adds one to
a prop already written, under any of its bones (an eye on a head).

**A prop with states.** ``states=`` gives the base more drawings of the same
object, one per state (a book ``closed``, ``open``, a page mid-turn; a lamp
``off`` and ``on``), written as a swap set (``state_set``, default ``"state"``)
on the base slot, the carving itself being the ``state`` key (default
``"default"``). A scene changes it with ``{kind: set, target: book/body,
property: state, value: open}``. Each drawing is anchored at its own carving's
anchor, which lands on the root bone: carve every state with ``point=`` at the
same physical point (where a hand holds it, the hinge it opens about) and the
object stays put while its drawing changes. Each drawing keeps its own
provenance on its attachment, so a state carved from another frame, or another
video, is credited as such.

**Rights are never loosened by accident.** A descriptor with no ``source``
means "we made this" to ``an``, so a carving with no provenance is refused
unless the caller says the art is its own (``ours=True``). A ``source=`` that
would loosen the carving's licence class is refused unless ``relicense=``
says who decided and why (``an``'s own rule for relaxing rights); the
carving's source is kept beside it as ``extra.carved_from`` either way.
"""

from __future__ import annotations
from dol import atomic_write

from cutan.carve.files import save_png

import json
import math
import re
import warnings
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from an.ir.assets import AssetSource, license_class
from an.stage.props import PropDescriptor
from cutan.carve.core import Carving
from cutan.carve.parts import PartSet

__all__ = [
    "BASE_SLOT",
    "GRIP",
    "ROOT_BONE",
    "STATE_SET",
    "PropState",
    "add_landmark",
    "write_prop",
]

#: The bone every carved prop hangs from, at the carving's anchor.
ROOT_BONE: str = "root"
#: The slot of the base art (a single-part prop's only slot).
BASE_SLOT: str = "body"
#: The landmark a hand takes a prop by when a scene names no other (an's hold
#: verbs read a bone of this name; an#502).
GRIP: str = "grip"
#: The swap set a prop's ``states=`` are written as (``property: state`` in a scene).
STATE_SET: str = "state"
#: What a landmark's name may be: what a scene writes after ``@``
#: (``sabre@grip``), where ``u,v`` would be a fraction of the drawing instead.
_LANDMARK_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_.-]*")
#: How far outside the part a landmark may lie (a fraction of its larger side)
#: before it is called a slip (part pixels given where source pixels belong).
LANDMARK_MARGIN: float = 0.5

Point = tuple[float, float]


@dataclass(frozen=True)
class PropState:
    """One more drawing of a prop's base, for :func:`write_prop`'s ``states=``.

    ``art``: the carving (its ``anchor`` lands on the prop's root bone).
    ``unit``: view_box units per pixel of ``art``. Default: the prop's unit,
    corrected for a different super-resolution factor (``carving.scale``), so a
    drawing carved at the same source resolution draws at the same size; give
    it when the state was carved from a frame at another resolution or zoom.
    A bare :class:`~cutan.carve.Carving` in ``states=`` is ``PropState(art)``.
    """

    art: Carving
    unit: float | None = None


def _looser(new: AssetSource, old: AssetSource) -> bool:
    """Whether ``new``'s licence class is less restrictive than ``old``'s."""
    from an.library.rights import most_restrictive

    a, b = license_class(old), license_class(new)
    return a != b and most_restrictive([a, b]) == a


def _provenance(
    carving: Carving,
    source: AssetSource | None,
    *,
    ours: bool,
    relicense: Mapping[str, str] | None,
) -> AssetSource | None:
    prov = carving.provenance()
    if source is None:
        if prov is None and not ours:
            raise ValueError(
                "this carving has no provenance, and a prop with no source reads as art "
                "you made: pass source=frame_source(url, license=...) to carve(), or "
                "write_prop(..., source=...) here, or ours=True if the pixels are yours"
            )
        return prov
    extra = dict(source.extra or {})
    if prov is not None:
        extra["carve"] = prov.extra["carve"]
        original = carving.source
        extra["carved_from"] = original.model_dump(mode="json", exclude_none=True)
        if _looser(source, original):
            given = (
                {k: str(relicense.get(k) or "").strip() for k in ("by", "reason")}
                if relicense
                else {}
            )
            if not all(given.get(k) for k in ("by", "reason")):
                raise ValueError(
                    f"source= would loosen the carving's rights ({license_class(original)} "
                    f"to {license_class(source)}): pass relicense={{'by': ..., 'reason': ...}} "
                    "if that is a decision someone took"
                )
            extra["relicensed"] = given
    return source.model_copy(update={"extra": extra})


def _landmark_bones(
    carving: Carving,
    landmarks: Mapping[str, Point],
    *,
    unit: float,
    taken: set[str],
) -> list[dict[str, Any]]:
    """``landmarks`` (source pixels) as slotless bones hung from the root, in
    view_box units from the carving's anchor (where the root bone sits).

    >>> import numpy as np
    >>> img = np.full((60, 80, 3), 250, np.uint8); img[15:45, 20:60] = (30, 90, 200)
    >>> from cutan.carve import carve
    >>> part = carve(img, point=(30, 40))
    >>> _landmark_bones(part, {"grip": (30, 40), "tip": (55, 20)}, unit=0.5, taken={"root"})
    [{'name': 'grip', 'parent': 'root', 'x': 0.0, 'y': 0.0}, {'name': 'tip', 'parent': 'root', 'x': 12.5, 'y': -10.0}]
    """
    w, h = carving.size
    ax, ay = carving.anchor[0] * w, carving.anchor[1] * h
    bones = []
    for name, at in landmarks.items():
        name = str(name)
        if not _LANDMARK_NAME.fullmatch(name):
            raise ValueError(
                f"a landmark's name is what a scene writes after '@' (stu@hand_r, "
                f"sabre@grip): a letter or '_', then letters, digits, '_', '.', '-'; "
                f"not {name!r}"
            )
        if name in taken:
            raise ValueError(
                f"landmark {name!r} is already a bone of this prop (the root or a part)"
            )
        try:
            x, y = (float(v) for v in at)
            if not (math.isfinite(x) and math.isfinite(y)):
                raise ValueError
        except (TypeError, ValueError):
            raise ValueError(
                f"landmark {name!r}: a point is (x, y) in the source's pixels, finite, "
                f"not {at!r}"
            ) from None
        ((px, py),) = carving.to_part([(x, y)])
        slack = LANDMARK_MARGIN * max(w, h)
        if not (-slack <= px <= w + slack and -slack <= py <= h + slack):
            warnings.warn(
                f"landmark {name!r} at {(x, y)} (source px) lies far outside the part "
                f"(at {(round(px), round(py))} of its {w}x{h} px): a point in the "
                "part's pixels where the source's belong?",
                stacklevel=3,
            )
        taken.add(name)
        bones.append(
            {
                "name": name,
                "parent": ROOT_BONE,
                "x": round((px - ax) * unit, 3) + 0.0,
                "y": round((py - ay) * unit, 3) + 0.0,
            }
        )
    return bones


def write_prop(
    carved: Carving | PartSet,
    folder: str | Path,
    *,
    name: str | None = None,
    unit: float | None = None,
    max_side: float | None = None,
    display_name: str | None = None,
    source: AssetSource | None = None,
    ours: bool = False,
    relicense: Mapping[str, str] | None = None,
    landmarks: Mapping[str, Point] | None = None,
    states: Mapping[str, Carving | PropState] | None = None,
    state: str = "default",
    state_set: str = STATE_SET,
    overwrite: bool = False,
) -> PropDescriptor:
    """Write ``carved`` to ``folder`` as ``prop.json`` + ``parts/*.png``; return the descriptor.

    name: the prop's name (default: the folder's name)
    unit: view_box units per carved pixel (default 1); or ``max_side``: the
        unit that makes the longer side that many units (never above 1)
    source: overrides the carving's provenance (its recipe and quality are
        still recorded in ``extra.carve``, its source in ``extra.carved_from``)
    ours: the pixels are the caller's own art (a carving with no source)
    relicense: ``{"by": who, "reason": why}`` (both non-empty), required for a
        ``source`` that loosens the carving's licence class. Recorded in the
        descriptor's ``source.extra.relicensed``; ``an library publish`` does not
        read it, so say it again there (``relicense=``) when publishing.
    landmarks: named points of the prop in the source's pixels, each written
        as a slotless bone on the root: ``{"grip": (x, y), "tip": (x, y)}``
        (``grip``, :data:`GRIP`, is where a hand takes it). See the module
        docstring. They are points of the prop as a whole: on a split prop a
        landmark does not follow a part that turns (a grip on a moving lid).
    states: more drawings of the base, ``{name: carving or PropState}``,
        written as the swap set ``state_set`` on the base slot, with the
        carving itself as its ``state`` key (see the module docstring)

    A :class:`~cutan.carve.PartSet` is written with its carving's provenance:
    build one with :func:`~cutan.carve.split_parts` (its parts are cut from
    that carving) or :func:`~cutan.carve.framed`. A part whose pixels come from
    elsewhere carries its own ``source``, written on its attachment.

    The root bone sits at the carving's anchor, and the descriptor declares it
    the rig's ``origin``: the prop stands where it is put by its anchor, whatever
    other bones (parts, landmarks) it has. A split prop gets one bone per
    part, at its pivot, parented to the root, and one slot per part above the
    base, in the order the parts were listed. Nothing is written unless the
    whole descriptor is valid.
    """
    folder = Path(folder)
    if (folder / "prop.json").exists() and not overwrite:
        raise FileExistsError(
            f"{folder / 'prop.json'} exists; pass overwrite=True to replace it"
        )
    carving = carved.carving if isinstance(carved, PartSet) else carved
    w, h = carving.size
    if unit is None:
        unit = min(max_side / max(w, h), 1.0) if max_side else 1.0
    if unit <= 0:
        raise ValueError(f"unit must be positive, not {unit}")
    ax, ay = carving.anchor[0] * w, carving.anchor[1] * h
    prov = _provenance(carving, source, ours=ours, relicense=relicense)

    bones: list[dict[str, Any]] = [{"name": ROOT_BONE, "parent": None}]
    slots: list[dict[str, Any]] = []
    attachments: dict[str, dict] = {}
    images: dict[str, Any] = {}

    def attach(slot: str, bone: str, image, anchor, order: int, own=None) -> None:
        path = f"parts/{slot}.png"
        images[path] = image
        slots.append(
            {"name": slot, "bone": bone, "draw_order": order, "attachment": slot}
        )
        att: dict[str, Any] = {
            "path": path,
            "anchor": [float(anchor[0]), float(anchor[1])],
            "width": round(image.width * unit, 3),
            "height": round(image.height * unit, 3),
            "x": 0.0,
            "y": 0.0,
        }
        if isinstance(own, Mapping):
            own = AssetSource.model_validate(own)
        if own is not None and own != prov:  # pixels from another source (an#220)
            att["source"] = own.model_dump(mode="json", exclude_none=True)
        attachments[slot] = {slot: att}

    if isinstance(carved, PartSet):
        if carved.base is not None:
            attach(BASE_SLOT, ROOT_BONE, carved.base, carving.anchor, 0)
        for part in carved.parts:
            if part.name in (BASE_SLOT, ROOT_BONE):
                raise ValueError(
                    f"a part may not be called {part.name!r} (the prop's own)"
                )
            px, py = part.origin[0] + part.pivot[0], part.origin[1] + part.pivot[1]
            bones.append(
                {
                    "name": part.name,
                    "parent": ROOT_BONE,
                    "x": round((px - ax) * unit, 3),
                    "y": round((py - ay) * unit, 3),
                }
            )
            attach(
                part.name,
                part.name,
                part.image,
                part.anchor,
                part.draw_order,
                own=part.source,
            )
    else:
        attach(BASE_SLOT, ROOT_BONE, carving.image, carving.anchor, 0)
    asset_sets: dict[str, dict[str, str]] = {}
    derived_states: dict[str, Any] = {}
    if states:
        if BASE_SLOT not in attachments:
            raise ValueError(
                "states= are drawings of the base, and this part set has no base "
                "(every pixel went to a part)"
            )
        names = [state, *states]
        bad = [n for n in names if not _LANDMARK_NAME.fullmatch(n)]
        if bad or state in states:
            raise ValueError(
                f"state names must be identifiers and distinct from state={state!r}: "
                f"{bad or [state]}"
            )
        own = carving.provenance()
        keys = {state: BASE_SLOT}
        for sname, value in states.items():
            st = value if isinstance(value, PropState) else PropState(value)
            art = st.art
            if isinstance(art.meta.get("derived"), list):
                derived_states[sname] = art.meta["derived"]
            sunit = st.unit if st.unit is not None else unit * carving.scale / art.scale
            if sunit <= 0:
                raise ValueError(f"state {sname!r}: unit must be positive, not {sunit}")
            sprov = art.provenance()
            if sprov is None and not ours:
                raise ValueError(
                    f"state {sname!r} has no provenance: carve it with source=..., "
                    "or pass ours=True if the pixels are yours"
                )
            key = f"{BASE_SLOT}_{sname}"
            path = f"parts/{key}.png"
            images[path] = art.image
            att: dict[str, Any] = {
                "path": path,
                "anchor": [float(art.anchor[0]), float(art.anchor[1])],
                "width": round(art.image.width * sunit, 3),
                "height": round(art.image.height * sunit, 3),
                "x": 0.0,
                "y": 0.0,
            }
            if sprov is not None and sprov != own:
                att["source"] = sprov.model_dump(mode="json", exclude_none=True)
            attachments[BASE_SLOT][key] = att
            keys[sname] = key
        asset_sets[state_set] = keys
    if landmarks:
        bones += _landmark_bones(
            carving, landmarks, unit=unit, taken={b["name"] for b in bones}
        )

    doc = PropDescriptor.model_validate(
        {
            "name": name or folder.name,
            "display_name": display_name,
            "view_box": [0, 0, max(1, round(w * unit)), max(1, round(h * unit))],
            # the root bone: without it an's origin is the bones' extent centre,
            # which a part's pivot or a landmark would move
            "origin": [0.0, 0.0],
            "bones": bones,
            "slots": slots,
            "skins": {"default": {"name": "default", "slots": attachments}},
            "asset_sets": asset_sets,
            "source": prov.model_dump(mode="json", exclude_none=True) if prov else None,
            "metadata": {
                "carve": {
                    "mode": carving.mode,
                    "anchor": list(carving.anchor),
                    # a key starting with "_" is in-memory only (a plate's mask)
                    **{k: v for k, v in carving.meta.items() if not k.startswith("_")},
                    **({"derived_states": derived_states} if derived_states else {}),
                }
            },
        }
    )
    text = json.dumps(
        doc.model_dump(mode="json"), indent=2
    )  # fails before any file is written
    (folder / "parts").mkdir(parents=True, exist_ok=True)
    for path, image in images.items():
        save_png(image, folder / path)
    atomic_write(folder / "prop.json", text.encode("utf-8"))
    return doc


def add_landmark(
    folder: str | Path,
    name: str,
    at: Point,
    *,
    bone: str = ROOT_BONE,
    frame: str = "part",
    replace: bool = False,
) -> PropDescriptor:
    """Add the named point ``name`` under ``bone`` of the prop written in ``folder``.

    The point is a slotless bone, as :func:`write_prop`'s ``landmarks`` are, so a
    scene writes ``<prop>@<name>``.

    at: with ``frame="part"`` (default), ``(x, y)`` in the pixels of the image
        ``bone`` draws (``parts/<slot>.png``), as read off the file, **not** the
        source pixels :func:`write_prop` takes; with ``frame="bone"``, view_box
        units from ``bone`` itself. On a prop with states the pixels are those of
        the drawing it shows by default.
    bone: the bone it is placed from and recorded under. The point **turns with
        that part only in a rig with** ``nesting: "bones"``; in the default flat
        nesting, which :func:`write_prop` writes, it stays put on the prop (a
        warning says so).
    replace: move an existing point of that name (never a bone that draws, or
        that other bones hang from)

    Only the ``bones`` list of ``prop.json`` changes, and only if the result is a
    valid prop.

    >>> import numpy as np, tempfile
    >>> img = np.full((60, 80, 3), 250, np.uint8); img[15:45, 20:60] = (30, 90, 200)
    >>> from cutan.carve import carve
    >>> folder = Path(tempfile.mkdtemp()) / "mug"
    >>> _ = write_prop(carve(img, point=(30, 40)), folder, ours=True)
    >>> doc = add_landmark(folder, "rim", (0.0, 0.0), frame="bone")
    >>> [(b.name, b.parent) for b in doc.bones]
    [('root', None), ('rim', 'root')]
    """
    path = Path(folder) / "prop.json"
    raw = json.loads(path.read_text(encoding="utf-8"))
    doc = PropDescriptor.model_validate(raw)
    bones = {b.name: b for b in doc.bones}
    if not _LANDMARK_NAME.fullmatch(name):
        raise ValueError(
            "a landmark's name is a letter or '_', then letters, digits, '_', '.', "
            f"'-'; not {name!r}"
        )
    if bone not in bones:
        raise ValueError(f"no bone {bone!r} in {path}: {sorted(bones)}")
    if name in bones:
        drawing = {slot.bone for slot in doc.slots}
        if (
            name == bone
            or name in drawing
            or any(b.parent == name for b in bones.values())
        ):
            raise ValueError(f"{name!r} is a bone of this prop, not a landmark")
        if not replace:
            raise ValueError(f"landmark {name!r} exists; pass replace=True to move it")
    try:
        x, y = (float(v) for v in at)
        if not (math.isfinite(x) and math.isfinite(y)):
            raise ValueError
    except (TypeError, ValueError):
        raise ValueError(
            f"landmark {name!r}: a point is two finite numbers (x, y), not {at!r}"
        ) from None
    if frame == "part":
        x, y = _from_part_pixels(doc, Path(folder), bones[bone], (x, y))
    elif frame != "bone":
        raise ValueError(f"frame is 'part' or 'bone', not {frame!r}")
    point = {
        "name": name,
        "parent": bone,
        "x": round(x, 3) + 0.0,
        "y": round(y, 3) + 0.0,
    }
    # the file as written, with one bone more: re-dumping the model would stamp
    # defaults (and a newer schema version) onto a prop that never said them
    kept = [b for b in raw.get("bones") or [] if b.get("name") != name]
    if not raw.get("bones"):  # the model's default root, now that there is a list
        kept = [b.model_dump(mode="json") for b in doc.bones]
    edited = {**raw, "bones": [*kept, point]}
    valid = PropDescriptor.model_validate(edited)
    if bone != doc.bones[0].name and getattr(doc, "nesting", None) != "bones":
        warnings.warn(
            f"this prop's nesting is flat: {name!r} is placed on {bone!r}'s art but "
            "does not turn with that part",
            stacklevel=2,
        )
    atomic_write(path, json.dumps(edited, indent=2).encode("utf-8"))
    return valid


def _from_part_pixels(doc: PropDescriptor, folder: Path, bone, at: Point) -> Point:
    """``at``, a pixel of the image ``bone`` draws, in view_box units from ``bone``,
    by ``an``'s own rules for which drawing shows and how large it is."""
    from an.stage.rig import attachment_box, drawn_attachment
    from PIL import Image, UnidentifiedImageError

    def refuse(why: str):
        raise ValueError(
            f"{why}: give the point in view_box units from {bone.name!r} with "
            "frame='bone'"
        )

    slots = [s for s in doc.slots if s.bone == bone.name]
    own = [s for s in slots if s.name == bone.name] or slots
    if len(own) != 1:
        refuse(f"bone {bone.name!r} draws {len(own)} parts, not one image")
    if (bone.rotation_deg, bone.scale_x, bone.scale_y) != (0.0, 1.0, 1.0):
        refuse(f"bone {bone.name!r} is turned or scaled at rest")
    skin = doc.skins.get("default") or next(iter(doc.skins.values()), None)
    drawn = drawn_attachment(doc, skin, own[0]) if skin else None
    if drawn is None:
        refuse(f"slot {own[0].name!r} has no drawing")
    _, attachment = drawn
    try:
        with Image.open(folder / attachment.path) as image:
            pixels_w, pixels_h = image.size
    except (OSError, UnidentifiedImageError):
        refuse(f"{attachment.path!r} is not an image whose pixels can be read")
    width, height = attachment_box(
        attachment.width, attachment.height, (pixels_w, pixels_h)
    )
    px, py = at
    slack = LANDMARK_MARGIN * max(pixels_w, pixels_h)
    if not (-slack <= px <= pixels_w + slack and -slack <= py <= pixels_h + slack):
        warnings.warn(
            f"{at} lies far outside {attachment.path} ({pixels_w}x{pixels_h} px): a "
            "point in the source's pixels where the part's belong?",
            stacklevel=3,
        )
    anchor_x, anchor_y = attachment.anchor
    return (
        attachment.x + (px / pixels_w - anchor_x) * width,
        attachment.y + (py / pixels_h - anchor_y) * height,
    )
