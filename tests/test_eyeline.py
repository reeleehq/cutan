"""The eyeline lint (cutan#173, part 2): a speaker faces the one it speaks to, and a
shot/reverse-shot pair keeps the line. The rules are pure (:mod:`cutan.verify.eyeline`);
these tests also run them through ``an validate`` on a real project."""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from an.ir.schema import AssetRef, Dialogue, Meta, SceneIR, SetAction, Shot
from an.ir.validate import validate_semantic
from an.project import init, load
from cutan.characters.factory import new_character
from cutan.verify.eyeline import Presence, cut_findings, derive_looks, facing_toward, look_findings, shot_findings
from cutan.verify.eyeline import apply_looks


@pytest.fixture(scope="module")
def project():
    with tempfile.TemporaryDirectory() as d:
        root = init(Path(d) / "p")
        for name in ("ned", "carl"):
            new_character(root / "assets" / "characters", name=name, seed=name, use_dicebear=False)
        yield root


def _shot(shot_id, *entities, actions=(), speaker=None, duration=2.0, profile=True, env=None):
    """``entities``: ``(id, x)`` or ``(id, x, facing_left)``; each is shown in
    profile (the ``side`` view), the only kind of view whose facing is judged."""
    refs, acts = [], list(actions)
    if env:
        refs.append(AssetRef(kind="environment", id="set", store="environments", ref=env))
    for e in entities:
        name, x, *left = e
        stage = {"at": (x, 0.0)} if x is not None else None
        refs.append(AssetRef(kind="character", id=name, store="characters", ref=name, stage=stage))
        if profile:
            acts.append(SetAction(target=name, property="view", value="side", at=0.0))
        if left and left[0]:
            acts.append(SetAction(target=name, property="scale_x", value=-1.0, at=0.0))
    dialogue = [Dialogue(speaker=speaker, text="hello")] if speaker else []
    return Shot(id=shot_id, renderer="cutout", duration=duration, entities=refs, actions=acts, dialogue=dialogue)


def _eyeline(root, *shots, marks=("180-degree", "who stands to its")):
    scene = SceneIR(meta=Meta(title="t", duration=sum(s.duration for s in shots)), timeline=list(shots))
    report = validate_semantic(scene, available_characters=load(root).mall["characters"])
    ours = marks
    return [
        f.description
        for f in report.findings
        if f.severity == "warning" and any(m in f.description for m in ours)
    ]


# --- the pure rules -------------------------------------------------------------


def test_a_speaker_facing_the_listener_is_fine_and_facing_away_is_not():
    listener = Presence("ben", "left", 1.0)
    assert shot_findings([Presence("ana", "right", -1.0, True), listener]) == []
    (f,) = shot_findings([Presence("ana", "left", -1.0, True), listener])
    assert f.entity == "ana" and "stands to its right" in f.message


@pytest.mark.parametrize(
    "present",
    [
        [Presence("ana", "left", -1.0, True)],  # nobody to speak to
        [Presence("ana", "left", -1.0, True), Presence("ben", None, 1.0), Presence("cy", None, 2.0)],  # ambiguous
        [Presence("ana", "left", None, True), Presence("ben", None, 1.0)],  # not placed
        [Presence("ana", None, -1.0, True), Presence("ben", None, 1.0)],  # a back view
        [Presence("ana", "left", 1.0, True), Presence("ben", None, 1.0)],  # same x
        [Presence("ana", "left", -1.0), Presence("ben", "left", 1.0)],  # nobody speaks
    ],
)
def test_what_cannot_be_judged_is_not(present):
    assert shot_findings(present) == []


def test_a_reverse_shot_facing_the_same_way_jumps_the_line():
    (f,) = cut_findings([Presence("ana", "right", speaks=True)], [Presence("ben", "right", speaks=True)])
    assert f.entity == "ben" and "180-degree" in f.message and "face left" in f.message
    assert cut_findings([Presence("ana", "right")], [Presence("ben", "left")]) == []
    assert cut_findings([Presence("ana", "right")], [Presence("ana", "right")]) == []  # same person
    assert cut_findings([Presence("ana", "right"), Presence("cy", "left")], [Presence("ben", "right")]) == []


# --- through `an validate` ------------------------------------------------------


def test_validate_warns_when_a_pair_of_shots_jumps_the_line(project):
    a = _shot("a", ("ned", None), speaker="ned", env="bus_stop")
    b = _shot("b", ("carl", None), speaker="carl", env="bus_stop")
    (msg,) = _eyeline(project, a, b)
    assert "'ned' faces right and 'carl' answers facing right" in msg
    turned = _shot("b", ("carl", None, True), speaker="carl", env="bus_stop")
    assert _eyeline(project, a, turned) == []


def test_validate_warns_when_a_speaker_looks_away_from_the_other_in_the_shot(project):
    away = _shot("s", ("ned", -1.0, True), ("carl", 1.0), speaker="ned")
    (msg,) = _eyeline(project, away)
    assert "'ned' speaks to 'carl'" in msg and "right" in msg
    toward = _shot("s", ("ned", -1.0), ("carl", 1.0, True), speaker="ned")
    assert _eyeline(project, toward) == []


def test_a_front_view_character_is_not_judged_by_its_mirror(project):
    """A factory character rests facing the camera; mirroring it is no eyeline."""
    a = _shot("a", ("ned", -1.0), ("carl", 1.0), speaker="carl", profile=False)
    assert _eyeline(project, a) == []
    c1 = _shot("a", ("ned", None), speaker="ned", profile=False)
    c2 = _shot("b", ("carl", None), speaker="carl", profile=False)
    assert _eyeline(project, c1, c2) == []


def test_a_speaker_who_turns_to_the_listener_during_the_line_is_not_warned(project):
    turning = _shot(
        "s", ("ned", -1.0, True), ("carl", 1.0), speaker="ned",
        actions=[SetAction(target="ned", property="scale_x", value=1.0, at=0.3)],
    )
    assert _eyeline(project, turning) == []


def test_two_shots_in_different_places_are_not_a_shot_and_its_reverse(project):
    a = _shot("a", ("ned", None), speaker="ned", env="bus_stop")
    b = _shot("b", ("carl", None), speaker="carl", env="kitchen")
    assert _eyeline(project, a, b) == []
    same = _shot("b", ("carl", None), speaker="carl", env="bus_stop")
    assert len(_eyeline(project, a, same)) == 1


# --- a declared look (catalogue C5, an#519 rank 12) --------------------------------


def _looking(shot, who, at):
    """``shot`` with ``who`` declaring ``overrides.looks_at: at``."""
    refs = [
        e.model_copy(update={"overrides": {"looks_at": at}}) if e.id == who else e
        for e in shot.entities
    ]
    return shot.model_copy(update={"entities": refs})


def test_a_character_facing_the_side_its_target_is_on_is_fine_and_facing_away_is_not():
    target = Presence("ben", "left", 1.0)
    assert look_findings([Presence("ana", "right", -1.0, looks_at="ben"), target]) == []
    (f,) = look_findings([Presence("ana", "left", -1.0, looks_at="ben"), target])
    assert f.entity == "ana" and "`looks_at`" in f.message and "stands to its right" in f.message
    (g,) = look_findings([Presence("ben", "right", 1.0, looks_at="ana"), Presence("ana", None, -1.0)])
    assert g.entity == "ben" and "stands to its left" in g.message  # whoever speaks, either side


@pytest.mark.parametrize(
    "present",
    [
        [Presence("ana", "left", -1.0)],  # declares nothing
        [Presence("ana", "left", -1.0, looks_at="ben")],  # the target is not in the shot
        [Presence("ana", "left", None, looks_at="ben"), Presence("ben", None, 1.0)],  # not placed
        [Presence("ana", None, -1.0, looks_at="ben"), Presence("ben", None, 1.0)],  # a back view
        [Presence("ana", "left", 1.0, looks_at="ben"), Presence("ben", None, 1.0)],  # same x
    ],
)
def test_what_a_look_cannot_judge_is_not_judged(present):
    assert look_findings(present) == []


def test_validate_warns_when_a_character_faces_away_from_what_it_looks_at(project):
    away = _looking(_shot("s", ("ned", -1.0, True), ("carl", 1.0)), "ned", "carl")  # nobody speaks
    (msg,) = _eyeline(project, away, marks=("`looks_at`",))
    assert "'ned' looks at 'carl'" in msg and "right" in msg
    toward = _looking(_shot("s", ("ned", -1.0), ("carl", 1.0, True)), "ned", "carl")
    assert _eyeline(project, toward, marks=("`looks_at`",)) == []
    undeclared = _shot("s", ("ned", -1.0, True), ("carl", 1.0))
    assert _eyeline(project, undeclared, marks=("`looks_at`",)) == []


def test_a_look_that_turns_toward_its_target_during_the_shot_is_not_warned(project):
    turning = _looking(
        _shot("s", ("ned", -1.0, True), ("carl", 1.0),
              actions=[SetAction(target="ned", property="scale_x", value=1.0, at=0.5)]),
        "ned", "carl",
    )
    assert _eyeline(project, turning, marks=("`looks_at`",)) == []


@pytest.mark.parametrize("junk", [["carl"], {"id": "carl"}, 3, ""])
def test_a_looks_at_that_is_not_an_entity_id_is_no_declaration_and_never_crashes(project, junk):
    shot = _looking(_shot("s", ("ned", -1.0, True), ("carl", 1.0)), "ned", junk)
    assert _eyeline(project, shot, marks=("`looks_at`",)) == []


# --- a mistyped looks_at (an#882) -------------------------------------------------


def test_a_look_at_an_id_no_entity_has_is_reported_with_the_nearest_id():
    from cutan.verify.eyeline import unknown_look_findings

    (f,) = unknown_look_findings([("ned", "carll")], {"ned", "carl"})
    assert f.entity == "ned" and "'carll'" in f.message and "did you mean 'carl'" in f.message
    (g,) = unknown_look_findings([("ned", "zzz")], {"ned", "carl"})
    assert "did you mean" not in g.message
    assert unknown_look_findings([("ned", "carl")], {"ned", "carl"}) == []


def test_validate_reports_a_mistyped_looks_at_but_not_a_look_off_screen(project):
    typo = _looking(_shot("s", ("ned", -1.0), ("carl", 1.0)), "ned", "carll")
    (msg,) = _eyeline(project, typo, marks=("`looks_at`",))
    assert "no entity of the scene has that id" in msg and "'carl'" in msg
    # carl is not in ned's shot, but the next shot shows him: a look off screen
    off = _looking(_shot("a", ("ned", -1.0)), "ned", "carl")
    nxt = _shot("b", ("carl", 1.0))
    assert _eyeline(project, off, nxt, marks=("`looks_at`",)) == []


# --- a look off screen, answered across the cut (an#882) --------------------------


def test_an_off_screen_look_wants_the_target_to_face_back():
    from cutan.verify.eyeline import offscreen_look_findings

    looker = [Presence("ned", "right", looks_at="carl")]
    (f,) = offscreen_look_findings(looker, [Presence("carl", "right")])
    assert f.entity == "carl" and "face left" in f.message
    assert offscreen_look_findings(looker, [Presence("carl", "left")]) == []
    assert offscreen_look_findings(looker, [Presence("carl", None)]) == []  # not judged
    assert offscreen_look_findings(looker, [Presence("zed", "right")]) == []  # someone else
    on_screen = [Presence("ned", "right", looks_at="carl"), Presence("carl", "right")]
    assert offscreen_look_findings(on_screen, [Presence("carl", "right")]) == []


def test_validate_warns_when_an_off_screen_look_is_not_answered(project):
    marks = ("looks off screen",)
    a = _looking(_shot("a", ("ned", None), env="bus_stop"), "ned", "carl")
    same = _shot("b", ("carl", None), env="bus_stop")
    (msg,) = _eyeline(project, a, same, marks=marks)
    assert "'ned' looks off screen at 'carl'" in msg
    turned = _shot("b", ("carl", None, True), env="bus_stop")
    assert _eyeline(project, a, turned, marks=marks) == []
    elsewhere = _shot("b", ("carl", None), env="kitchen")
    assert _eyeline(project, a, elsewhere, marks=marks) == []


# --- the look-at derivation, and a prop as the target (an#882) ----------------------


def test_facing_toward_is_the_one_definition_of_toward():
    assert (facing_toward(-1.0, 1.0), facing_toward(1.0, -1.0)) == ("right", "left")
    assert facing_toward(1.0, 1.0) is None and facing_toward(None, 1.0) is None and facing_toward(1.0, None) is None


def test_derive_looks_states_the_facing_a_declaration_asks_for():
    present = [
        Presence("ana", "left", -1.0, looks_at="ben"),  # her current direction is not read
        Presence("ben", "right", 2.0, looks_at="ana"),
        Presence("cy", None, 0.0, looks_at="nobody"),  # the target is not here
        Presence("di", "left", None, looks_at="ana"),  # not placed
    ]
    assert derive_looks(present) == {"ana": "right", "ben": "left"}
    assert derive_looks([]) == {}


def test_applying_the_derivation_clears_every_finding():
    present = [Presence("ana", "left", -1.0, looks_at="ben"), Presence("ben", "left", 2.0, looks_at="ana")]
    assert len(look_findings(present)) == 1  # ana faces away; ben already faces her
    fixed = [Presence(p.entity, derive_looks(present).get(p.entity, p.direction), p.x, looks_at=p.looks_at) for p in present]
    assert look_findings(fixed) == []


def test_a_placed_prop_is_a_look_target():
    prop = Presence("lamp", None, 3.0)
    (f,) = look_findings([Presence("ana", "left", 0.0, looks_at="lamp"), prop])
    assert f.entity == "ana" and "'lamp'" in f.message and "stands to its right" in f.message
    assert look_findings([Presence("ana", "right", 0.0, looks_at="lamp"), prop]) == []


def _with_prop(shot, prop_id, x):
    stage = {"at": (x, 0.0)} if x is not None else None
    ref = AssetRef(kind="prop", id=prop_id, store="props", ref=prop_id, stage=stage)
    return shot.model_copy(update={"entities": [*shot.entities, ref]})


def test_validate_warns_when_a_character_faces_away_from_a_prop_it_looks_at(project):
    away = _with_prop(_looking(_shot("s", ("ned", -1.0, True)), "ned", "lamp"), "lamp", 2.0)
    (msg,) = _eyeline(project, away, marks=("`looks_at`",))
    assert "'ned' looks at 'lamp'" in msg and "right" in msg
    toward = _with_prop(_looking(_shot("s", ("ned", -1.0)), "ned", "lamp"), "lamp", 2.0)
    assert _eyeline(project, toward, marks=("`looks_at`",)) == []
    unplaced = _with_prop(_looking(_shot("s", ("ned", -1.0, True)), "ned", "lamp"), "lamp", None)
    assert _eyeline(project, unplaced, marks=("`looks_at`",)) == []  # no `at`: not judged
    typo = _with_prop(_looking(_shot("s", ("ned", -1.0, True)), "ned", "lampp"), "lamp", 2.0)
    (unknown,) = _eyeline(project, typo, marks=("`looks_at`",))
    assert "no entity of the scene has that id" in unknown and "'lamp'" in unknown


# --- the applying step (an#882) ---------------------------------------------------------------------------------


def test_apply_looks_sets_the_facing_a_declaration_asks_for_and_clears_the_warning(project):
    from cutan.verify.eyeline import apply_looks

    away = _looking(_shot("s", ("ned", -1.0, True), ("carl", 1.0)), "ned", "carl")
    assert len(_eyeline(project, away, marks=("`looks_at`",))) == 1
    fixed = apply_looks(away, override=True)
    assert _eyeline(project, fixed, marks=("`looks_at`",)) == []
    sets = [a for a in fixed.actions if a.property == "scale_x" and a.target == "ned"]
    assert [a.value for a in sets] == [1.0]  # the author's -1 was replaced, ned looks right


def test_apply_looks_leaves_an_authored_facing_alone_unless_told_to(project):
    from cutan.verify.eyeline import apply_looks

    away = _looking(_shot("s", ("ned", -1.0, True), ("carl", 1.0)), "ned", "carl")
    assert apply_looks(away) is not None and [a.value for a in apply_looks(away).actions if a.property == "scale_x"] == [-1.0]
    free = _looking(_shot("s", ("ned", -1.0), ("carl", 1.0)), "ned", "carl")
    (turned,) = [a for a in apply_looks(free).actions if a.property == "scale_x"]
    assert turned.target == "ned" and turned.value == 1.0


def test_apply_looks_flips_for_art_that_faces_left_and_skips_what_it_cannot_place(project):
    from cutan.verify.eyeline import apply_looks

    shot = _looking(_shot("s", ("ned", -1.0), ("carl", 1.0)), "ned", "carl")
    left_art = shot.model_copy(
        update={"entities": [e.model_copy(update={"overrides": {**(e.overrides or {}), "faces": "left"}}) if e.id == "ned" else e for e in shot.entities]}
    )
    (a,) = [a for a in apply_looks(left_art).actions if a.property == "scale_x"]
    assert a.value == -1.0  # art that faces left is mirrored to look right
    plain = _shot("s", ("ned", -1.0), ("carl", 1.0))
    assert apply_looks(plain) is plain  # no declared look
    unplaced = _looking(_shot("s", ("ned", None), ("carl", 1.0)), "ned", "carl")
    assert apply_looks(unplaced) is unplaced
    off = _looking(_shot("s", ("ned", -1.0)), "ned", "carl")  # the target is off screen
    assert apply_looks(off) is off


# --- the pupils, and a held prop as the target (an#882) -----------------------------


def test_pupils_that_only_point_away_from_the_target_are_reported():
    from cutan.verify.eyeline import pupil_findings

    present = [Presence("ana", x=-1.0, looks_at="ben"), Presence("ben", x=1.0)]
    (f,) = pupil_findings(present, {"ana": [0.0, -0.9, -0.5]})
    assert pupil_findings(present, {"ana": [0.0, 0.0, -0.9]}) == []  # a glance
    assert f.entity == "ana" and "`gaze_x`" in f.message and "stands to its right" in f.message
    assert pupil_findings(present, {"ana": [0.9]}) == []
    assert pupil_findings(present, {"ana": [-0.9, 0.9]}) == []  # they get there
    assert pupil_findings(present, {"ana": [-0.1]}) == []  # no look at all
    assert pupil_findings(present, {"ana": [-0.1]}, min_gaze=0.05)
    assert pupil_findings(present, {"ana": []}) == []
    assert pupil_findings(present, {"ben": [-0.9]}) == []  # declares nothing


def _gazing(shot, who, value):
    from cutan.expression.registration import expression

    gaze = expression(who, None, axes={"gaze_x": value}, blend=0.0)
    return shot.model_copy(update={"actions": [*shot.actions, gaze]})


@pytest.mark.parametrize("profile", [True, False])
def test_validate_judges_authored_gaze_in_profile_and_in_front(project, profile):
    marks = ("its pupils",)
    base = _looking(_shot("s", ("ned", -1.0), ("carl", 1.0), profile=profile), "ned", "carl")
    (msg,) = _eyeline(project, _gazing(base, "ned", -1.0), marks=marks)
    assert "'ned' looks at 'carl'" in msg and "point left" in msg
    assert _eyeline(project, _gazing(base, "ned", 1.0), marks=marks) == []
    assert _eyeline(project, base, marks=marks) == []  # no authored gaze


def test_a_mirrored_character_mirrors_its_pupils(project):
    marks = ("its pupils",)
    # ned is mirrored (scale_x -1): `gaze_x` +1 points left on screen, -1 right
    base = _looking(_shot("s", ("ned", -1.0, True), ("carl", 1.0), profile=False), "ned", "carl")
    assert _eyeline(project, _gazing(base, "ned", 1.0), marks=marks)
    assert _eyeline(project, _gazing(base, "ned", -1.0), marks=marks) == []


def test_gaze_nobody_sees_is_not_judged(project):
    base = _looking(
        _shot("s", ("ned", -1.0), ("carl", 1.0), profile=False,
              actions=[SetAction(target="ned", property="view", value="back", at=0.0)]),
        "ned", "carl",
    )
    assert _eyeline(project, _gazing(base, "ned", -1.0), marks=("its pupils",)) == []


def _with_held_cup(shot, ref, *, cup_x=None):
    stage = {"at": (cup_x, 0.0)} if cup_x is not None else None
    cup = AssetRef(kind="prop", id="cup", store="props", ref="cup", stage=stage, overrides={"held_by": ref})
    return shot.model_copy(update={"entities": [*shot.entities, cup]})


@pytest.mark.parametrize("ref", ["carl", "carl/hand_r", "carl@hand"])
def test_a_held_prop_is_looked_at_where_its_holder_stands(project, ref):
    base = _looking(_shot("s", ("ned", -1.0, True), ("carl", 1.0)), "ned", "cup")
    # the cup's own `at` says left of ned; its holder, who wins, is to his right
    (msg,) = _eyeline(project, _with_held_cup(base, ref, cup_x=-5.0), marks=("`looks_at`",))
    assert "'ned' looks at 'cup'" in msg and "right" in msg


@pytest.mark.parametrize("ref", ["ground@3", "world@3,0", "carl@surface", "nobody/hand_r"])
def test_a_prop_held_somewhere_unknown_is_not_judged(project, ref):
    base = _looking(_shot("s", ("ned", -1.0), ("carl", 1.0)), "ned", "cup")
    assert _eyeline(project, _with_held_cup(base, ref, cup_x=-5.0), marks=("`looks_at`",)) == []


def test_a_prop_lying_on_the_ground_keeps_its_own_at(project):
    base = _looking(_shot("s", ("ned", -1.0), ("carl", 1.0)), "ned", "cup")
    (msg,) = _eyeline(project, _with_held_cup(base, "ground", cup_x=-5.0), marks=("`looks_at`",))
    assert "stands to its left" in msg


def test_a_prop_a_hold_verb_moves_is_not_judged(project):
    from an.ir.holds import ReleaseAction

    base = _looking(_shot("s", ("ned", -1.0, True), ("carl", 1.0)), "ned", "cup")
    shot = _with_held_cup(base, "carl/hand_r")
    shot = shot.model_copy(update={"actions": [*shot.actions, ReleaseAction(item="cup")]})
    assert _eyeline(project, shot, marks=("`looks_at`",)) == []


def test_apply_looks_turns_toward_a_held_props_holder():
    base = _looking(_shot("s", ("ned", -1.0), ("carl", 1.0)), "ned", "cup")
    shot = _with_held_cup(base, "carl/hand_r", cup_x=-5.0)
    (added,) = [a for a in apply_looks(shot).actions if getattr(a, "property", None) == "scale_x"]
    assert added.target == "ned" and added.value == 1.0


def test_a_glance_away_is_not_reported(project):
    from cutan.expression.registration import expression

    base = _looking(_shot("s", ("ned", -1.0), ("carl", 1.0), duration=3.0), "ned", "carl")
    glance = expression("ned", None, axes={"gaze_x": -0.8}, blend=0.0, duration=0.4)
    shot = base.model_copy(update={"actions": [*base.actions, glance]})
    assert _eyeline(project, shot, marks=("its pupils",)) == []


def test_a_wrong_facing_is_reported_alone_not_with_advice_that_undoes_it(project):
    base = _looking(_shot("s", ("ned", -1.0, True), ("carl", 1.0)), "ned", "carl")
    found = _eyeline(project, _gazing(base, "ned", 1.0), marks=("`looks_at`",))
    assert len(found) == 1 and "but faces left" in found[0]


def test_an_unknown_emotion_does_not_crash_the_check(tmp_path):
    """The bad preset is for its own check to report; this one only steps aside."""
    root = init(tmp_path / "p")
    for name in ("ned", "carl"):
        new_character(
            root / "assets" / "characters", name=name, seed=name, use_dicebear=False
        )
    shot = _looking(_shot("s", ("ned", -1.0), ("carl", 1.0)), "ned", "carl")
    line = Dialogue(speaker="ned", text="hi", emotion="grumpyy", start=0, duration=1)
    _eyeline(root, shot.model_copy(update={"dialogue": [line]}), marks=("",))


# --- apply_looks keeps the placed size, the author's animated facing, and props still ----


def _scaled(shot, who, scale):
    refs = [
        e.model_copy(update={"stage": e.stage.model_copy(update={"scale": scale})}) if e.id == who else e
        for e in shot.entities
    ]
    return shot.model_copy(update={"entities": refs})


def test_apply_looks_keeps_the_placed_scale_and_only_signs_it():
    from cutan.verify.eyeline import apply_looks

    right = _scaled(_looking(_shot("s", ("ned", -1.0), ("carl", 1.0)), "ned", "carl"), "ned", 0.5)
    (a,) = [a for a in apply_looks(right).actions if a.property == "scale_x"]
    assert a.value == 0.5  # an's own-action scale_x is absolute: 1.0 would stretch ned
    left = _scaled(_looking(_shot("s", ("ned", 1.0), ("carl", -1.0)), "ned", "carl"), "ned", 0.5)
    (b,) = [b for b in apply_looks(left).actions if b.property == "scale_x"]
    assert b.value == -0.5


def test_apply_looks_never_overrules_a_facing_nested_in_a_composite():
    from an.ir.compose import parallel

    from cutan.verify.eyeline import apply_looks

    base = _looking(_shot("s", ("ned", -1.0), ("carl", 1.0)), "ned", "carl")
    turn = parallel(SetAction(target="ned", property="scale_x", value=-1.0, at=0.0))
    shot = base.model_copy(update={"actions": [*base.actions, turn]})
    assert apply_looks(shot) is shot
    assert apply_looks(shot, override=True) is shot


def test_apply_looks_override_keeps_a_later_turn():
    from cutan.verify.eyeline import apply_looks

    base = _looking(_shot("s", ("ned", -1.0), ("carl", 1.0)), "ned", "carl")
    later = SetAction(target="ned", property="scale_x", value=-1.0, at=1.0)
    shot = base.model_copy(update={"actions": [*base.actions, later]})
    assert apply_looks(shot, override=True) is shot


def test_a_prop_that_declares_a_look_is_not_turned():
    from cutan.verify.eyeline import apply_looks

    base = _shot("s", ("carl", 1.0))
    lamp = AssetRef(kind="prop", id="lamp", store="props", ref="lamp", stage={"at": (-1.0, 0.0)},
                    overrides={"looks_at": "carl"})  # fmt: skip
    shot = base.model_copy(update={"entities": [*base.entities, lamp]})
    assert apply_looks(shot) is shot


def test_apply_looks_keeps_an_event_timed_turn_and_leaves_a_world_shot_alone():
    from cutan.verify.eyeline import apply_looks

    base = _looking(_shot("s", ("ned", -1.0), ("carl", 1.0)), "ned", "carl")
    anchored = SetAction(target="ned", property="scale_x", value=-1.0, at=0.0,
                         anchor={"when": "nap", "event": "pin"})  # fmt: skip
    shot = base.model_copy(update={"actions": [*base.actions, anchored]})
    assert apply_looks(shot, override=True) is shot
    world = base.model_copy(update={"viewpoint": "two"})
    assert apply_looks(world) is world
