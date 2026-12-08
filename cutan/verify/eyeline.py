"""The eyeline lint: do two characters in an exchange look at each other?

Three rules, all advisory (a warning is the author's to override on purpose), all
about the SIGN a character faces (``scale_x``), the only facing a flat timeline
carries (:func:`cutan.characters.play.facing_at`):

* **Within a shot** (:func:`shot_findings`): a character speaking to the one other
  character on screen should face their side of the frame. ``at: [x, y]`` places
  them; a speaker left of the listener who faces left looks away.
* **A declared look** (:func:`look_findings`, catalogue C5): a character that says
  ``overrides: {looks_at: <entity>}`` should face the side of the frame the target
  is on, whoever speaks. ``looks_at`` is the constraint's declaration; the check
  compares the facing with the target's ``at``; the target may be a placed prop, not
  only a character, and :func:`derive_looks` states the facing a declaration asks for
  (the constraint form); :func:`apply_looks` writes it into a shot as ``scale_x`` sets.
  A prop the shot opens with in someone's hold (``overrides.held_by``) stands where its
  holder does. A look at something off screen is judged across the cut instead
  (:func:`offscreen_look_findings`).
* **The pupils** (:func:`pupil_findings`, an#882): authored gaze (an ``expression``'s
  ``gaze_x``) of a character that declares ``looks_at`` should point to the target's side
  of the screen, mirroring included. This one judges a ``front`` view too, where gaze is
  all that directs the eyes.
  A ``looks_at`` naming no entity of ANY shot of the scene is reported as a likely
  typo (:func:`unknown_look_findings`, an#882): off screen is fine, off the scene
  is not a place.
* **Across a cut** (:func:`cut_findings`): a shot/reverse-shot pair keeps the line
  (the 180-degree rule). ``A`` speaks alone in one shot, ``B`` answers alone in the
  next; ``A`` should face one way and ``B`` the other. Both facing the same way
  makes the cut jump the line, and the pair read as one looking past the other.

The rules are pure functions over small records (:class:`Presence`), so they are
tested without a store or a scene; :func:`check_eyeline` is the adapter from a
scene's resolved timelines, and ``cutout.eyeline`` registers it on the genre.

Only a view that SHOWS a direction is judged (:data:`DIRECTIONAL_VIEWS`: the profile
and the three-quarter). A ``front`` character looks at the camera, and mirroring it
is invisible as an eyeline (gaze, not facing, directs it); a ``back`` one looks away
from it. Lines are judged at their start AND end, and warned only when the speaker
faces wrongly at both: a turn toward the listener during the line is the author's fix.

>>> a = Presence("ana", direction="right", x=-1.0, speaks=True)
>>> b = Presence("ben", direction="left", x=1.0)
>>> shot_findings([a, b])
[]
>>> [f.entity for f in shot_findings([Presence("ana", "left", -1.0, True), b])]
['ana']
>>> cut_findings([a], [Presence("ben", "right", 0.0, True)])[0].entity
'ben'
>>> [f.entity for f in look_findings([Presence("ana", "left", -1.0, looks_at="ben"), b])]
['ana']
"""

from __future__ import annotations

import difflib
from dataclasses import dataclass
from typing import Any, Callable, Collection, Mapping, Optional, Sequence

from an.ir.validate import rig_document
from an.ir.compose import iter_actions
from an.ir.holds import GROUND, HOLD_ACTION_KINDS, SURFACE
from an.stage.hold import ON_OVERRIDE
from an.stage.solve import WORLD_REF
from cutan.characters.checks import _turns_of
from cutan.characters.schema import DIRECTIONAL_VIEWS
from cutan.characters.play import art_facing, entity_faces, facing_at
from cutan.characters.schema import DFLT_VIEW, CharacterDescriptor
from cutan.expression.binding import ExpressionResolutionError, binding_for
from cutan.expression.provider import DefaultExpressionProvider

#: The ``overrides`` key that declares who a character looks at (catalogue C5).
LOOKS_AT_KEY: str = "looks_at"
#: What a character faces when nothing set it: the rig's rest (``scale_x`` > 0; the
#: factory draws its profile facing the viewer's right).
REST_DIRECTION: str = "right"
#: A gaze shallower than this (axis units, -1 to 1) points nowhere in particular.
MIN_GAZE: float = 0.2
#: The share of a shot the pupils must point away before it is more than a glance.
MIN_AWAY_SHARE: float = 0.5
#: The views in which no pupil shows.
EYELESS_VIEWS: frozenset[str] = frozenset({"back"})
#: How often authored gaze is sampled over a shot (Hz).
_GAZE_SAMPLE_FPS: int = 12
_OPPOSITE = {"left": "right", "right": "left"}


@dataclass(frozen=True)
class Presence:
    """A character on screen at one instant of a shot.

    ``direction`` is ``"left"``/``"right"``, or ``None`` when it is not judged (a
    view that shows no direction); ``x`` its horizontal screen position, or
    ``None`` when the shot does not place it; ``speaks`` whether it is the shot's
    speaker in the exchange.
    """

    entity: str
    direction: Optional[str] = None
    x: Optional[float] = None
    speaks: bool = False
    #: Who it declares it looks at (``overrides.looks_at``), if anyone.
    looks_at: Optional[str] = None


@dataclass(frozen=True)
class EyelineFinding:
    """One thing to warn about: which entity, and what is wrong with its facing."""

    entity: str
    message: str


def shot_findings(present: Sequence[Presence]) -> list[EyelineFinding]:
    """A speaker facing away from the one other character in the shot.

    Judged only with exactly one other character, both placed, at different ``x``
    and a known direction: with more people the addressee is not knowable here.
    """
    speakers = [p for p in present if p.speaks]
    others = [p for p in present if not p.speaks]
    if len(speakers) != 1 or len(others) != 1:
        return []
    speaker, other = speakers[0], others[0]
    if None in (speaker.x, other.x, speaker.direction) or speaker.x == other.x:
        return []
    toward = "right" if other.x > speaker.x else "left"
    if speaker.direction == toward:
        return []
    return [
        EyelineFinding(
            speaker.entity,
            f"{speaker.entity!r} speaks to {other.entity!r}, who stands to its "
            f"{toward}, but faces {speaker.direction}: a negative `scale_x` turns "
            "it, or `at` puts the two the other way round.",
        )
    ]


def facing_toward(x: Optional[float], target_x: Optional[float]) -> Optional[str]:
    """The direction a character at ``x`` faces to look at something at ``target_x``.

    ``None`` when either is not placed or they stand at the same ``x`` (no side to face).
    The one place "toward" is defined: the lint judges a facing against it and
    :func:`derive_looks` hands it back as the value to set.

    >>> facing_toward(-1.0, 1.0), facing_toward(1.0, -1.0), facing_toward(0.0, 0.0)
    ('right', 'left', None)
    """
    if x is None or target_x is None or x == target_x:
        return None
    return "right" if target_x > x else "left"


def derive_looks(present: Sequence[Presence]) -> dict[str, str]:
    """The facing each declared look implies: ``{looker: "left" | "right"}`` (an#882).

    The constraint form of ``looks_at``: instead of only checking the facing an author set,
    say which one the declaration asks for, so a host can set it (a negative ``scale_x`` for
    ``"left"``). A look is derived when the target is in ``present``, and both are placed at
    different ``x``; the looker's own direction is not read. The target may be a prop or any
    placed entity, not only a character.

    >>> p = [Presence("ana", x=-1.0, looks_at="ben"), Presence("ben", x=2.0), Presence("cy", x=0.0)]
    >>> derive_looks(p)
    {'ana': 'right'}
    """
    by_id = {p.entity: p for p in present}
    out = {}
    for p in present:
        target = by_id.get(p.looks_at) if p.looks_at else None
        toward = facing_toward(p.x, target.x) if target is not None else None
        if toward is not None:
            out[p.entity] = toward
    return out


def apply_looks(shot: Any, *, override: bool = False) -> Any:
    """``shot`` with the facing each declared look asks for set: the *applying* step (an#882).

    :func:`derive_looks` states the facing; this writes it. For every character of ``shot``
    whose ``overrides.looks_at`` names a placed entity of the shot (at a different ``x``) it
    appends a ``SetAction`` of ``scale_x`` at 0. A ``set`` of ``scale_x`` in a shot's own
    actions is absolute in ``an`` (it replaces the placement's scale), so the value is the
    character's ``stage.scale`` signed: positive when the art faces the wanted way, negative
    when it faces the other (the art faces ``overrides.faces`` when that is a single facing,
    else right, the factory's drawing; the character's descriptor is not read here). Only
    characters look; a prop can be a target, never a looker.

    A character whose actions already move ``scale_x`` keeps the author's facing. With
    ``override`` true, the derived set replaces the author's only when every ``scale_x`` the
    author wrote for that character is a plain top-level ``set`` at 0; any other form (a
    tween, a later or event-timed ``set``, or one nested in a composite such as the
    ``parallel`` a turn emits) means the author animates the facing, and the character is
    left as written. A world-framed shot (one with a ``viewpoint``) is returned unchanged:
    its members' size comes from the world, which this cannot see. A shot with no declared
    look comes back unchanged (the same object).
    """
    from an.ir.schema import SetAction

    if getattr(shot, "viewpoint", None) is not None:
        # a world-framed shot: a member's size comes from the world (a stage.scale of 1
        # means "the world's scale"), which an absolute set here would overwrite
        return shot
    placed = [
        Presence(
            e.id,
            x=_target_x(e, shot),
            looks_at=_declared_look(e) if e.kind == "character" else None,
        )
        for e in shot.entities
    ]
    wanted = derive_looks(placed)
    by_id = {e.id: e for e in shot.entities}

    def is_scale_x(action: Any, who: str) -> bool:
        return (
            getattr(action, "target", None) == who
            and getattr(action, "property", None) == "scale_x"
        )

    def replaceable(action: Any, who: str) -> bool:
        """A top-level plain ``set`` of ``who``'s ``scale_x`` at 0: what ``override`` replaces."""
        return (
            is_scale_x(action, who)
            and isinstance(action, SetAction)
            and getattr(action, "anchor", None) is None  # an event-timed set is later
            and not float(getattr(action, "at", 0.0) or 0.0)
        )

    actions = list(shot.actions)
    added = []
    for who, toward in wanted.items():
        authored = [
            node for a in actions for node in iter_actions(a) if is_scale_x(node, who)
        ]
        if authored:
            if not override or not all(
                any(node is a and replaceable(a, who) for a in actions)
                for node in authored
            ):
                continue
            actions = [a for a in actions if not replaceable(a, who)]
        entity = by_id[who]
        art = art_facing((getattr(entity, "overrides", None) or {}).get("faces"))
        scale = float(entity.stage.scale) if entity.stage is not None else 1.0
        added.append(
            SetAction(
                target=who,
                property="scale_x",
                value=scale if toward == art else -scale,
                at=0.0,
            )
        )
    if not added:
        return shot
    return shot.model_copy(update={"actions": [*actions, *added]})


def look_findings(present: Sequence[Presence]) -> list[EyelineFinding]:
    """An entity facing away from the one it declares it looks at.

    Judged only when the target is in the shot (a character or a placed prop), both are
    placed at different ``x`` and the looker's direction is known (a front or back view
    shows none).
    """
    by_id = {p.entity: p for p in present}
    wanted = derive_looks(present)
    out = []
    for p in present:
        toward = wanted.get(p.entity)
        if toward is None or p.direction is None or p.direction == toward:
            continue
        target = by_id[p.looks_at]
        out.append(
            EyelineFinding(
                p.entity,
                f"{p.entity!r} looks at {target.entity!r} (`looks_at`), who "
                f"stands to its {toward}, but faces {p.direction}: a negative "
                "`scale_x` (flip its sign) turns it, or `at` puts the two the other way round.",
            )
        )
    return out


def pupil_findings(
    present: Sequence[Presence],
    gaze: Mapping[str, Sequence[float]],
    *,
    min_gaze: float = MIN_GAZE,
    min_away_share: float = MIN_AWAY_SHARE,
) -> list[EyelineFinding]:
    """Authored pupils that point away from what the character says it looks at (an#882).

    ``gaze`` maps an entity to its horizontal pupil offsets ON SCREEN, sampled evenly
    over the shot (positive: the viewer's right; mirroring already applied). Offsets
    shallower than ``min_gaze`` look nowhere in particular. Warned only when the eyes
    never point to the target's side and point away for more than ``min_away_share``
    of the shot: a glance elsewhere is acting, not a mistake.

    >>> p = [Presence("ana", x=-1.0, looks_at="ben"), Presence("ben", x=1.0)]
    >>> [f.entity for f in pupil_findings(p, {"ana": [0.0, -0.8, -0.8]})]
    ['ana']
    >>> pupil_findings(p, {"ana": [-0.8, 0.8]}), pupil_findings(p, {"ana": [0, 0, -0.8]})
    ([], [])
    """
    wanted = derive_looks(present)
    looks = {p.entity: p.looks_at for p in present}
    out = []
    for entity, offsets in gaze.items():
        toward = wanted.get(entity)
        if toward is None or not offsets:
            continue
        sides = ["right" if v > 0 else "left" for v in offsets if abs(v) >= min_gaze]
        if toward in sides or len(sides) <= min_away_share * len(offsets):
            continue
        out.append(
            EyelineFinding(
                entity,
                f"{entity!r} looks at {looks[entity]!r} (`looks_at`), who stands to its "
                f"{toward}, but its pupils (`gaze_x`) point {_OPPOSITE[toward]} on "
                "screen: flip the sign of `gaze_x` (a negative `scale_x` mirrors the "
                "eyes too).",
            )
        )
    return out


def _gaze_gain_sign(descriptor: Optional[CharacterDescriptor]) -> int:
    """``+1``/``-1`` as the rig's pupils follow ``gaze_x``; ``0`` when nothing does
    (no descriptor, no pupil layer, or a binding the compiler refuses)."""
    if descriptor is None:
        return 0
    try:
        bindings = binding_for(descriptor)
    except ExpressionResolutionError:  # the expression check reports it
        return 0
    for b in bindings:
        if (b.axis, getattr(b, "property", None)) == ("gaze_x", "x") and b.gain:
            return 1 if b.gain > 0 else -1
    return 0


def _screen_gaze(
    shot: Any,
    entity_id: str,
    events: Any,
    *,
    gain_sign: int,
    rest_view: str,
) -> list[float]:
    """The authored ``gaze_x`` of ``entity_id`` over ``shot``, as seen on screen.
    The ambient saccades are not in it: only what the author asked for is judged."""
    curves = DefaultExpressionProvider().curves(shot, entity_id, fps=_GAZE_SAMPLE_FPS)
    samples = next((c.samples for c in curves if c.axis == "gaze_x"), ())
    out = []
    for i, value in enumerate(samples):
        # No `faces`: the direction is then the plain sign of `scale_x`, the mirroring.
        facing = facing_at(events, entity_id, i / _GAZE_SAMPLE_FPS)
        if (facing.view or rest_view) in EYELESS_VIEWS:
            continue
        mirror = -1 if facing.direction == "left" else 1
        out.append(value * gain_sign * mirror)
    return out


def _target_x(entity: Any, shot: Any) -> Optional[float]:
    """Where ``entity`` of ``shot`` stands as something to look at, or ``None`` when
    that is not knowable for the whole shot.

    Its own ``at``; its holder's when the shot opens with it in someone's hold
    (``overrides.held_by``). Not knowable: a hold verb moves it during the shot, or
    ``held_by`` puts it somewhere other than its ``at`` (``ground@x``, ``world@x,y``,
    a body's surface).
    """
    if any(
        str(getattr(node, field, "")).partition("@")[0] == entity.id
        for action in shot.actions
        for node in iter_actions(action)
        if getattr(node, "kind", None) in HOLD_ACTION_KINDS
        for field in ("item", "take", "give")  # a `swap` names two
    ):
        return None
    ref = (getattr(entity, "overrides", None) or {}).get(ON_OVERRIDE)
    placed = entity
    if ref is not None and ref != GROUND:
        point, _, socket = str(ref).partition("@")
        holder = point.split("/", 1)[0]
        if holder in (GROUND, WORLD_REF) or socket.partition("@")[0] == SURFACE:
            return None
        placed = next((e for e in shot.entities if e.id == holder), None)
    if placed is None or placed.stage is None or not placed.stage.at:
        return None
    return float(placed.stage.at[0])


def unknown_look_findings(
    declared: Sequence[tuple[str, str]], known: Collection[str]
) -> list[EyelineFinding]:
    """A ``looks_at`` that names no entity anywhere in the scene (an#882): a mistyped
    id, since a look at something off screen still names an entity some shot shows.
    ``declared`` is ``(looker, target)`` pairs; ``known`` every entity id of the scene.
    The nearest known id, if one is close, is offered.

    >>> [f.entity for f in unknown_look_findings([("ana", "bne")], {"ana", "ben"})]
    ['ana']
    >>> unknown_look_findings([("ana", "ben")], {"ana", "ben"})
    []
    """
    out = []
    for looker, target in declared:
        if target in known:
            continue
        near = difflib.get_close_matches(target, sorted(known), n=1)
        hint = f" (did you mean {near[0]!r}?)" if near else ""
        out.append(
            EyelineFinding(
                looker,
                f"{looker!r} looks at {target!r} (`looks_at`), but no entity of the "
                f"scene has that id{hint}: the look is not judged.",
            )
        )
    return out


def offscreen_look_findings(
    before: Sequence[Presence], after: Sequence[Presence]
) -> list[EyelineFinding]:
    """A look off screen that the next shot does not answer (an#882).

    A character of ``before`` declares ``looks_at`` an entity that is not in that
    shot but IS in ``after``: the cut shows who it was looking at, so the two should
    face opposite ways (the 180-degree rule, as :func:`cut_findings` does for
    speakers). The finding is on the target, the one to turn. Judged only when both
    directions are known; a look at an entity no later shot shows is not judged.

    >>> a = [Presence("ana", "right", looks_at="ben")]
    >>> [f.entity for f in offscreen_look_findings(a, [Presence("ben", "right")])]
    ['ben']
    >>> offscreen_look_findings(a, [Presence("ben", "left")])
    []
    """
    present = {p.entity for p in before}
    out = []
    for looker in before:
        if (
            not looker.looks_at
            or looker.looks_at in present
            or looker.direction is None
        ):
            continue
        for target in after:
            if target.entity != looker.looks_at or target.direction is None:
                continue
            if target.direction == looker.direction:
                out.append(
                    EyelineFinding(
                        target.entity,
                        f"{looker.entity!r} looks off screen at {target.entity!r} "
                        f"(`looks_at`) facing {looker.direction}, and the next shot "
                        f"shows {target.entity!r} facing {target.direction} too: they "
                        f"do not look at each other. Turn {target.entity!r} to face "
                        f"{_OPPOSITE[target.direction]} (a negative `scale_x`).",
                    )
                )
    return out


def _declared_look(entity: Any) -> Optional[str]:
    """The entity id ``overrides.looks_at`` names; anything but a string is no declaration."""
    value = (getattr(entity, "overrides", None) or {}).get(LOOKS_AT_KEY)
    return value if isinstance(value, str) and value else None


def cut_findings(
    before: Sequence[Presence], after: Sequence[Presence]
) -> list[EyelineFinding]:
    """A shot/reverse-shot pair whose speakers face the same way (the line is jumped).

    Judged only for a true pair: each shot holds exactly one character, and they
    differ. The finding is on the second shot's character, the one to turn.
    """
    if len(before) != 1 or len(after) != 1:
        return []
    first, second = before[0], after[0]
    if first.entity == second.entity or None in (first.direction, second.direction):
        return []
    if second.direction != first.direction:
        return []
    return [
        EyelineFinding(
            second.entity,
            f"{first.entity!r} faces {first.direction} and {second.entity!r} "
            f"answers facing {second.direction} across the cut: the pair does not "
            f"look at each other (the 180-degree rule). Turn {second.entity!r} to "
            f"face {_OPPOSITE[second.direction]} (a negative `scale_x` set at 0).",
        )
    ]


def _presence(
    entity: Any,
    events: Any,
    t: float,
    *,
    speaker: str | None,
    rest_view: str,
    directional_views: frozenset[str],
    rest_direction: str,
    faces: Any = None,
) -> Presence:
    """``entity`` of a shot as the rules see it at ``t``. ``faces`` is its art's
    ``metadata.faces`` declaration (an#818): art drawn facing left looks left
    when unmirrored, so the direction is read through it."""
    facing = facing_at(events, entity.id, t, faces=faces)
    view = facing.view or rest_view
    if faces is not None and rest_direction == REST_DIRECTION:
        rest_direction = art_facing(faces, {"view": view})
    at = entity.stage.at if entity.stage is not None else None
    return Presence(
        entity.id,
        direction=(facing.direction or rest_direction)
        if view in directional_views
        else None,
        x=float(at[0]) if at else None,
        speaks=entity.id == speaker,
        looks_at=_declared_look(entity),
    )


def _share_a_place(a: Any, b: Any) -> bool:
    """Whether two shots show the same set: a non-character entity (an environment,
    a prop) with the same ``ref`` in both. Two single-character shots in different
    places are two scenes, not a shot and its reverse."""

    def places(shot: Any) -> set[tuple[str, str]]:
        return {(e.kind, e.ref) for e in shot.entities if e.kind != "character"}

    return bool(places(a) & places(b))


def check_eyeline(
    ctx: Any,
    *,
    directional_views: frozenset[str] = DIRECTIONAL_VIEWS,
    rest_direction: str = REST_DIRECTION,
    share_a_place: Callable[[Any, Any], bool] = _share_a_place,
) -> None:
    """The cut-out genre's eyeline warnings: a speaker facing away from the one
    character it speaks to, a character facing away from the entity its
    ``overrides.looks_at`` names, and a shot/reverse-shot pair whose speakers face
    the same way. Needs the characters store, like the other turn checks (without it
    the check did not run). Keyword-only parameters are the seams a host
    registers its own check with (``functools.partial``): the views that show a
    direction, what a character faces at rest, and what makes two shots one place.
    """
    from an.ir import dialogue_layout

    shots = ctx.shots
    resolved = [_turns_of(ctx, i, shot) for i, shot in enumerate(shots)]
    if any(r is None for r in resolved):
        return
    chars = [[e for e in shot.entities if e.kind == "character"] for shot in shots]
    lines = [list(dialogue_layout(shot)) for shot in shots]

    def descriptor_of(entity: Any) -> Optional[CharacterDescriptor]:
        doc = rig_document(entity, ctx.stores)
        try:
            return CharacterDescriptor.model_validate(doc) if doc else None
        except Exception:  # noqa: BLE001 - a malformed descriptor is the play check's to report
            return None

    def rest_view_of(entity: Any) -> str:
        desc = descriptor_of(entity)
        return desc.rest_view if desc else DFLT_VIEW

    def faces_of(entity: Any) -> Any:
        return entity_faces(
            entity, descriptor_of(entity)
        )  # overrides.faces wins (cutan#227)

    def props_of(i: int) -> list[Presence]:
        """Non-character entities that have a place (:func:`_target_x`): a look target,
        never a looker or a listener."""
        places = (
            (e.id, _target_x(e, shots[i]))
            for e in shots[i].entities
            if e.kind != "character"
        )
        return [Presence(name, x=x) for name, x in places if x is not None]

    def present_at(i: int, t: float, speaker: str) -> list[Presence]:
        return [
            _presence(
                e,
                resolved[i][0].events,
                t,
                speaker=speaker,
                rest_view=rest_view_of(e),
                directional_views=directional_views,
                rest_direction=rest_direction,
                faces=faces_of(e),
            )
            for e in chars[i]
        ]

    for i in range(len(shots)):
        for k, line, start, end, _estimated in lines[i]:
            at_start = {
                f.entity for f in shot_findings(present_at(i, start, line.speaker))
            }
            for f in shot_findings(present_at(i, end, line.speaker)):
                if f.entity in at_start:  # wrong all through the line
                    ctx.report.add("warning", f"timeline/{i}/dialogue/{k}", f.message)
    turned_away: list[set[str]] = [set() for _ in shots]
    for i in range(len(shots)):
        if not any(_declared_look(e) for e in chars[i]):
            continue
        duration = float(shots[i].duration)
        at_start = {
            f.entity for f in look_findings(present_at(i, 0.0, "") + props_of(i))
        }
        for f in look_findings(present_at(i, duration, "") + props_of(i)):
            if f.entity in at_start:  # wrong all through the shot
                turned_away[i].add(f.entity)
                ctx.report.add("warning", f"timeline/{i}/entities", f.message)
    for i, shot in enumerate(shots):
        gaze = {}
        for e in chars[i]:
            # A facing already reported is the thing to fix first: turning the
            # character turns its eyes, so advising both would undo itself.
            if not _declared_look(e) or e.id in turned_away[i]:
                continue
            gain_sign = _gaze_gain_sign(descriptor_of(e))
            if gain_sign:
                try:
                    gaze[e.id] = _screen_gaze(
                        shot,
                        e.id,
                        resolved[i][0].events,
                        gain_sign=gain_sign,
                        rest_view=rest_view_of(e),
                    )
                except ValueError:  # e.g. an unknown preset: reported by its own check
                    continue
        if not gaze:
            continue
        for f in pupil_findings(present_at(i, 0.0, "") + props_of(i), gaze):
            ctx.report.add("warning", f"timeline/{i}/entities", f.message)
    known = {e.id for shot in shots for e in shot.entities}
    for i in range(len(shots)):
        declared = [(e.id, _declared_look(e)) for e in chars[i] if _declared_look(e)]
        for f in unknown_look_findings(declared, known):
            ctx.report.add("warning", f"timeline/{i}/entities", f.message)
    for i in range(1, len(shots)):
        if not share_a_place(shots[i - 1], shots[i]):
            continue
        if not any(_declared_look(e) for e in chars[i - 1]):
            continue
        for f in offscreen_look_findings(
            present_at(i - 1, float(shots[i - 1].duration), ""),
            present_at(i, 0.0, ""),
        ):
            ctx.report.add("warning", f"timeline/{i}/entities", f.message)
    for i in range(1, len(shots)):
        if not (lines[i - 1] and lines[i]) or not share_a_place(shots[i - 1], shots[i]):
            continue
        _, last, last_start, *_ = lines[i - 1][-1]
        _, first, first_start, *_ = lines[i][0]
        before = present_at(i - 1, last_start, last.speaker)
        after = present_at(i, first_start, first.speaker)
        if before and after and before[0].speaks and after[0].speaks:
            for f in cut_findings(before, after):
                ctx.report.add("warning", f"timeline/{i}/entities", f.message)


__all__ = [
    "DIRECTIONAL_VIEWS",
    "check_eyeline",
    "REST_DIRECTION",
    "EyelineFinding",
    "LOOKS_AT_KEY",
    "MIN_AWAY_SHARE",
    "MIN_GAZE",
    "Presence",
    "apply_looks",
    "cut_findings",
    "derive_looks",
    "facing_toward",
    "look_findings",
    "pupil_findings",
    "offscreen_look_findings",
    "shot_findings",
    "unknown_look_findings",
]
