"""``cutan.carve.paint_out``: another drawing of a carving, recorded as derived."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("cv2")

from cutan.carve import carve, frame_source, paint_out, write_prop  # noqa: E402

INK, BODY = (10, 10, 10), (30, 90, 200)
LETTERS = [(32, 24), (48, 24), (48, 34), (32, 34)]


def _mug():
    img = np.full((60, 80, 3), 250, np.uint8)
    img[10:50, 20:60] = BODY
    img[26:32, 34:46] = INK  # its lettering
    return carve(
        img,
        point=(40, 20),
        source=frame_source("https://example.org/v", license="cc-by-4.0"),
    )


def test_the_lettering_goes_and_nothing_else_moves():
    mug = _mug()
    plain = paint_out(mug, LETTERS)
    before, after = np.array(mug.image), np.array(plain.image)
    assert np.array_equal(before[..., 3], after[..., 3])
    assert (plain.size, plain.anchor) == (mug.size, mug.anchor)
    ((x, y),) = mug.to_part([(40, 29)])
    assert np.abs(after[int(y), int(x), :3].astype(int) - BODY).max() < 20
    assert np.array_equal(before[:3], after[:3])  # the rim is left alone
    assert np.array_equal(np.array(mug.image), before)  # the input is not edited


def test_the_edit_is_in_the_states_provenance(tmp_path):
    mug = _mug()
    plain = paint_out(mug, LETTERS)
    assert "derived" not in mug.provenance().extra["carve"]
    assert plain.provenance().extra["carve"]["derived"][0]["op"] == "paint_out"
    assert plain.provenance().license == mug.provenance().license
    doc = write_prop(mug, tmp_path / "mug", states={"plain": plain})
    attachment = doc.skins["default"].slots["body"]["body_plain"]
    assert attachment.source.extra["carve"]["derived"]


@pytest.mark.parametrize(
    "region, match",
    [
        ([(1, 1), (2, 2)], "three"),
        ([(500, 500), (520, 500), (520, 520)], "covers none"),
        (np.ones((2, 2), bool), "part's size"),
    ],
)
def test_a_region_that_paints_nothing_is_refused(region, match):
    with pytest.raises(ValueError, match=match):
        paint_out(_mug(), region)


def test_a_note_already_there_and_ones_own_art(tmp_path):
    import dataclasses
    import json

    mug = dataclasses.replace(_mug(), source=None)
    noted = dataclasses.replace(mug, meta={**mug.meta, "derived": "a framed copy"})
    plain = paint_out(noted, LETTERS, grow=np.int64(2))
    assert [e["op"] for e in plain.meta["derived"]] == ["note", "paint_out"]
    write_prop(mug, tmp_path / "mug", ours=True, states={"plain": plain})
    doc = json.loads((tmp_path / "mug" / "prop.json").read_text())
    assert doc["metadata"]["carve"]["derived_states"]["plain"][-1]["op"] == "paint_out"


def test_a_mask_of_any_number_type_and_no_whole_part():
    mug = _mug()
    mask = np.zeros(mug.size[::-1], np.uint8)
    mask[12:20, 12:24] = 255
    assert paint_out(mug, mask).meta["derived"][0]["mask_px"] == 96
    with pytest.raises(ValueError, match="whole part"):
        paint_out(mug, np.ones(mug.size[::-1], bool), keep_edge=0)
