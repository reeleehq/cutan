"""The ``trip`` rig preset (cutan#203): a caught foot, the body pitching about the
planted toe, a recovery or a fall on the face.

Pinned: the toe stays on its point of the floor through the whole turn (the
reason the preset moves ``x``/``y`` with ``rotation``, where a hand-authored
rotation tween sank the feet); a recovery ends exactly at rest; a fall ends a
quarter turn over, face down, the toe still in place; the arms swing forward in
the figure's own frame; the side follows the facing unless ``toward`` says; a
``play`` of it compiles on a descriptor rig with the built parts and scale.
"""

from __future__ import annotations

import math
import shutil
import warnings
from pathlib import Path

import pytest

from an.ir.compose import flatten
from an.ir.schema import TweenAction
from cutan.motion import (
    DFLT_TRIP_FALL_S,
    DFLT_TRIP_TOE,
    PRESET_VERSIONS,
    PRESETS,
    TRIP_SAMPLES,
    trip,
)

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "characters"


def _channels(action):
    """{(target, prop): [(start, end, from, to)]} of the tweens, in time order."""
    out: dict = {}
    for f in flatten(action):
        if isinstance(f.action, TweenAction):
            a = f.action
            out.setdefault((a.target, a.property), []).append(
                (f.start, f.end, a.from_value, a.to_value)
            )
    return {k: sorted(v) for k, v in out.items()}


def _keyframes(segments):
    """The values a chain passes through, at their times."""
    return [(segments[0][0], segments[0][2])] + [(end, to) for _s, end, _f, to in segments]


def _toe_positions(action, target, toe, d=1.0):
    """The planted toe's position at every keyframe, from the entity's pose."""
    ch = _channels(action)
    xs, ys, rs = (_keyframes(ch[(target, p)]) for p in ("x", "y", "rotation"))
    assert [t for t, _ in xs] == [t for t, _ in rs] == [t for t, _ in ys]
    out = []
    for (_, x), (_, y), (_, r) in zip(xs, ys, rs):
        # the toe, (d * toe, 0) in the entity's frame, carried by its pose
        out.append((x + d * toe * math.cos(r), y + d * toe * math.sin(r)))
    return out


@pytest.mark.parametrize("recover", [True, False])
@pytest.mark.parametrize("toward,d", [("right", 1.0), ("left", -1.0)])
def test_the_toe_stays_on_its_point_of_the_floor(recover, toward, d):
    rest = {"x": 100.0, "y": 400.0}
    toes = _toe_positions(trip("stu", recover=recover, toward=toward, toe=20.0, rest=rest), "stu", 20.0, d)
    for x, y in toes:
        assert x == pytest.approx(100.0 + d * 20.0, abs=1e-9)
        assert y == pytest.approx(400.0, abs=1e-9)


def test_the_toe_stays_put_on_a_tilted_rest_with_a_floor_below_the_origin():
    # the offset (toe, ground) turns with the rest rotation (review of #230)
    rest = {"x": 10.0, "y": 20.0, "rotation": 0.2}
    action = trip("stu", recover=False, toe=20.0, ground=90.0, rest=rest)
    ch = _channels(action)
    xs, ys, rs = (_keyframes(ch[("stu", p)]) for p in ("x", "y", "rotation"))
    toes = []
    for (_, x), (_, y), (_, r) in zip(xs, ys, rs):
        toes.append((x + 20.0 * math.cos(r) - 90.0 * math.sin(r), y + 20.0 * math.sin(r) + 90.0 * math.cos(r)))
    for x, y in toes:
        assert (x, y) == pytest.approx(toes[0], abs=1e-9)


def test_the_play_lasts_exactly_its_segments():
    # the 1 ms landing comes out of the last segment, so a sequence after it starts on time
    from an.ir.compose import duration_of

    assert duration_of(trip("stu")) == pytest.approx(0.22 + 0.08 + 0.3)
    assert duration_of(trip("stu", recover=False)) == pytest.approx(0.5 + 0.16)


def test_a_recovery_pitches_forward_then_ends_exactly_at_rest():
    rest = {"x": 50.0, "y": 300.0, "rotation": 0.1}
    ch = _channels(trip("stu", rest=rest, toe=20.0))
    rot = _keyframes(ch[("stu", "rotation")])
    assert max(v for _, v in rot) == pytest.approx(0.1 + 0.45)  # forward = clockwise (right)
    for prop, want in (("x", 50.0), ("y", 300.0), ("rotation", 0.1)):
        assert _keyframes(ch[("stu", prop)])[-1][1] == pytest.approx(want)
    ys = [v for _, v in _keyframes(ch[("stu", "y")])]
    assert min(ys) < 300.0  # pivoting about the toe raises the heel: y goes up (screen)


def test_a_fall_lies_face_down_a_quarter_turn_over_after_a_rebound():
    ch = _channels(trip("stu", recover=False, toe=20.0))
    rot = [v for _, v in _keyframes(ch[("stu", "rotation")])]
    assert rot[-1] == pytest.approx(math.pi / 2)
    assert min(rot[TRIP_SAMPLES:]) < math.pi / 2  # the rebound
    fall = ch[("stu", "rotation")][:TRIP_SAMPLES]
    steps = [to - fr for _s, _e, fr, to in fall]
    assert steps == sorted(steps)  # accelerating, as a toppling body does
    assert fall[-1][1] == pytest.approx(DFLT_TRIP_FALL_S)


def test_the_side_follows_the_facing_unless_toward_says():
    def last_rotation(**kw):
        return _keyframes(_channels(trip("stu", recover=False, **kw))[("stu", "rotation")])[-1][1]

    assert last_rotation() == pytest.approx(math.pi / 2)
    assert last_rotation(rest={"scale_x": -1.0}) == pytest.approx(-math.pi / 2)  # mirrored: faces left
    assert last_rotation(rest={"scale_x": -1.0}, toward="right") == pytest.approx(math.pi / 2)


def test_the_arms_reach_forward_in_the_figures_own_frame():
    parts = {"torso": {}, "arm_l": {"rotation": 0.0}, "arm_r": {"rotation": 0.2}}
    ch = _channels(trip("stu", parts=parts))
    left = _keyframes(ch[("stu/arm_l", "rotation")])
    assert min(v for _, v in left) == pytest.approx(-1.1)  # forward for a right-facing figure
    assert left[-1][1] == pytest.approx(0.0)  # and back
    assert _keyframes(ch[("stu/arm_r", "rotation")])[-1][1] == pytest.approx(0.2)
    mirrored = _channels(trip("stu", parts=parts, rest={"scale_x": -1.0}))
    assert min(v for _, v in _keyframes(mirrored[("stu/arm_l", "rotation")])) == pytest.approx(-1.1)
    assert ("stu/arm_l", "rotation") not in _channels(trip("stu", parts=parts, arm_lift=0.0))
    fall = _keyframes(_channels(trip("stu", parts=parts, recover=False))[("stu/arm_l", "rotation")])
    # landed: nearly overhead, so with the body a quarter turn over the arm lies
    # along the floor beyond the head, not down into it
    assert fall[-1][1] == pytest.approx(-(math.pi - 0.2))
    assert abs(math.pi / 2 + fall[-1][1]) > 1.0  # its world angle is far from straight down
    assert not any(t.startswith("stu/") for t, _ in _channels(trip("stu", arms=())))


def test_the_default_toe_scales_with_the_figure():
    def heel_rise(**kw):
        return -min(v for _, v in _keyframes(_channels(trip("stu", recover=False, **kw))[("stu", "y")]))

    assert heel_rise() == pytest.approx(DFLT_TRIP_TOE)  # a quarter turn lifts the origin by the toe
    assert heel_rise(scale=2.0) == pytest.approx(2 * DFLT_TRIP_TOE)
    assert heel_rise(scale=2.0, toe=10.0) == pytest.approx(10.0)  # a length passed is px


@pytest.mark.parametrize(
    "kw,match",
    [
        ({"toward": "up"}, "toward"),
        ({"pitch": 2.0}, "pitch"),
        ({"pitch_s": 0}, "pitch_s"),
        ({"hold_s": -1}, "hold_s"),
        ({"bounce": -0.1}, "bounce"),
        ({"bounce": 1.0}, "bounce"),
        ({"toe": -5.0}, "toe"),
    ],
)
def test_bad_arguments_are_refused(kw, match):
    with pytest.raises(ValueError, match=match):
        trip("stu", **kw)


def test_it_is_a_registered_versioned_preset():
    assert PRESETS["trip"] is trip and PRESET_VERSIONS["trip"] == "1"


def test_a_play_of_it_compiles_on_a_descriptor_rig(tmp_path):
    from an.adapters.cutout.compile import compile_shot
    from an.ir.schema import AssetRef, Shot
    from an.stores.characters import CharactersStore
    from cutan.characters.registration import play

    shutil.copytree(FIXTURES / "gale", tmp_path / "gale")
    store = CharactersStore(tmp_path)
    shot = Shot(
        id="s",
        duration=2.0,
        entities=[AssetRef(kind="character", id="gale", store="characters", ref="gale")],
        actions=[play("gale", "trip", args={"recover": False})],
    )
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        scene = compile_shot(shot, {"characters": store})
    targets = {(c.target, c.property) for a in scene.animations.values() for c in a.channels}
    assert {("gale", "rotation"), ("gale", "x"), ("gale", "y")} <= targets
    assert any(t.startswith("gale/") and p == "rotation" for t, p in targets)  # the arms


# ---- on a factory character, measured by the core's support states (cutan#201) ----

GROUND = 400.0
STANDING_Y = 305.7  # where `stage.at` puts the factory character's feet on the ground


@pytest.fixture(scope="module")
def paul_project():
    import tempfile

    from an.project import init, load
    from cutan.characters.factory import new_character

    with tempfile.TemporaryDirectory() as d:
        root = init(Path(d) / "p")
        new_character(root / "assets" / "characters", name="paul", seed="paul", use_dicebear=False)
        yield load(root)


def _feet(project, actions, *, duration=1.0):
    """[(t, {foot: (x, above)})] of paul's feet on every frame (the support states)."""
    from an.ir.schema import AssetRef, Shot, StagePlacement
    from an.stage.compile import compile_as_rendered
    from an.stage.solve import frame_times
    from an.stage.support import supports_at

    paul = AssetRef(kind="character", id="paul", store="characters", ref="paul",
                    stage=StagePlacement(at=(320.0, STANDING_Y), scale=1.0))  # fmt: skip
    shot = Shot(id="s", renderer="cutout", duration=duration, entities=[paul], actions=list(actions),
                joints=[{"type": "support", "a": "paul", "b": "ground"}], solve={"ground": GROUND})  # fmt: skip
    scene = project.scene.model_copy(update={"timeline": [shot]})
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        doc = compile_as_rendered(shot, scene, project.mall, fps=30)
    doc = doc[0] if isinstance(doc, tuple) else doc
    times = frame_times(shot.duration, fps=30, step_hz=None)
    states, _ = supports_at(doc, shot, project.mall, times=times, rest_only=False)
    return [(s.t, {c.name: (c.at[0], c.above) for c in s.contacts}) for s in states]


def _worst(frames):
    rest = frames[0][1]
    slide = max(abs(f[name][0] - rest[name][0]) for _t, f in frames for name in f)
    sunk = min(above for _t, f in frames for _x, above in f.values())
    return slide, sunk


def test_the_compiler_fills_the_floor_below_the_origin_and_the_feet_stay_put(paul_project):
    from an.ir.compose import tween
    from cutan.characters.registration import PlayAction

    naive_slide, _ = _worst(_feet(paul_project, [tween("paul", "rotation", to=0.45, duration=0.22, from_=0.0)]))
    slide, sunk = _worst(_feet(paul_project, [PlayAction(target="paul", animation="trip", args={}, start=0.0)]))
    assert naive_slide > 30.0  # turning about the origin drags the feet back across the floor
    assert slide < 6.0  # about the toe they stay where they stood
    assert sunk > -0.5  # and never go into it


def test_without_the_filled_floor_the_toe_would_be_up_at_the_origin(paul_project):
    # `ground: 0` pivots at the origin's height, ~94 px above the factory's feet:
    # the feet then swing back as under a plain rotation
    from cutan.characters.registration import PlayAction

    filled, _ = _worst(_feet(paul_project, [PlayAction(target="paul", animation="trip", args={}, start=0.0)]))
    unfilled, _ = _worst(_feet(paul_project, [PlayAction(target="paul", animation="trip", args={"ground": 0.0}, start=0.0)]))
    assert unfilled > 30.0 > 6.0 > filled


def _gale(tmp_path):
    from an.stores.characters import CharactersStore

    shutil.copytree(FIXTURES / "gale", tmp_path / "gale")
    return CharactersStore(tmp_path)


def test_a_rig_whose_feet_are_not_at_its_root_says_so(tmp_path):
    # gale's legs hang below its root bone: the expansion cannot know its feet
    from an.adapters.cutout.compile import compile_shot
    from an.ir.schema import AssetRef, Shot
    from cutan.characters.registration import play

    store = _gale(tmp_path)

    def compile_(args):
        shot = Shot(id="s", duration=1.0, actions=[play("gale", "trip", args=args)],
                    entities=[AssetRef(kind="character", id="gale", store="characters", ref="gale")])  # fmt: skip
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            compile_shot(shot, {"characters": store})
        return [str(w.message) for w in caught if "trip" in str(w.message)]

    (said,) = compile_({})
    assert "pass `ground`" in said and "'gale'" in said
    assert compile_({"ground": 185.0}) == []  # given, nothing to say


@pytest.mark.parametrize("build", ["regular", "squat", "tall", "stick"])
def test_every_factory_build_gets_its_floor_whatever_its_head(tmp_path, build):
    # each build has its own leg_length; a DiceBear head keeps its own provenance
    # (review of #230): the legs the factory drew are what say the feet are at the root
    from types import SimpleNamespace as NS

    from an.credits import FACTORY_PROVIDER
    from an.ir.assets import AssetSource
    from cutan.characters.factory import new_character
    from cutan.characters.schema import CharacterDescriptor
    from cutan.compile.passes import _ground_below_origin
    import json

    new_character(tmp_path, name="c", seed="c", build=build, use_dicebear=False)
    desc = CharacterDescriptor.model_validate(json.loads((tmp_path / "c" / "character.json").read_text()))
    desc.source = AssetSource(provider="dicebear", license="cc0-1.0")  # a DiceBear head's descriptor
    vocab = NS(descriptors={"c": desc}, node_transforms={"c": NS(scale_y=1.0)}, entity_scale={"c": 0.2})
    ground = _ground_below_origin("c", vocab)
    assert ground is not None and ground > 0
    moved = desc.model_copy(deep=True)
    next(b for b in moved.bones if b.name == "leg_l").y -= 120.0  # re-rigged, art still stamped
    assert _ground_below_origin("c", NS(descriptors={"c": moved}, node_transforms=vocab.node_transforms,
                                        entity_scale=vocab.entity_scale)) is None  # fmt: skip
    leg = next(iter(desc.skins["default"].slots["leg_l"].values()))
    leg.source = AssetSource(provider="someone", license="cc0-1.0")  # a re-drawn leg
    assert _ground_below_origin("c", vocab) is None
    assert FACTORY_PROVIDER != "someone"
