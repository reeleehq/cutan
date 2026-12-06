"""User-facing character CLI subcommands.

Wired into the top-level ``an`` dispatcher via ``character_*`` dispatch-friendly
functions in :mod:`an.tools`. Each function here takes plain strings/bools
and returns a string for terminal display.

Subcommands (used as ``an character <verb> ...``):

- ``new``       — generate a fresh character from DiceBear or fallback art.
- ``add-views`` — give an offline character its turnaround (an#197).
- ``set-part`` — one attachment drawn by a picture instead of the factory's SVG (cutan#92).
- ``from-sheet`` — a reference sheet carved onto a character's attachments (cutan#128).
- ``add-half-lid`` — a HALF eyelid drawing from the rig's own lid art (cutan#65).
- ``mouths``    — regenerate the 9-shape default mouth set.
- ``validate``  — completeness check.
- ``capabilities`` — what it affords, and per aspect which methods apply (an#248).
- ``silhouette``— rasterize silhouettes; for two characters, also IoU.
- ``preview``   — open an HTML viewer cycling visemes + idle animation.
"""

from __future__ import annotations

import json
import shutil
import tempfile
import textwrap
from pathlib import Path
from typing import Any

from an.cli_status import failed
from cutan.characters.descriptor_io import (
    descriptor_path,
    load_descriptor,
    validate_raw,
    write_descriptor,
)
from cutan.characters.patterns import resolve_tile_paths
from cutan.characters.factory import DFLT_HAIR_LENGTH, DFLT_HAIR_STYLE
from cutan.characters.factory import new_character as _new_character
from cutan.characters.validate import format_report as _format_report
from cutan.characters.validate import render_contract as _render_contract
from cutan.characters.validate import validate_character as _validate_character
from cutan.characters.mouth_set import write_default_mouths
from cutan.characters.dicebear import (
    DICEBEAR_DEFAULT_STYLE,
    DICEBEAR_STYLES,
)


def _resolve_target(out_dir: str | None) -> Path:
    if out_dir:
        return Path(out_dir)
    return Path.cwd() / "assets" / "characters"


def new(
    name: str,
    out_dir: str = "",
    seed: str = "",
    style: str = DICEBEAR_DEFAULT_STYLE,
    voice_ref: str = "",
    offline: bool = False,
    acknowledge_attribution: bool = False,
    overwrite: bool = False,
    mouth_variants: str = "happy,sad",
    palette: str = "",
    build: str = "regular",
    head_scale: float = 1.0,
    hat: str = "none",
    sash: bool = False,
    views: bool = True,
    hair_style: str = DFLT_HAIR_STYLE,
    hair_length: str = DFLT_HAIR_LENGTH,
    feet_origin: bool = True,
    clothing_pattern: str = "",
) -> str:
    """Create a new character at ``out_dir``/``name``.

    name: character id (used as the directory name and descriptor 'name')
    out_dir: parent directory; defaults to ./assets/characters
    seed: deterministic seed for DiceBear; defaults to ``name``
    style: DiceBear style. The default is CC0 — no attribution duty. Some styles
        are CC BY 4.0 and oblige whoever ships the video to credit the artist;
        those need --acknowledge-attribution. Run `an credits <project>` to see
        what a project owes.
    voice_ref: voice id stored in the descriptor's ``voice_ref`` field
    offline: skip DiceBear and use the deterministic geometric fallback
    acknowledge_attribution: accept the attribution duty of a CC BY style
    overwrite: replace an existing directory at the target
    mouth_variants: comma-separated mouth forms to draw as `viseme@<form>`
        sets (an#98) — a form an expression preset prefers (happy, sad, angry,
        surprised, afraid, disgusted); "" for the neutral set only
    palette: colours by StylePack role, "skin=#f1c9a5,clothing=#2e7d4f" (or a
        JSON object); roles: skin, hair, clothing, leg, accessory
    build: body proportions — regular, squat (round body, short legs), tall,
        stick (small blocky body, stick limbs)
    head_scale: the head and its whole face scaled together (1.0 = regular)
    hat: none, cap, beanie, bowler or bicorne (offline head only), in the
        accessory colour, worn above the brows so expressions read (a hat that
        cannot clear them on a very small head is recorded, and
        `an character capabilities` says the brows cannot act)
    hair_style: peak (the default), bald, bun or curly (offline head only),
        in the hair colour
    hair_length: short (the default), medium (to the jaw) or long (past the
        chin) (offline head only); bald takes short
    sash: a diagonal band across the torso, in the accessory colour
    clothing_pattern: a print on the clothing (torso in every view, sleeves):
        stripes, check or floral, with colours and scale as
        "floral:base=#e8735a,motif=#ffffff,leaf=#2f6b3a,scale=1" (base is the
        clothing colour; none, the default, is a flat fill); or your own tile,
        "tile:image=tile.png,scale=1" (a PNG up to 32 px a side and 3 KB; its
        pixels are drawn as vectors, and its bytes are recorded in the descriptor)
    views: draw the turnaround — back, side (a profile facing right) and
        three_quarter beside the front, as a `view` swap set (offline head
        only), so `play: turn` can turn the character (an#197)
    feet_origin: put the stage point at the feet (the rig's root bone), so
        `stage.at` is where the character stands and every build placed at one
        y stands on one floor line (an#285). On by default; --no-feet-origin
        places it by the middle of its bones, as characters made before were
        (convert one of those with `an character feet-origin`)
    """
    target = _resolve_target(out_dir)
    target.mkdir(parents=True, exist_ok=True)
    try:
        variants = _parse_variants(mouth_variants)
        palette_map = _parse_palette(palette)
    except ValueError as e:
        return failed(str(e))
    if style not in DICEBEAR_STYLES:
        return failed(
            f"unknown DiceBear style: {style!r}. Known: {', '.join(DICEBEAR_STYLES)}"
        )
    try:
        desc = _new_character(
            target,
            name=name,
            seed=seed or None,
            style=style,
            voice_ref=voice_ref or None,
            use_dicebear=not offline,
            acknowledge_attribution=acknowledge_attribution,
            overwrite=overwrite,
            mouth_variants=variants,
            palette=palette_map,
            build=build,
            head_scale=head_scale,
            hat=hat,
            sash=sash,
            views=views,
            hair_style=hair_style,
            hair_length=hair_length,
            feet_origin=feet_origin,
            clothing_pattern=resolve_tile_paths(clothing_pattern or None),
        )
    except ValueError as e:
        # A licence refusal is a message for a human, not a traceback. The
        # sibling branch above already returns its rejection as a string; a
        # gate added below the CLI without a flag above it made every CC BY
        # style unreachable AND ugly.
        return failed(str(e))
    doc = json.loads(desc.read_text(encoding="utf-8"))
    note = (
        "; no views: a DiceBear head's face is baked, so its back and profile "
        "cannot be drawn (use --offline to turn it)"
        if views and not offline and "view" not in doc.get("asset_sets", {})
        else ""
    )
    from cutan.characters.factory import stage_extent
    from cutan.characters.schema import CharacterDescriptor
    from an.ir.migrate import migrate

    ext = stage_extent(validate_raw(doc))
    note += (
        f"; stands {ext['height']:g} px tall at stage.scale 1 — its top "
        f"{ext['top']:g} px above its stage point, its feet {ext['feet']:g} px below"
    )
    from cutan.characters.brows import BROWS_FEATURE, brow_cover

    # derived from the knobs and the recorded seat (an#284), plus any override
    covers = dict(doc.get("occluded") or {})
    derived = brow_cover(validate_raw(doc))
    if derived:
        covers.setdefault(BROWS_FEATURE, derived)
    for feature, cover in covers.items():
        note += (
            f"; {cover} covers the {feature}, so expressions cannot act with them "
            "(see `an character capabilities`)"
        )
    return f"created character at {desc.parent} (descriptor: {desc.name}){note}"


def mouths(
    name: str,
    out_dir: str = "",
    palette: str = "",
    variants: str = "happy,sad",
) -> str:
    """Regenerate the default 9-shape mouth set for ``name``, plus its
    `viseme@<form>` variants, and declare them in the descriptor.

    Useful when you want to reset a character's mouth art to the offline
    fallback (e.g. after experimenting with hand-drawn mouths), or to give a
    pre-an#98 character the variant sets its expressions prefer.

    name: character id
    out_dir: parent directory; defaults to ./assets/characters
    palette: optional JSON string to override colors, e.g. '{"lip":"#a44"}'
    variants: comma-separated mouth forms (see `an character new`); "" = none
    """

    char_dir = _resolve_target(out_dir) / name
    target = char_dir / "parts" / "mouth"
    palette_dict: dict[str, str] | None = None
    if palette:
        try:
            palette_dict = json.loads(palette)
        except json.JSONDecodeError as e:
            return failed(f"invalid palette JSON: {e}")
    try:
        variant_map = _parse_variants(variants)
    except ValueError as e:
        return failed(str(e))
    from cutan.characters.factory import recording_drawn

    with recording_drawn(char_dir):
        written = write_default_mouths(
            target, palette=palette_dict, variants=variant_map
        )
        _stamp_mouths(char_dir, written, variant_map)
    return f"wrote {len(written)} mouth shapes to {target}"


def _stamp_mouths(char_dir: Path, written: list, variant_map) -> None:
    """Size, declare and stamp the mouths just drawn for the character at ``char_dir``."""
    if descriptor_path(char_dir).is_file():
        from cutan.characters.factory import (
            declare_mouth_variants,
            scale_part_files,
            stamp_factory_parts,
        )

        desc = load_descriptor(char_dir)
        # A rig drawn with a head scale gets its mouths at the face's size.
        scale_part_files(written, float(desc.metadata.get("head_scale") or 1.0))
        if variant_map:
            declare_mouth_variants(desc, variant_map)
            write_descriptor(char_dir, desc)
        # The factory drew these bytes just now: stamp them, so they stay the
        # factory's cc0 work in the asset library and in `an credits` (an#249).
        stamp_factory_parts(
            char_dir, {Path(w).relative_to(char_dir).as_posix() for w in written}
        )


def add_gaze(name: str, out_dir: str = "", overwrite_eyes: bool = False) -> str:
    """Give ``name`` the eye stack (an#99): sclera and pupil slots under each
    lid, a filled closed lid, and the ``gaze_travel`` clamp — so `gaze_x` /
    `gaze_y` and the ambient saccades move its pupils. The expand step for a
    character made before Wave 6; idempotent on one that has it.

    name: character id
    out_dir: parent directory; defaults to ./assets/characters
    overwrite_eyes: replace hand-drawn eye parts with the synthesized outline
        and filled lid (refused otherwise — a promoted rig's eyes are not the
        factory's to redraw)
    """
    from cutan.characters.factory import add_gaze as _add_gaze

    char_dir = _resolve_target(out_dir) / name
    if not (char_dir / "character.json").is_file():
        return failed(f"no character at {char_dir}")
    try:
        desc = _add_gaze(char_dir, overwrite_eyes=overwrite_eyes)
    except ValueError as e:
        return failed(str(e))
    return f"added the eye stack to {desc.parent} (descriptor: {desc.name})"


def add_half_lid(
    name: str, out_dir: str = "", fraction: float = 0.5, overwrite: bool = False
) -> str:
    """Give ``name`` a HALF eyelid drawing (cutan#65), made from its own OPEN and
    CLOSED lid art: the closed lid cut to its top ``fraction``, under the open
    eye's outline. A partial lid (`lid_open` between -0.35 and -0.85: a squint,
    suspicion, annoyance) then narrows the eyes instead of showing them open.

    name: character id
    out_dir: parent directory; defaults to ./assets/characters
    fraction: how much of the eye the half lid covers, from the top
    overwrite: replace a HALF lid someone drew (refused otherwise)
    """
    from cutan.characters.lids import HalfLidError
    from cutan.characters.lids import add_half_lid as _add_half_lid

    char_dir = _resolve_target(out_dir) / name
    if not (char_dir / "character.json").is_file():
        return failed(f"no character at {char_dir}")
    try:
        _add_half_lid(char_dir, fraction=fraction, overwrite=overwrite)
    except (HalfLidError, OSError) as e:
        return failed(str(e))
    return f"added a HALF eyelid drawing to {char_dir}"


def set_part(name: str, attachment: str, file: str, out_dir: str = "") -> str:
    """Draw one attachment of ``name`` with a picture instead of the factory's SVG
    (cutan#92): a painted or generated part (PNG/WebP/JPEG with alpha) takes the
    place of ``parts/<attachment>.svg``, in the box the attachment declared. The
    old drawing, its colour roles and its pinned source are dropped.

    name: character id
    attachment: the attachment's name (``head``), or ``slot/name`` when several slots share it
    file: the picture
    out_dir: parent directory; defaults to ./assets/characters
    """
    from cutan.characters.set_part import SetPartError
    from cutan.characters.set_part import set_part as _set_part

    char_dir = _resolve_target(out_dir) / name
    if not (char_dir / "character.json").is_file():
        return failed(f"no character at {char_dir}")
    try:
        done = _set_part(char_dir, attachment, file)
    except (SetPartError, OSError, ValueError) as e:
        return failed(str(e))
    note = (
        f"; still the factory's drawings, derived from it: {', '.join(done.derived)}"
        if done.derived
        else ""
    )
    return f"{attachment!r} of {name!r} is now drawn by {Path(file).name}{note}"


def from_sheet(name: str, sheet: str, recipe: str, out_dir: str = "") -> str:
    """Draw attachments of ``name`` from regions of a reference sheet (cutan#128):
    each region is carved (``cutan.carve``) and set like ``set-part``; the quality
    warnings of every part are printed. Needs ``pip install "cutan[carve]"``.

    name: character id (a factory character: ``an character new``)
    sheet: the reference sheet picture
    recipe: a JSON file (``cutan.carve.sheet.load_recipe``) ``{"source": {"url": ..., "license": ...} | null, "ours": false, "unit": null,
        "parts": [{"attachment": "head", "crop": [x0, y0, x1, y1], "carve": {"matte": ..., "point": [x, y]}, "split": {"arm": {"mask": [[x, y], ...], "pivot": [x, y]}}}]}``;
        ``unit`` is view-box units per sheet pixel (parts keep their relative scale); ``split`` lifts moving parts off the carving;
        ``source`` is ``frame_source``'s arguments; a sheet with neither a source nor ``"ours": true`` is refused
    out_dir: parent directory; defaults to ./assets/characters
    """
    from cutan.carve import MissingDependencyError
    from cutan.carve.sheet import load_recipe, sheet_to_package
    from cutan.characters.set_part import SetPartError

    char_dir = _resolve_target(out_dir) / name
    if not (char_dir / "character.json").is_file():
        return failed(f"no character at {char_dir}")
    try:
        loaded = load_recipe(json.loads(Path(recipe).read_text(encoding="utf-8")))
        report = sheet_to_package(sheet, char_dir=char_dir, **loaded._asdict())
    except (
        SetPartError,
        MissingDependencyError,
        OSError,
        ValueError,
        KeyError,
        TypeError,
    ) as e:
        return failed(f"{type(e).__name__}: {e}")
    return report.format()


def add_views(name: str, out_dir: str = "") -> str:
    """Give ``name`` its turnaround (an#197): back, side and three-quarter head
    and torso art, a `view` swap set, and a pose per view — so `play: turn`
    and `set <name> view <key>` turn it. The expand step for an offline
    character made before views; idempotent. Refused for a DiceBear head or a
    hand-drawn rig, whose views are an illustrator's to draw.

    name: character id
    out_dir: parent directory; defaults to ./assets/characters
    """
    from cutan.characters.factory import add_views as _add_views

    char_dir = _resolve_target(out_dir) / name
    if not (char_dir / "character.json").is_file():
        return failed(f"no character at {char_dir}")
    try:
        desc = _add_views(char_dir)
    except ValueError as e:
        return failed(str(e))
    return f"added the views to {desc.parent} (descriptor: {desc.name})"


def add_forearms(name: str, out_dir: str = "", elbow_at: float = 0.5) -> str:
    """Split ``name``'s arms at the elbow and give them hands (cutan#104): a
    forearm and a hand on each side, with the bones `forearm_l/r` and `hand_l/r`
    and `nesting: bones`, so a forearm follows its upper arm and a `pin` or
    `pull` can drag a hand (`ned/hand_r@hand_r`) to a prop's grip. At rest the
    arm looks as it did. Opt-in; a character made before keeps its one-piece
    arms. An arm the factory drew is split by the factory; a carved rig's
    one-stroke raster arms are cut across the stroke instead, with a cap of the
    stroke's ink on the elbow and a `hand_*` bone at the stroke's end
    (`cutan.characters.carved_arms`, cutan#208). Idempotent. Run
    `an character add-limits` afterwards for the elbow's range.

    name: character id
    out_dir: parent directory; defaults to ./assets/characters
    elbow_at: where the elbow sits on the arm, 0.1 (at the shoulder) to 0.9
    """
    from cutan.characters.carved_arms import has_raster_arms, split_carved_arms
    from cutan.characters.descriptor_io import load_descriptor
    from cutan.characters.factory import add_forearms as _add_forearms

    char_dir = _resolve_target(out_dir) / name
    if not (char_dir / "character.json").is_file():
        return failed(f"no character at {char_dir}")
    try:
        if has_raster_arms(load_descriptor(char_dir)):
            report = split_carved_arms(char_dir, elbow_at=elbow_at)
            if report.already_split:
                return f"{char_dir} is already split at the elbow: nothing changed"
            moved = "".join(
                f"\n  bone {bone!r} moved from under {old!r} to under {new!r}, at the same place "
                "(a swap pose hides the part it would draw inside); tween it with that part"
                for bone, old, new in report.hoisted
            )
            desc = report.descriptor
            return (
                f"split the carved arms of {desc.parent} (descriptor: {desc.name}); the rig "
                f"now nests by bones, so its part paths move under the torso ({name}/arm_r is "
                f"{name}/torso/arm_r, the forearm {name}/torso/arm_r/forearm_r, {name}/head "
                f"{name}/torso/head){moved}"
            )
        desc = _add_forearms(char_dir, elbow_at=elbow_at)
    except ValueError as e:
        return failed(str(e))
    return f"split the arms of {desc.parent} (descriptor: {desc.name})"


def add_limits(
    name: str, out_dir: str = "", style: str = "", overwrite: bool = False
) -> str:
    """Give ``name`` hinge limits on its bones, by part type (cutan#104): the
    neck, the shoulders (and the elbows and wrists of a split arm) turn only
    through a range, which bounds the solver wherever a shot pins or pulls a
    part. Opt-in; a character made before keeps its bones as they are. Idempotent.

    name: character id
    out_dir: parent directory; defaults to ./assets/characters
    style: a shipped style whose `joints.limits` replace the genre's ranges
        (`marionette` is loose)
    overwrite: replace ranges the bones already carry (kept otherwise)
    """
    from cutan.characters.factory import add_limits as _add_limits

    char_dir = _resolve_target(out_dir) / name
    if not (char_dir / "character.json").is_file():
        return failed(f"no character at {char_dir}")
    try:
        desc = _add_limits(char_dir, style=style or None, overwrite=overwrite)
    except ValueError as e:
        return failed(str(e))
    return f"wrote hinge limits on {desc.parent} (descriptor: {desc.name})"


def feet_origin(name: str, out_dir: str = "", undo: bool = False) -> str:
    """Make an existing character stand on its feet (an#285): its stage point
    (`stage.at`) becomes where its feet are, as for a character `an character
    new` makes now. Existing characters are never converted implicitly; this
    moves the character in scenes made before, and prints by how much.

    name: character id
    out_dir: parent directory; defaults to ./assets/characters
    undo: go back to placing it by the middle of its bones
    """
    from cutan.characters.factory import stand_on_feet

    char_dir = _resolve_target(out_dir) / name
    if not (char_dir / "character.json").is_file():
        return failed(f"no character at {char_dir}")
    try:
        moved = stand_on_feet(char_dir, undo=undo)
    except ValueError as e:
        return failed(str(e))
    feet = moved["after"]["feet"]
    where = "its feet" if not feet else f"{feet:g} px above its feet"
    shift = moved["shift"]
    keep = (
        "nothing moved (it already stood there)"
        if not shift
        else f"to keep it where it stood in a scene made before, add {shift:g} x "
        "its stage.scale to its stage.at y"
    )
    return f"{name}: its stage point is now {where}; {keep}"


def _parse_palette(spec: str) -> dict[str, str]:
    """``"skin=#f1c9a5,clothing=#2e7d4f"`` (or a JSON object) → ``{role: colour}``.

    >>> _parse_palette("skin=#f1c9a5, clothing=#2e7d4f")
    {'skin': '#f1c9a5', 'clothing': '#2e7d4f'}
    >>> _parse_palette('{"hair": "#111111"}')
    {'hair': '#111111'}
    """
    spec = spec.strip()
    if not spec:
        return {}
    if spec.startswith("{"):
        try:
            out = json.loads(spec)
        except json.JSONDecodeError as e:
            raise ValueError(f"invalid palette JSON: {e}") from None
        if not isinstance(out, dict):
            raise ValueError("a palette is an object of role -> colour")
        return {str(k): str(v) for k, v in out.items()}
    out: dict[str, str] = {}
    for item in spec.split(","):
        role, sep, colour = item.partition("=")
        if not sep:
            raise ValueError(f"palette entry {item.strip()!r} is not role=#rrggbb")
        out[role.strip()] = colour.strip()
    return out


def _parse_variants(spec: str) -> dict[str, float]:
    """``"happy,sad"`` → ``{form: smile offset}``; unknown forms are refused."""
    from cutan.characters.mouth_set import DEFAULT_MOUTH_VARIANTS
    from cutan.expression.presets import PRESETS

    forms = [f.strip().lower() for f in spec.split(",") if f.strip()]
    known = {p.mouth_form for p in PRESETS.values() if p.mouth_form}
    out: dict[str, float] = {}
    for form in forms:
        if form not in known:
            raise ValueError(
                f"unknown mouth form {form!r}; the presets prefer: {', '.join(sorted(known))}"
            )
        out[form] = DEFAULT_MOUTH_VARIANTS.get(form, _VARIANT_SMILE.get(form, 0.0))
    return out


#: Corner upturn per mouth form for the forms without a default variant
#: (art direction; the same knob `DEFAULT_MOUTH_VARIANTS` sets for happy, sad and angry).
_VARIANT_SMILE: dict[str, float] = {
    "surprised": 0.0,
    "afraid": -0.15,
    "disgusted": -0.3,
}


def validate(name: str, out_dir: str = "") -> str:
    """Validate a character's directory structure and descriptor.

    name: character id
    out_dir: parent directory; defaults to ./assets/characters
    """
    target = _resolve_target(out_dir) / name
    report = _validate_character(target, name=name)
    text = _format_report(report, name=name)
    return text if report.passed else failed(text)  # exit 1 on FAILED (an#480)


def capabilities(
    name: str, out_dir: str = "", as_json: bool = False, style: str = ""
) -> str:
    """What a character affords, and per aspect which methods apply and what the rest lack.

    The affordances are derived from ``character.json`` and the art files
    present (ADR 0002 decision 2), with the declared overrides it used; per
    aspect (``locomotion``, ``speech``, …) the method the default chain picks,
    the methods that apply, and for each other method the missing capabilities
    with the remedy that would add them. With ``style``, each aspect also says
    what it resolves to under that style's policy (cutan#9, an#273): a South
    Park character with legs bounces, a Reiniger silhouette mimes.

    name: character id
    out_dir: parent directory; defaults to ./assets/characters
    as_json: print the answer as JSON (what the MCP surface returns)
    style: a style spec's name (``python -m cutan.styles`` lists them) or path
    """
    from an.capabilities import art_in_dir
    from an.genres import load
    from an.semantic.describe import describe_asset, format_description

    load()
    target = _resolve_target(out_dir) / name
    descriptor = target / "character.json"
    if not descriptor.is_file():
        raise FileNotFoundError(
            f"no character.json under {target}; pass out_dir= the folder holding "
            f"{name!r} (default ./assets/characters)"
        )
    doc = json.loads(descriptor.read_text(encoding="utf-8"))
    art = art_in_dir(target, exclude=(descriptor.name,))
    policy, label = _style_policy(style) if style else (None, "the policy")
    described = describe_asset(doc, art, policy=policy)
    if style:
        described["style"] = label
    if as_json:
        return json.dumps(described, indent=2, sort_keys=True)
    return format_description(described, name=name, policy_label=label)


def _style_policy(style: str) -> tuple[Any, str]:
    """``(policy, label)`` of a style spec (a name, a path): its checked
    ``policy`` block and the name it goes by. The core's ``describe_asset``
    resolves every aspect under it (an#348), by the compiler's precedence."""
    from cutan.styles import check_policy, resolve_style_spec

    spec = resolve_style_spec(style)
    label = spec.get("style") or style
    return check_policy(spec.get("policy"), where=f"style {label!r}"), label


def silhouette(
    name: str,
    other: str = "",
    out_dir: str = "",
    output: str = "",
    size: int = 512,
) -> str:
    """Render a black silhouette for ``name`` (and optionally compare to ``other``).

    The silhouette is the figure as the stage draws it (build, head scale, hat:
    an#272), tinted black on white. When two names are given, prints both
    silhouettes' paths and an IoU score (0..1; lower means more visually
    distinct). Nothing is written into a character's folder, so a later
    ``an library publish`` never ships a silhouette.

    name: character id
    other: optional second character to compare against
    out_dir: parent directory; defaults to ./assets/characters
    output: output PNG path (one name only); defaults to the project's
        artifacts/silhouettes/<name>.png
    size: square output size in pixels (default 512)
    """
    from cutan.characters.silhouette import (
        compare_silhouettes,
        render_character_silhouettes,
    )

    base = _resolve_target(out_dir)
    names = [name, other] if other else [name]
    for n in names:
        if not (base / n / "character.json").is_file():
            raise FileNotFoundError(base / n / "character.json")
    target = _silhouette_dir(base)
    paths = render_character_silhouettes(
        {n: base / n for n in names}, target, size=size
    )
    if output and not other:
        Path(output).parent.mkdir(parents=True, exist_ok=True)
        paths[name] = Path(shutil.move(str(paths[name]), output))
    if not other:
        return f"silhouette: {paths[name]}"
    score = compare_silhouettes(paths[name], paths[other], size=(size, size))
    verdict = (
        "very similar (consider redesigning)"
        if score >= 0.75
        else "moderately similar"
        if score >= 0.5
        else "distinct"
    )
    return (
        f"silhouettes:\n"
        f"  {name}: {paths[name]}\n"
        f"  {other}: {paths[other]}\n"
        f"  IoU: {score:.3f} — {verdict}"
    )


#: Where silhouettes go, under the project the characters belong to (never a
#: character's own folder: that folder is the published asset, an#272).
SILHOUETTE_ARTIFACTS: tuple[str, ...] = ("artifacts", "silhouettes")


def _silhouette_dir(characters_dir: Path) -> Path:
    """``<project>/artifacts/silhouettes`` for a project's ``assets/characters``;
    else a folder in the system temp dir."""
    if characters_dir.name == "characters" and characters_dir.parent.name == "assets":
        return characters_dir.parent.parent.joinpath(*SILHOUETTE_ARTIFACTS)
    return Path(tempfile.gettempdir()).joinpath("an", *SILHOUETTE_ARTIFACTS)


def preview(
    name: str,
    out_dir: str = "",
    open_browser: bool = False,
) -> str:
    """Render a small HTML viewer that previews all visemes + idle animation.

    The page includes the head SVG, cycles through ``mouth_a … mouth_x``
    once a second, and shows a ±2 px sine-wave breath on the head. Useful
    for eyeballing a character's mouth set before integrating into the
    main runtime.

    name: character id
    out_dir: parent directory; defaults to ./assets/characters
    open_browser: also open the file in the default browser
    """
    target = _resolve_target(out_dir) / name
    if not target.exists():
        return failed(f"no such character: {target}")
    html_path = _write_preview_html(target, name=name)
    if open_browser:
        import webbrowser

        webbrowser.open(f"file://{html_path}")
    return f"preview: {html_path}"


_PREVIEW_TEMPLATE = textwrap.dedent(
    """\
    <!doctype html><html><head><meta charset="utf-8">
    <title>{name} — an character preview</title>
    <style>
      :root {{ color-scheme: dark; }}
      body {{
        font-family: -apple-system, system-ui, sans-serif;
        background: #1a1d21; color: #d8dae0;
        margin: 0; padding: 24px; display: grid; gap: 24px;
        grid-template-columns: 320px 1fr;
      }}
      h1, h2, h3 {{ font-weight: 500; margin: 0 0 8px; }}
      .panel {{
        background: #23262b; border-radius: 8px; padding: 16px;
        border: 1px solid #2f333a;
      }}
      .stage {{
        background: #0f1115; border-radius: 8px; min-height: 480px;
        display: grid; place-items: center; padding: 24px;
      }}
      .head-wrap {{ width: 320px; height: 320px; position: relative; }}
      .head-wrap img {{ width: 100%; height: 100%; }}
      .mouth-overlay {{
        position: absolute; left: 50%; top: 60%; transform: translate(-50%, -50%);
        width: 96px; height: 48px;
      }}
      .mouth-overlay img {{ width: 100%; height: 100%; }}
      .grid {{
        display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px;
      }}
      .swatch {{
        background: #15171a; border: 1px solid #2f333a; border-radius: 6px;
        padding: 8px; text-align: center;
      }}
      .swatch img {{ width: 64px; height: 32px; }}
      code {{ background: #15171a; padding: 1px 6px; border-radius: 4px; }}
      .meta {{ font-size: 12px; color: #8a909a; }}
    </style>
    </head>
    <body>
    <div class="panel">
      <h1>{name}</h1>
      <p class="meta">{display_name}</p>
      <h3>Viseme set</h3>
      <div class="grid">
        {viseme_grid}
      </div>
      <h3 style="margin-top:16px">Idle animation</h3>
      <p class="meta">±2 px breath, 0.5° head tilt at 4 s period.</p>
      <h3 style="margin-top:16px">Pivots detected</h3>
      <ul class="meta">{pivots_list}</ul>
      <h3 style="margin-top:16px">Files</h3>
      <p class="meta">Descriptor: <code>character.json</code><br>
      Source SVG: <code>{name}.svg</code><br>
      Parts: <code>parts/</code></p>
    </div>
    <div class="stage">
      <div class="head-wrap" id="stage">
        <img src="parts/head.svg" id="head"/>
        <div class="mouth-overlay"><img id="mouth" src="parts/mouth/mouth_x.svg"/></div>
      </div>
    </div>
    <script>
      // Cycle visemes once per second.
      const shapes = {viseme_letters};
      let i = 0;
      const mouth = document.getElementById('mouth');
      setInterval(() => {{
        i = (i + 1) % shapes.length;
        mouth.src = `parts/mouth/mouth_${{shapes[i]}}.svg`;
      }}, 700);
      // ±2 px sine breath on head.
      const head = document.getElementById('stage');
      const t0 = performance.now();
      function tick() {{
        const t = (performance.now() - t0) / 1000;
        const dy = 2 * Math.sin(2 * Math.PI * t / 4);
        const rot = 0.5 * Math.sin(2 * Math.PI * (t / 4 + 0.25));
        head.style.transform = `translateY(${{dy.toFixed(2)}}px) rotate(${{rot.toFixed(2)}}deg)`;
        requestAnimationFrame(tick);
      }}
      requestAnimationFrame(tick);
    </script>
    </body></html>
    """
)


def _write_preview_html(target: Path, *, name: str) -> Path:
    desc = json.loads((target / "character.json").read_text(encoding="utf-8"))
    display_name = desc.get("display_name") or name
    pivots = desc.get("metadata", {}).get("pivots_detected", [])
    pivots_list = (
        "".join(f"<li>{p}</li>" for p in pivots) if pivots else "<li>(none)</li>"
    )
    viseme_grid = "".join(
        f'<div class="swatch"><img src="parts/mouth/mouth_{s}.svg"/>'
        f'<div class="meta">mouth_{s}</div></div>'
        for s in ("a", "b", "c", "d", "e", "f", "g", "h", "x")
    )
    viseme_letters = json.dumps(["a", "b", "c", "d", "e", "f", "g", "h", "x"])
    html = _PREVIEW_TEMPLATE.format(
        name=name,
        display_name=display_name,
        pivots_list=pivots_list,
        viseme_grid=viseme_grid,
        viseme_letters=viseme_letters,
    )
    out = target / "preview.html"
    out.write_text(html, encoding="utf-8")
    return out


def record(
    name: str,
    out_dir: str = "",
    output: str = "",
    duration: float = 8.0,
    width: int = 640,
    height: int = 480,
) -> str:
    """Record a character's preview HTML to mp4.

    Real video file showing the new SVG character art animating: cycles
    through all 9 visemes and applies the breath/head-tilt animation.

    name: character id
    out_dir: parent directory; defaults to ./assets/characters
    output: output mp4 path; defaults to <character_dir>/preview.mp4
    duration: recording length in seconds (default 8)
    width / height: video resolution (default 640x480)
    """
    from cutan.characters.record import record_character

    target = _resolve_target(out_dir) / name
    if not target.exists():
        return failed(f"no such character: {target}")
    out = record_character(
        target,
        name=name,
        out_mp4=output or None,
        duration_s=duration,
        size=(width, height),
    )
    return f"recorded: {out}"


# Dispatch list. Mounted as a nested namespace ('character')
# by an/__main__.py so they appear as `an character new`, etc.


def contract() -> str:
    """Print the art-package contract an illustrator must satisfy.

    **Derived from the schema and the validator, never hand-written**, so it
    cannot drift from what `an character validate` actually enforces — a
    contract that disagrees with its checker is worse than none, because it
    gets a human paid for work that cannot land.
    """
    return _render_contract()


def critique_props(project: str = ".", at: str = "0.5", model: str = "") -> str:
    """Ask a vision model whether each body-depicting prop's hands and sleeves belong to the body on screen (a paid call per prop and shot; warnings, never the gate).

    project: the project folder
    at: comma-separated instants to probe, as fractions of each shot's length (0 to 1)
    model: the vision model (default: an's vision judge's)
    """
    from cutan.verify.critic import critique_body_props

    try:
        fractions = [float(x) for x in at.split(",") if x.strip()]
    except ValueError as e:
        return failed(f"--at: {e}")
    if not fractions or any(not 0.0 <= f <= 1.0 for f in fractions):
        return failed(f"--at: fractions of a shot's length in [0, 1], not {at!r}")
    report = critique_body_props(project, at=fractions, model=model or None)
    lines = [f"[{sev}] {where}: {msg}" for sev, where, msg in report.findings]
    lines.append(
        f"{len(report.calls)} judge call(s): "
        + ", ".join(
            f"{c['shot']}/{c['prop']} ({c['frames']} frame(s), {c['model']})"
            for c in report.calls
        )
        if report.calls
        else "no judge call made"
    )
    text = "\n".join(lines)
    return (
        failed(text) if any(sev == "error" for sev, _, _ in report.findings) else text
    )


def cast(file: str, out_dir: str = "") -> str:
    """Make every character of a cast file (cast.yaml): one entry per character, the options of `an character new` plus its follow-up steps.

    file: the cast file, e.g. {teo: {build: squat, hat: cap, palette: {skin: "#f1c9a5"}, mouth_variants: [happy, sad], half_lid: 0.5}}
    out_dir: parent directory; defaults to ./assets/characters
    """
    from cutan.characters.cast import run_cast

    try:
        ok, messages = run_cast(file, out_dir=out_dir)
    except (ValueError, OSError) as e:  # CastError, and a file that is not UTF-8
        return failed(str(e))
    report = "\n".join(messages) or "the cast is empty"
    return report if ok else failed(report)


_dispatch_funcs = [
    new,
    cast,
    mouths,
    add_gaze,
    add_half_lid,
    set_part,
    from_sheet,
    add_views,
    add_forearms,
    add_limits,
    feet_origin,
    validate,
    capabilities,
    contract,
    silhouette,
    preview,
    record,
    critique_props,
]
