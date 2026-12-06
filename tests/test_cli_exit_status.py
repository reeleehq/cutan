"""`an character` commands exit non-zero when they report a failure (an#480, an#576)."""

from __future__ import annotations

from typer.testing import CliRunner

from an.__main__ import build_app

runner = CliRunner()


def _run(*args):
    return runner.invoke(build_app(), ["character", *args])


def test_new_with_an_unknown_build_exits_1(tmp_path):
    out = _run("new", "zz", "--out-dir", str(tmp_path), "--offline", "--build", "squatt")
    assert "unknown build" in out.output and out.exit_code == 1


def test_validate_of_a_missing_character_exits_1(tmp_path):
    out = _run("validate", "nosuch", "--out-dir", str(tmp_path))
    assert "FAILED" in out.output and out.exit_code == 1


def test_a_character_that_is_made_and_validates_exits_0(tmp_path):
    made = _run("new", "zz", "--out-dir", str(tmp_path), "--offline")
    assert made.exit_code == 0, made.output
    ok = _run("validate", "zz", "--out-dir", str(tmp_path))
    assert ok.exit_code == 0, ok.output


def test_a_command_on_a_missing_character_exits_1(tmp_path):
    out = _run("add-views", "nosuch", "--out-dir", str(tmp_path))
    assert "no character at" in out.output and out.exit_code == 1


def test_set_part_and_from_sheet_refusals_exit_1(tmp_path):
    made = _run("new", "zz", "--out-dir", str(tmp_path), "--offline")
    assert made.exit_code == 0, made.output
    missing = tmp_path / "nothing.png"
    for args in (
        ("set-part", "nosuch", "head", str(missing), "--out-dir", str(tmp_path)),
        ("set-part", "zz", "nosuchpart", str(missing), "--out-dir", str(tmp_path)),
        ("from-sheet", "nosuch", str(missing), str(tmp_path / "r.json"), "--out-dir", str(tmp_path)),
        ("from-sheet", "zz", str(missing), str(tmp_path / "r.json"), "--out-dir", str(tmp_path)),
    ):
        out = _run(*args)
        assert out.exit_code == 1, (args, out.output)
