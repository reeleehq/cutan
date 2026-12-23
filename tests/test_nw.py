"""The nw genre declaration stays honest and stays optional.

Both properties are load-bearing for hosts that catalog the federation's genres:
``import an`` must not drag in nw (so a host without nw can still use ``an``), and
the declared genre must not claim an engine it does not have.
"""

import importlib.util
import json
import os
import subprocess
import sys

import pytest

#: Two of the three tests here need nw — `an/genre.py` builds an `nw.Genre`, so
#: even importing `cutan.nw` requires it. Exactly ONE does not, and it is the one
#: that matters most to a host *without* nw: the subprocess check that `import an`
#: gains no hard nw dependency.
#:
#: So the gate goes on the tests, not on the module. A module-level
#: `importorskip("nw")` — which is what this file used to have — would abort the
#: import and take the boundary guard down with it, which is how it came never to
#: have run in CI. See tests/test_browser_gate.py (an#22).
needs_nw = pytest.mark.skipif(
    importlib.util.find_spec("nw") is None, reason="nw not installed"
)


def _has_mapping_store() -> bool:
    try:
        from lacing.store import MappingStore  # noqa: F401
    except ImportError:
        return False
    return importlib.util.find_spec("nw.storage") is not None


#: Creating a project needs nw's storage seam and lacing's MappingStore (nw#101).
needs_storage = pytest.mark.skipif(
    importlib.util.find_spec("nw") is None or not _has_mapping_store(),
    reason="needs nw.storage and lacing.store.MappingStore",
)


def test_importing_an_does_not_import_nw():
    """``an`` gains no hard nw dependency from the genre module.

    Checked in a subprocess because another test in this file imports nw, so an
    in-process ``sys.modules`` check would pass for the wrong reason.
    """
    code = "import an, sys; assert 'nw' not in sys.modules"
    assert subprocess.run([sys.executable, "-c", code]).returncode == 0


@needs_nw
def test_genre_is_available_and_ready():
    from cutan.nw import CUTOUT_ANIMATION

    assert CUTOUT_ANIMATION.status == "available"
    # Engine-less at the nw level (like muvid's genres): offered through ops, so
    # it must not declare Transform or strategy names that do not resolve.
    assert CUTOUT_ANIMATION.transform_names == ()
    assert CUTOUT_ANIMATION.strategy_names == ()
    assert CUTOUT_ANIMATION.is_ready()


@needs_nw
def test_genre_registers_under_its_slug():
    import nw

    from cutan.nw import CUTOUT_ANIMATION, CUTOUT_ANIMATION_SLUG

    assert nw.get_genre(CUTOUT_ANIMATION_SLUG) is CUTOUT_ANIMATION


@needs_storage
def test_a_host_creates_a_project_where_it_asks_and_reopens_it_by_path(tmp_path):
    import nw

    from cutan.nw import CUTOUT_ANIMATION_SLUG, GRAPH_SUBPATH

    nw.create_genre_project(
        CUTOUT_ANIMATION_SLUG, "u@x", "p1", title="T", projects_dir=tmp_path
    )
    root = tmp_path / "p1"
    assert (root / "an.toml").is_file() and (root / "project.json").is_file()
    # nw's graph lives in the project's dol store, not in a SQLite file beside it.
    assert not list(root.glob("*.sqlite"))
    assert any(root.joinpath(*GRAPH_SUBPATH).iterdir())
    # A host that knows only the path reaches the same graph and genre.
    proj = nw.Project(root)
    assert isinstance(proj.storage, nw.MappingStorage)
    assert proj.resolved_genre()["genre"] == CUTOUT_ANIMATION_SLUG
    assert nw.genre_op(CUTOUT_ANIMATION_SLUG, "status").run(proj, {})["films"] == []


@needs_storage
@pytest.mark.filterwarnings("error::lacing.GeneratorIdWarning")
def test_render_records_a_film_that_goes_stale_when_the_scene_changes(
    tmp_path, monkeypatch
):
    import an.render

    import nw
    from cutan.nw import CUTOUT_ANIMATION_SLUG

    def fake_render(project_dir, *, output_name, **_):
        out = tmp_path / "p" / "output" / f"{output_name}.mp4"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(b"not really an mp4")
        return out

    monkeypatch.setattr(an.render, "render_project", fake_render)
    nw.create_genre_project(CUTOUT_ANIMATION_SLUG, "u@x", "p", projects_dir=tmp_path)
    proj = nw.Project(tmp_path / "p")
    status = nw.genre_op(CUTOUT_ANIMATION_SLUG, "status")

    result = nw.genre_op(CUTOUT_ANIMATION_SLUG, "render").run(proj, {})
    assert result["path"] == "output/main.mp4"
    assert status.run(proj, {})["films"] == [
        {"output_name": "main", "path": "output/main.mp4", "stale": False}
    ]

    scene = tmp_path / "p" / "scene.md"
    scene.write_text(scene.read_text() + "\n<!-- edited -->\n")
    assert status.run(proj, {})["films"][0]["stale"] is True
    nw.genre_op(CUTOUT_ANIMATION_SLUG, "render").run(proj, {})
    assert [f["stale"] for f in status.run(proj, {})["films"]] == [False]


def test_the_film_generator_id_follows_lacings_grammar():
    from lacing import generator_id_findings

    from cutan.nw import FILM_GENERATOR

    assert generator_id_findings(FILM_GENERATOR) == []


def test_render_quotes_free_until_the_scene_speaks_with_a_paid_voice(tmp_path, monkeypatch):
    """A host prices ``render`` before running it. The answer is an's: the scene's
    lines, each with the provider the render would use."""
    import nw

    import an.audio
    from cutan.nw import CUTOUT_ANIMATION_SLUG

    nw.create_genre_project(CUTOUT_ANIMATION_SLUG, "u@x", "p", projects_dir=tmp_path)
    proj = nw.Project(tmp_path / "p")
    render = nw.genre_op(CUTOUT_ANIMATION_SLUG, "render")
    assert render.spends and render.quote is not None
    # the starter scene speaks with free voices (the quote itself first: price()
    # reads any exception as unknown, which would hide why)
    assert render.quote(proj) == 0.0
    assert render.price(proj, {}).to_dict() == {"usd": 0.0, "status": "quoted"}

    seen = []

    def paid(scene, mall, **kw):
        seen.append((len(scene.timeline), "voices" in mall))
        return None

    monkeypatch.setattr(an.audio, "speech_quote", paid)
    assert render.price(proj, {"force_render": True}).to_dict() == {"usd": None, "status": "unknown"}
    assert seen and seen[0][1]  # an was handed the project's own scene and mall


SPOKEN = """
## Shot s1 (cutout)

```yaml shot
{duration: 2}
```

```dialogue
narrator: Hello there.
```
"""


def _speaking_project(tmp_path, monkeypatch, *, during=None):
    """An nw project whose scene speaks, and a render that does what `an`'s does
    to the scene files: it synthesizes the lines and writes the stamped scene
    back. ``during(root)`` then runs, as an edit made while the shots render."""
    import an.render
    from an.audio.pipeline import produce_audio_for_scene
    from an.project import load

    import nw
    from cutan.audio import OfflineLipSync
    from cutan.nw import CUTOUT_ANIMATION_SLUG

    def rendering(project_dir, *, output_name, **_):
        loaded = load(project_dir)
        scene = produce_audio_for_scene(
            loaded.scene, loaded.mall, lipsync=OfflineLipSync(), announce=None
        )
        loaded.mall["scenes"]["main"] = scene
        if during is not None:
            during(tmp_path / "p")
        out = tmp_path / "p" / "output" / f"{output_name}.mp4"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(b"not really an mp4")
        return out

    monkeypatch.setattr(an.render, "render_project", rendering)
    nw.create_genre_project(CUTOUT_ANIMATION_SLUG, "u@x", "p", projects_dir=tmp_path)
    md = tmp_path / "p" / "scene.md"
    md.write_text("# Talk\n\n```yaml meta\ntitle: Talk\n```\n" + SPOKEN)
    later = md.stat().st_mtime + 5  # the edit is newer than the seeded scene.json
    os.utime(md, (later, later))
    return nw.Project(tmp_path / "p")


def _stale_after_render(proj):
    import nw
    from cutan.nw import CUTOUT_ANIMATION_SLUG

    nw.genre_op(CUTOUT_ANIMATION_SLUG, "render").run(proj, {})
    films = nw.genre_op(CUTOUT_ANIMATION_SLUG, "status").run(proj, {})["films"]
    return [f["stale"] for f in films]


@needs_storage
def test_a_new_film_with_dialogue_is_not_stale(tmp_path, monkeypatch):
    """The render writes the speech's timings into ``ir/scene.json``: its own
    write is not an edit of the scene it rendered."""
    proj = _speaking_project(tmp_path, monkeypatch)
    before = (tmp_path / "p" / "ir" / "scene.json").read_bytes()
    assert _stale_after_render(proj) == [False]
    assert (tmp_path / "p" / "ir" / "scene.json").read_bytes() != before
    assert _stale_after_render(proj) == [False]


def _edit_markdown(root):
    md = root / "scene.md"
    md.write_text(md.read_text().replace("Hello there.", "Goodbye."))


def _edit_json(root):
    path = root / "ir" / "scene.json"
    path.write_text(path.read_text().replace("Hello there.", "Goodbye."))
    later = path.stat().st_mtime + 5  # of scene.md's own age, scene.md would win
    os.utime(path, (later, later))


def _set_voice_loudness(root):
    path = root / "ir" / "scene.json"
    doc = json.loads(path.read_text())
    doc["meta"]["voice_loudness"] = {"target_lufs": -20.0}
    path.write_text(json.dumps(doc))
    later = path.stat().st_mtime + 5
    os.utime(path, (later, later))


@needs_storage
@pytest.mark.parametrize("edit", [_edit_markdown, _edit_json, _set_voice_loudness])
def test_a_scene_edited_while_it_renders_leaves_a_stale_film(tmp_path, monkeypatch, edit):
    assert _stale_after_render(_speaking_project(tmp_path, monkeypatch, during=edit)) == [True]


@needs_storage
@pytest.mark.parametrize("name", ["scene.md", "ir/scene.json"])
def test_a_half_saved_scene_does_not_lose_the_film(tmp_path, monkeypatch, name):
    """The film is made (its speech perhaps paid for) when somebody's save is
    caught half-way: it is recorded, against the scene it was rendered from."""
    import nw
    from cutan.nw import CUTOUT_ANIMATION_SLUG, _films

    def cut_short(root):
        path = root / name
        path.write_bytes(path.read_bytes()[: 40 if name.endswith("json") else 0])

    proj = _speaking_project(tmp_path, monkeypatch, during=cut_short)
    result = nw.genre_op(CUTOUT_ANIMATION_SLUG, "render").run(proj, {})
    assert result["path"] == "output/main.mp4"
    assert [f.body["output_name"] for f in _films(proj)] == ["main"]


@needs_storage
def test_a_project_with_no_scene_is_refused(tmp_path, monkeypatch):
    import nw
    from nw import GenreOpRefused

    from cutan.nw import CUTOUT_ANIMATION_SLUG

    proj = _speaking_project(tmp_path, monkeypatch)
    for name in ("scene.md", "ir/scene.json"):
        (tmp_path / "p" / name).unlink()
    with pytest.raises(GenreOpRefused, match="no scene"):
        nw.genre_op(CUTOUT_ANIMATION_SLUG, "render").run(proj, {})
