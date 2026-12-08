"""``cutan.carve.add_landmark``: a named point added to a prop already written."""

from __future__ import annotations

import json

import numpy as np
import pytest

from cutan.carve import add_landmark, carve, write_prop


@pytest.fixture
def prop(tmp_path):
    img = np.full((60, 80, 3), 250, np.uint8)
    img[15:45, 20:60] = (30, 90, 200)
    folder = tmp_path / "mug"
    write_prop(
        carve(img, point=(30, 40)),
        folder,
        ours=True,
        unit=0.5,
        landmarks={"grip": (30, 40)},
    )
    return folder


def _bone(folder, name):
    doc = json.loads((folder / "prop.json").read_text())
    return next(b for b in doc["bones"] if b["name"] == name)


def test_a_pixel_of_the_part_lands_where_the_art_draws_it(prop):
    doc = json.loads((prop / "prop.json").read_text())
    attachment = doc["skins"]["default"]["slots"]["body"]["body"]
    from PIL import Image

    width, height = Image.open(prop / attachment["path"]).size
    anchor = attachment["anchor"]
    # the anchor's own pixel is the bone itself
    add_landmark(prop, "pin", (anchor[0] * width, anchor[1] * height))
    assert (_bone(prop, "pin")["x"], _bone(prop, "pin")["y"]) == (0.0, 0.0)
    # ten pixels right and four down are those pixels in the prop's units
    add_landmark(prop, "eye", (anchor[0] * width + 10, anchor[1] * height + 4))
    assert _bone(prop, "eye")["x"] == pytest.approx(5.0, abs=0.01)
    assert _bone(prop, "eye")["y"] == pytest.approx(2.0, abs=0.01)


def test_moving_a_landmark_is_asked_for(prop):
    with pytest.raises(ValueError, match="replace=True"):
        add_landmark(prop, "grip", (1, 1), frame="bone")
    add_landmark(prop, "grip", (1, 2), frame="bone", replace=True)
    assert (_bone(prop, "grip")["x"], _bone(prop, "grip")["y"]) == (1.0, 2.0)


@pytest.mark.parametrize(
    "name, at, kwargs, match",
    [
        ("root", (0, 0), {"replace": True}, "not a landmark"),
        ("a b", (0, 0), {}, "name"),
        ("x", (0, 0), {"bone": "head"}, "no bone"),
        ("x", (float("nan"), 0), {}, "finite"),
        ("x", (1, 2, 3), {}, "two finite numbers"),
        ("x", (0, 0), {"frame": "source"}, "frame"),
        ("x", (0, 0), {"bone": "grip"}, "draws 0 parts"),
    ],
)
def test_what_is_refused_leaves_the_prop_as_it_was(prop, name, at, kwargs, match):
    before = (prop / "prop.json").read_bytes()
    with pytest.raises(ValueError, match=match):
        add_landmark(prop, name, at, **kwargs)
    assert (prop / "prop.json").read_bytes() == before


def test_only_the_bones_change_and_other_skins_are_read(prop):
    path = prop / "prop.json"
    doc = json.loads(path.read_text())
    doc.pop("schema_version", None)  # an older, hand-made file
    doc["skins"] = {"gilded": doc["skins"]["default"]}
    doc["slots"][0].pop("attachment")
    del doc["skins"]["gilded"]["slots"]["body"]["body"]["height"]
    path.write_text(json.dumps(doc))
    add_landmark(prop, "eye", (1, 1))
    after = json.loads(path.read_text())
    assert {k: v for k, v in after.items() if k != "bones"} == {
        k: v for k, v in doc.items() if k != "bones"
    }
    assert after["bones"][:-1] == doc["bones"]


def test_a_point_far_outside_the_part_and_an_unreadable_part(prop):
    with pytest.warns(UserWarning, match="far outside"):
        add_landmark(prop, "eye", (5000, 5000))
    (prop / "parts" / "body.png").write_text("<svg/>")
    with pytest.raises(ValueError, match="frame='bone'"):
        add_landmark(prop, "ear", (1, 1))
