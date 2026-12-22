"""cutan: cut-out animation, as a genre package on the ``an`` core.

``an`` is the core of structured animation (scene documents, the timing kernel,
renderers, audio, storage, verification). A *genre* adds what one kind of
animation needs and registers it with the core; ``cutan`` is the first genre to
leave ``an``: rigged characters, faces and expressions, lip-sync visemes, swap
sets and views, cut-out styles and impacts (ADR 0001 in ``an``'s
``misc/docs/adr/``, tracked by an#225 under the epic an#231).

Rigged characters (``cutan.characters``), faces (``cutan.expression``), impacts
(``cutan.impacts``), the cut-out compile passes (``cutan.compile``), lip-sync
providers (``cutan.audio``), the style lint (``cutan.verify``) and the genre object
(``cutan.genre``) lived inside ``an`` until the P8 move (an#225); ``an`` keeps
warning aliases at the old import paths. Install it with ``pip install "an[cutout]"``;
``an`` finds it through the ``an.genres`` entry point.

The identifiers below are the genre's **persisted** names (ADR 0001 decision 9):
they are written into documents, stores and entry-point metadata, and none of
them changes when code moves between distributions.

>>> GENRE_NAME
'cutout_animation'
>>> ENTRY_POINT_GROUP, ENTRY_POINT_NAME
('an.genres', 'cutout_animation')
>>> RENDERER_NAME, LIBRARY_NAME
('cutout', 'cutan')
"""

#: The genre's slug: the ``an.genres`` entry-point name and the ``nw`` genre id.
GENRE_NAME: str = "cutout_animation"

#: The entry-point group ``an.genres.load()`` reads.
ENTRY_POINT_GROUP: str = "an.genres"

#: The entry-point name this distribution declares (``pyproject.toml``): the name
#: ``an`` used to declare for the in-distribution genre, so the handover was by name.
ENTRY_POINT_NAME: str = GENRE_NAME

#: Where the entry point points.
ENTRY_POINT_VALUE: str = "cutan.genre:CUTOUT"

#: The persisted renderer name of cut-out shots (``an.stage`` claims it).
RENDERER_NAME: str = "cutout"

#: The package whose data root holds the genre's asset library and projects
#: (``~/.local/share/cutan`` by default; ``CUTAN_HOME`` overrides it).
LIBRARY_NAME: str = "cutan"

#: The file, relative to a project folder, that says which projects store the
#: folder belongs to and what it last synced with it (``cutan.projects_store``,
#: cutan#91). Pushed with the project, so it is a key of the store too.
PROJECT_STORE_RECORD: str = ".an/projects_store.json"

#: The lowest ``an.genres.API_LEVEL`` this ``cutan`` runs against ("the lowest ``an``
#: it supports", ADR 0001 decision 8, said without a version pin: ``an``'s version is
#: assigned by CI at merge). Level 2 is the move itself: ``Genre.services``,
#: ``ActionKind.lowering``, ``EntityKind.swap_declaration`` and ``an.stage.rig``.
#: Level 3 is the public rig builder (an#338): ``an.stage.rig.build_rig_subtree``,
#: ``rig_origin``, ``RigDocument`` and ``omit_unset_rig_fields``. Level 4 is the rest
#: pose (an#339): ``register_rest_pose_migration`` and ``rig_rest_problems``. Level 5
#: is nested chains (an#340): ``build_rig_subtree(skip_slots=)``, ``slot_parent_chain``,
#: ``slot_node_paths``, ``rig_affordances``, ``RigError``.
#: Level 6: ``rest_pose_protection`` (an#407), which ``validate_character`` says aloud.
#: Level 7: the ``projects.dir.<library>`` service ``an init --id`` consults (cutan#91),
#: which places a cut-out project in the cache folder when the projects store is S3.
#: Level 8: ``EntityKind.landmarks`` (an#502), through which a character's hands are
#: named points (``stu@hand_r``) for the core's hold verbs.
#: Level 9: ``an.cli_status.failed`` (an#480), which ``an character`` commands return
#: to exit non-zero on a failure.
#: Level 10: ``an.stores._common.asset_references`` and ``asset_ref_problems`` (an#552).
#: Level 11: the first level whose every release ships ``an.stage.solve.solve_report``
#: (an#570 merged after level 10 was cut), which the body-continuity check reads.
#: Level 13: the names cutan's checks and pack read, public (an#710): ``an.ir.validate.rig_scope``,
#: ``an.semantic.matcher.lookup_method`` and ``as_choice``, ``an.audio.loudness.voice_loudness_offset``.
#: Level 14: ``EntityKind.shot_sizes`` (cutan#106), the rig's own bands for a viewpoint's size.
#: Level 15: ``an.project.gitignore_matcher`` (an#725, cutan#185); also the first level
#: after ``JsonSidecarStore.write_sidecar`` (an#688, cutan#181), ``phone_alphabet_of`` (an#721).
#: Level 17: ``an.ir.world.planes_at_infinity`` (an#735), the far-plate critic's set (cutan#177).
#: Level 18: ``EntityKind.contacts`` (an#519), a character's feet for the support check (cutan#201).
#: Level 20: ``EntityKind.view_for`` and ``WorldMember.facing`` (an#734), the rig view from the camera's yaw (cutan#173).
#: Level 22: ``an.stage.rig.rig_joint_affordances`` and ``rig.joints`` / ``rig.limits`` (cutan#121, cutan#246).
#: Level 23: ``an.stage.rig.built_slots`` (an#913), the slots the rig builder draws.
REQUIRED_AN_API_LEVEL: int = 23


def require_an() -> None:
    """Refuse, with an upgrade hint, to load against an ``an`` older than this ``cutan`` needs.

    >>> require_an()
    """
    import an.genres

    level = getattr(an.genres, "API_LEVEL", 0)
    if level < REQUIRED_AN_API_LEVEL:
        raise ImportError(
            f"cutan needs an.genres API level {REQUIRED_AN_API_LEVEL} or higher; this an "
            f"provides {level}. Upgrade an: pip install -U an"
        )


# The named style specs (package data, cutan#4): ``cutan.style_spec("south_park")``.
from cutan.styles import style_spec, style_specs  # noqa: E402

__all__ = [
    "ENTRY_POINT_GROUP",
    "ENTRY_POINT_NAME",
    "ENTRY_POINT_VALUE",
    "GENRE_NAME",
    "LIBRARY_NAME",
    "PROJECT_STORE_RECORD",
    "REQUIRED_AN_API_LEVEL",
    "RENDERER_NAME",
    "require_an",
    "style_spec",
    "style_specs",
]
