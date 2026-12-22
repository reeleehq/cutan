# cutan

cutan: cut-out animation, as a genre package on the `an` core.

`an` is the core of structured animation (scene documents, the timing kernel,
renderers, audio, storage, verification). A *genre* adds what one kind of
animation needs and registers it with the core; `cutan` is the first genre to
leave `an`: rigged characters, faces and expressions, lip-sync visemes, swap
sets and views, cut-out styles and impacts (ADR 0001 in `an`’s
`misc/docs/adr/`, tracked by an#225 under the epic an#231).

Rigged characters (`cutan.characters`), faces (`cutan.expression`), impacts
(`cutan.impacts`), the cut-out compile passes (`cutan.compile`), lip-sync
providers (`cutan.audio`), the style lint (`cutan.verify`) and the genre object
(`cutan.genre`) lived inside `an` until the P8 move (an#225); `an` keeps
warning aliases at the old import paths. Install it with `pip install "an[cutout]"`;
`an` finds it through the `an.genres` entry point.

The identifiers below are the genre’s **persisted** names (ADR 0001 decision 9):
they are written into documents, stores and entry-point metadata, and none of
them changes when code moves between distributions.

```pycon
>>> GENRE_NAME
'cutout_animation'
>>> ENTRY_POINT_GROUP, ENTRY_POINT_NAME
('an.genres', 'cutout_animation')
>>> RENDERER_NAME, LIBRARY_NAME
('cutout', 'cutan')
```

### Module Attributes

| [`GENRE_NAME`](#cutan.GENRE_NAME)            | the `an.genres` entry-point name and the `nw` genre id.                                                                                                                                 |
|------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`ENTRY_POINT_GROUP`](#cutan.ENTRY_POINT_GROUP)     | The entry-point group `an.genres.load()` reads.                                                                                                                                         |
| [`ENTRY_POINT_NAME`](#cutan.ENTRY_POINT_NAME)      | the name `an` used to declare for the in-distribution genre, so the handover was by name.                                                                                               |
| [`ENTRY_POINT_VALUE`](#cutan.ENTRY_POINT_VALUE)     | Where the entry point points.                                                                                                                                                           |
| [`RENDERER_NAME`](#cutan.RENDERER_NAME)         | The persisted renderer name of cut-out shots (`an.stage` claims it).                                                                                                                    |
| [`LIBRARY_NAME`](#cutan.LIBRARY_NAME)          | The package whose data root holds the genre's asset library and projects (`~/.local/share/cutan` by default; `CUTAN_HOME` overrides it).                                                |
| [`PROJECT_STORE_RECORD`](#cutan.PROJECT_STORE_RECORD)  | The file, relative to a project folder, that says which projects store the folder belongs to and what it last synced with it (`cutan.projects_store`, cutan#91).                        |
| [`REQUIRED_AN_API_LEVEL`](#cutan.REQUIRED_AN_API_LEVEL) | The lowest `an.genres.API_LEVEL` this `cutan` runs against ("the lowest `an` it supports", ADR 0001 decision 8, said without a version pin: `an`'s version is assigned by CI at merge). |

### Functions

| [`require_an`](#cutan.require_an)()     | Refuse, with an upgrade hint, to load against an `an` older than this `cutan` needs.   |
|-------------------------------------------------------------------|----------------------------------------------------------------------------------------|
| [`style_spec`](#cutan.style_spec)(name) | The style spec `name`, parsed: a new dict on every call.                               |
| [`style_specs`](#cutan.style_specs)()    | The names of the style specs that ship with `cutan`, sorted.                           |

### cutan.ENTRY_POINT_GROUP *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)* *= 'an.genres'*

The entry-point group `an.genres.load()` reads.

### cutan.ENTRY_POINT_NAME *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)* *= 'cutout_animation'*

the name
`an` used to declare for the in-distribution genre, so the handover was by name.

* **Type:**
  The entry-point name this distribution declares (`pyproject.toml`)

### cutan.ENTRY_POINT_VALUE *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)* *= 'cutan.genre:CUTOUT'*

Where the entry point points.

### cutan.GENRE_NAME *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)* *= 'cutout_animation'*

the `an.genres` entry-point name and the `nw` genre id.

* **Type:**
  The genre’s slug

### cutan.LIBRARY_NAME *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)* *= 'cutan'*

The package whose data root holds the genre’s asset library and projects
(`~/.local/share/cutan` by default; `CUTAN_HOME` overrides it).

### cutan.PROJECT_STORE_RECORD *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)* *= '.an/projects_store.json'*

The file, relative to a project folder, that says which projects store the
folder belongs to and what it last synced with it (`cutan.projects_store`,
cutan#91). Pushed with the project, so it is a key of the store too.

### cutan.RENDERER_NAME *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)* *= 'cutout'*

The persisted renderer name of cut-out shots (`an.stage` claims it).

### cutan.REQUIRED_AN_API_LEVEL *: [int](https://docs.python.org/3/builtins/functions.html#int)* *= 23*

The lowest `an.genres.API_LEVEL` this `cutan` runs against (“the lowest `an`
it supports”, ADR 0001 decision 8, said without a version pin: `an`’s version is
assigned by CI at merge). Level 2 is the move itself: `Genre.services`,
`ActionKind.lowering`, `EntityKind.swap_declaration` and `an.stage.rig`.
Level 3 is the public rig builder (an#338): `an.stage.rig.build_rig_subtree`,
`rig_origin`, `RigDocument` and `omit_unset_rig_fields`. Level 4 is the rest
pose (an#339): `register_rest_pose_migration` and `rig_rest_problems`. Level 5
is nested chains (an#340): `build_rig_subtree(skip_slots=)`, `slot_parent_chain`,
`slot_node_paths`, `rig_affordances`, `RigError`.
Level 6: `rest_pose_protection` (an#407), which `validate_character` says aloud.
Level 7: the `projects.dir.<library>` service `an init --id` consults (cutan#91),
which places a cut-out project in the cache folder when the projects store is S3.
Level 8: `EntityKind.landmarks` (an#502), through which a character’s hands are
named points (`stu@hand_r`) for the core’s hold verbs.
Level 9: `an.cli_status.failed` (an#480), which `an character` commands return
to exit non-zero on a failure.
Level 10: `an.stores._common.asset_references` and `asset_ref_problems` (an#552).
Level 11: the first level whose every release ships `an.stage.solve.solve_report`
(an#570 merged after level 10 was cut), which the body-continuity check reads.
Level 13: the names cutan’s checks and pack read, public (an#710): `an.ir.validate.rig_scope`,
`an.semantic.matcher.lookup_method` and `as_choice`, `an.audio.loudness.voice_loudness_offset`.
Level 14: `EntityKind.shot_sizes` (cutan#106), the rig’s own bands for a viewpoint’s size.
Level 15: `an.project.gitignore_matcher` (an#725, cutan#185); also the first level
after `JsonSidecarStore.write_sidecar` (an#688, cutan#181), `phone_alphabet_of` (an#721).
Level 17: `an.ir.world.planes_at_infinity` (an#735), the far-plate critic’s set (cutan#177).
Level 18: `EntityKind.contacts` (an#519), a character’s feet for the support check (cutan#201).
Level 20: `EntityKind.view_for` and `WorldMember.facing` (an#734), the rig view from the camera’s yaw (cutan#173).
Level 22: `an.stage.rig.rig_joint_affordances` and `rig.joints` / `rig.limits` (cutan#121, cutan#246).
Level 23: `an.stage.rig.built_slots` (an#913), the slots the rig builder draws.

### cutan.require_an()

Refuse, with an upgrade hint, to load against an `an` older than this `cutan` needs.

```pycon
>>> require_an()
```

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### cutan.style_spec(name)

The style spec `name`, parsed: a new dict on every call.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### cutan.style_specs()

The names of the style specs that ship with `cutan`, sorted.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### Modules

| [`art_brief`](cutan.art_brief.html.md#module-cutan.art_brief)             | What art a cut-out film needs, and how to ask an image generator for it.                                   |
|-----------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------|
| [`art_cli`](cutan.art_cli.html.md#module-cutan.art_cli)                 | `an art ...` — art from an image model, keyed and fitted for a cut-out art package (cutan#100).            |
| [`audio`](cutan.audio.html.md#module-cutan.audio)                     | The cut-out genre's lip-sync providers: letters, Rhubarb and word timings to mouth shapes.                 |
| [`bench`](cutan.bench.html.md#module-cutan.bench)                     | The cut-out genre's bench corpus: eight scenes that use characters, and their goldens.                     |
| [`body_attachment`](cutan.body_attachment.html.md#module-cutan.body_attachment) | Props that depict part of a character's body: the declaration, the geometry, the placement.                |
| [`carve`](cutan.carve.html.md#module-cutan.carve)                     | Carve: a photo or a video frame in, a matted, normalised, provenance-carrying cut-out part out (cutan#10). |
| [`characters`](cutan.characters.html.md#module-cutan.characters)           | Character art system: Spine-shaped descriptor + SVG sidecars.                                              |
| [`compile`](cutan.compile.html.md#module-cutan.compile)                 | The cut-out genre's compile passes, their lowering hooks and the visuals of its runtime.                   |
| [`conftest`](cutan.conftest.html.md#module-cutan.conftest)               | Doctest collection for `cutan`: `nw` is an optional dependency of `cutan.nw` only.                         |
| [`expression`](cutan.expression.html.md#module-cutan.expression)           | Facial expression for the cutout face (an#98, epic #9 Wave 6).                                             |
| [`genre`](cutan.genre.html.md#module-cutan.genre)                     | The cut-out animation genre, declared as one object.                                                       |
| [`impacts`](cutan.impacts.html.md#module-cutan.impacts)                 | Synthetic impact clips with exact ground truth, for scoring sub-frame timing.                              |
| [`library`](cutan.library.html.md#module-cutan.library)                 | The character analyser: legs, arms, views and mouth chart, derived from the rig.                           |
| [`marionette`](cutan.marionette.html.md#module-cutan.marionette)           | The marionette style's joints: a control bar, strings, hips (cutan#104).                                   |
| [`motion`](cutan.motion.html.md#module-cutan.motion)                   | The cut-out genre's motion presets: moves that name a rig's parts or swap its views.                       |
| [`pack`](cutan.pack.html.md#module-cutan.pack)                       | Check a cut-out production pack with cutan's own validators (cutan#87).                                    |
| [`pack_cli`](cutan.pack_cli.html.md#module-cutan.pack_cli)               | `an pack ...` — a production pack into a project (cutan#87).                                               |
| [`projects_cli`](cutan.projects_cli.html.md#module-cutan.projects_cli)       | `an projects ...` — a store-backed project from the shell (cutan#91).                                      |
| [`projects_store`](cutan.projects_store.html.md#module-cutan.projects_store)   | Where a cutan project's files are read from and written to: a disk folder or S3, by configuration.         |
| [`runtime`](cutan.runtime.html.md#module-cutan.runtime)                 | JavaScript the cut-out genre adds to the stage runtime (`visuals.js`: the mouth and eye).                  |
| [`styles`](cutan.styles.html.md#module-cutan.styles)                   | The named cut-out style specs, shipped as package data (cutan#4).                                          |
| [`verify`](cutan.verify.html.md#module-cutan.verify)                   | The cut-out style lint: measures a render against a named style spec.                                      |
