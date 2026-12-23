"""Asset promotion: lift an inline character from a scene into the mall.

The :func:`promote` function copies a character's SVG out of a scene's
inline assets into ``mall["characters"]/<as_>/`` as a reusable, named
character. This is the v0.2 deliverable per research §5.3.

>>> # Tested via tests/test_characters_promote.py with a tmp project.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Optional

from cutan.characters.descriptor_io import write_descriptor
from cutan.characters.factory import (
    check_character_name,
    fresh_folder,
    new_character,
    _synthesize_brow,
    _synthesize_eye_closed,
    _synthesize_eye_open,
)
from cutan.characters.mouth_set import write_default_mouths
from cutan.characters.schema import CharacterDescriptor, bones_from_pivots
from cutan.characters.validate import validate_character
from cutan.characters.svg_utils import (
    extract_part,
    extract_pivots,
    normalize_svg,
    write_svg,
)

logger = logging.getLogger(__name__)


def promote(
    project_dir: str | Path,
    entity: str,
    as_: str,
    *,
    source_svg: str | Path | None = None,
    voice_ref: Optional[str] = None,
    use_dicebear: bool = True,
    overwrite: bool = False,
) -> Path:
    """Promote ``entity`` from ``project_dir``'s inline assets into the mall.

    Parameters
    ----------
    project_dir
        Path to an ``an`` project (``assets/characters/`` need not exist yet).
    entity
        Inline entity id used inside the scene (the directory under
        ``assets/characters/<entity>``, or the SVG file at
        ``assets/characters/<entity>.svg``).
    as_
        The mall character id to register the result as. Becomes the
        directory name under ``assets/characters/`` and the descriptor's
        ``name`` field, so it must be the name of one folder.
    source_svg
        Optional explicit path to a source SVG, which must exist. If omitted, the function
        looks for ``assets/characters/<entity>.svg`` or
        ``assets/characters/<entity>/<entity>.svg``.
    voice_ref
        Voice reference to embed in the descriptor.
    use_dicebear
        Forwarded to :func:`~cutan.characters.factory.new_character` on the
        no-source fallback path. Pass ``False`` to keep the call offline —
        without it that fallback always reaches the DiceBear API, and
        ``new_character`` swallows the failure and generates geometry instead,
        so an offline test looks like it passed rather than like it was skipped.
    overwrite
        If False and the target already exists, raises ``FileExistsError``.

    Returns the path to the new ``character.json``.
    """
    check_character_name(as_)
    pdir = Path(project_dir)
    chars_dir = pdir / "assets" / "characters"
    if not pdir.is_dir():
        raise FileNotFoundError(pdir)
    # A project never `an init`'d has no characters folder yet (an#696: the
    # stores make folders on the first write): that reads as "no characters",
    # exactly as an empty folder does; the writes below make it.
    src = _resolve_source(chars_dir, entity, source_svg)
    if source_svg is not None and not src.is_file():
        raise FileNotFoundError(src)
    target = chars_dir / as_
    if src is None or not src.exists():
        own = chars_dir / entity
        if overwrite and target.exists() and own.exists() and target.samefile(own):
            raise FileNotFoundError(f"{target} holds no drawing to promote")
        # Fall back to building from scratch — no inline source means we
        # treat the entity as a name and generate a fresh DiceBear character.
        logger.warning(
            "promote: no source for %r under %s (%s); generating a new character",
            entity,
            chars_dir,
            "no characters yet" if not chars_dir.exists() else "no such entity",
        )
        return new_character(
            chars_dir,
            name=as_,
            seed=entity,
            voice_ref=voice_ref,
            use_dicebear=use_dicebear,
            overwrite=overwrite,
        )

    # Read before the target is replaced: the source may be the target's own.
    tree = normalize_svg(src)

    with fresh_folder(target, overwrite=overwrite):
        parts_dir = target / "parts"
        parts_dir.mkdir()
        mouth_dir = parts_dir / "mouth"
        mouth_dir.mkdir()

        canonical = target / f"{as_}.svg"
        write_svg(tree, canonical)
        pivots = extract_pivots(tree)

        # Slice known parts
        sliced: list[str] = []
        for part_id in (
            "head",
            "torso",
            "arm_l",
            "arm_r",
            "leg_l",
            "leg_r",
            "brow_l",
            "brow_r",
        ):
            try:
                part_tree = extract_part(tree, part_id)
            except KeyError:
                continue
            write_svg(part_tree, parts_dir / f"{part_id}.svg")
            sliced.append(part_id)

        # Try eye variants — if the source has them, use them; otherwise
        # synthesize so the character is complete.
        for variant in ("eye_l_open", "eye_l_closed", "eye_r_open", "eye_r_closed"):
            try:
                part_tree = extract_part(tree, variant)
                write_svg(part_tree, parts_dir / f"{variant}.svg")
                sliced.append(variant)
            except KeyError:
                side = "l" if "_l_" in variant else "r"
                if "open" in variant:
                    _synthesize_eye_open(parts_dir / f"{variant}.svg", side=side)
                else:
                    _synthesize_eye_closed(parts_dir / f"{variant}.svg", side=side)

        # Brows fallback
        for variant in ("brow_l", "brow_r"):
            if not (parts_dir / f"{variant}.svg").exists():
                side = "l" if variant.endswith("_l") else "r"
                _synthesize_brow(parts_dir / f"{variant}.svg", side=side)

        # Always write the default mouth set (caller can replace afterwards).
        write_default_mouths(mouth_dir)

        # Descriptor
        descriptor = CharacterDescriptor(
            name=as_,
            display_name=as_.replace("-", " ").replace("_", " ").title(),
            voice_ref=voice_ref,
            source_svg=f"{as_}.svg",
            # The illustrator's own joints become the rig. Before an#75 this line
            # stored `list(pivots.keys())` and dropped every coordinate, so the art
            # was sliced correctly and then hung on a generic skeleton.
            bones=bones_from_pivots(pivots),
            metadata={
                "promoted_from": entity,
                "sliced_parts": sliced,
                "pivots_detected": sorted(pivots),
            },
        )
        return write_descriptor(target, descriptor)


def _resolve_source(
    chars_dir: Path, entity: str, source_svg: str | Path | None
) -> Path | None:
    """Find the source SVG for ``entity``."""
    if source_svg is not None:
        return Path(source_svg)
    direct = chars_dir / f"{entity}.svg"
    if direct.exists():
        return direct
    folder = chars_dir / entity
    if folder.is_dir():
        candidate = folder / f"{entity}.svg"
        if candidate.exists():
            return candidate
        # any svg in the folder
        return next(folder.glob("*.svg"), None)
    return None
