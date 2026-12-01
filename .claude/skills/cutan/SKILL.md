---
name: cutan
description: Use when making a cut-out animated character video with `an`: rigged characters, faces and expressions, lip-sync, turning and facing, motion, impacts, and named cut-out styles (South Park, OverSimplified, Kurzgesagt, Gilliam, Reiniger, Norstein). Triggers on "make a character", "an character new", "lip-sync", "expression", "turn around", "walk", "cutout", "in the style of", or any scene with a `character` entity.
---

# cutan: cut-out animation for `an`

`cutan` is the cut-out genre of `an` (`pip install "an[cutout]"`): rigged 2D characters drawn by the stage engine, faces and expressions, lip-sync visemes, swap sets and views, impacts (timing ground truth), and named cut-out styles. `an` finds it through the `an.genres` entry point and loads it with `an.genres.load()` (the CLI and `an.load(project)` do). The scene format, the project layout, the assets recipe and rendering are the `an` skill's; this one holds what is specific to characters.

- **Start a production from the library, not from an earlier video:** `an init <project>` then `an library checkout <project> cutan:kit.<style>` checks out the style's starter set in one call (style pack, narrator voices, recurring sets and props), pinned in `assets.lock.json`. A style kit carries no cast: make the production's own characters and cast their voices to the spec's roles. `--only <key>,...` / `--skip` take part of a kit (an#400). Today there is `cutan:kit.oversimplified`. Reuse anything else with `an library find --package cutan --style <style>` (or `--family cora`) and `an library checkout`. **Pass `--package cutan`**: `an library find` reads the core `an` library by default, and the cut-out assets (characters, styles, kits, studio props) are in `cutan`'s, so a bare `an library find --kind prop` says `0 match(es)`. Never copy another project's `assets/`. A new reusable asset goes back with `an library publish`, and a new style's set with `an library kit`.
- **Projects on S3** (`CUTAN_PROJECTS_BACKEND=s3` on the host; `CUTAN_HOME` forces local): `an init <id> --id --genre cutout_animation` creates the project in the cache folder (`~/.cache/cutan/projects/<id>`) and records which store it belongs to. Nothing uploads by itself: `an projects push <id>` writes what the folder changed since it last synced and never overwrites what another machine pushed (a `stale` file wants `an projects pull <id>` first; a `conflict`, both sides changed, needs `--force`); `--delete-missing` also deletes what the folder no longer has; the shot cache, shot archive, render work, reports and probes always stay local. `an projects pull <id>` reads a project back into that folder, the store winning over an unpushed local edit. A render reads the folder, so push after the takes and the cut are final.
- **A character:** `an character new <name> --offline` (a built-in factory; `an character --help` for builds, head scale, DiceBear styles; a new character stands on its feet: its `stage.at` is where its feet are, whatever its build — one made before 2026-10-09 is placed by the middle of its bones until `an character feet-origin <name>` converts it, which prints how far to move it in existing scenes), `an character add-views <name>` (a turnaround), `an character validate <dir>` and `an character contract` (what an illustrator must deliver; skill `cutan-art-package`).
- **Actions on a character:** `play` (a descriptor animation or a motion preset such as `hop`, `nod`, `walk`, `turn`), `expression` (a preset or axes on the face), and the dialogue sugar `maya [happy]: Hi!` (at an intensity from 0 to 1: `maya [angry 0.4]: Fine.`, an#253). An expression whose preset has a mouth form (`happy`, `sad`, `angry`, ...) shows that form on the mouth while the character is silent, and a line under it speaks on the same set. This needs the character's `viseme@<form>` set: `an character new` makes `happy` and `sad`; add another with `an character mouths <name> --variants angry`. `an validate` and the compiler say when one is missing (an#253). **A slight expression needs help to read** (cutan#58, cutan#61). `intensity` scales every brow and lid offset linearly. On a factory face (`--build stick --head-scale 1.7`, long hair) at 720p and `stage.scale: 1.5`, `angry` changes 9 of the lint's pixels at 0.35, 26 at 0.6 and 64 at 1.0 (pixels changed by more than 32 grey levels at its 320×180, where it sees from 8). At 1.0 the brows knit, the lids drop to the `HALF` glare and the mouth frowns. At 0.35 the brows tilt about 6°, which at full-figure framing reads as neutral. So for a reaction beat:
  - cut to the reacting character as a single (a closer `stage.scale`) or `push_in` on them;
  - at full-figure framing write a slight emotion as 0.5 to 0.6, not 0.3;
  - carry it with the gaze (`axes: {gaze_x: ...}` toward whoever caused it) and a body beat (`nod`, a small `shake`, an arm move). Gaze is what read in an end-user run;
  - a character made before cutan#61 lacks the `angry` mouth form and the `HALF` lid: `an character mouths <name> --variants angry` and `an character add-half-lid <name>` add them. Lines are lip-synced by the `offline` provider by default; `--lipsync rhubarb` or `whisper` choose another.
- **Styles:** the `cutan-style` skill applies a named style spec to a scene, renders, and lints the render against its targets (`python -m cutan.verify.style`).
- **Parts carved from a photo or a frame:** `cutan.carve` (`pip install "cutan[carve]"`): matte, neck cut, de-spill, normalise, and a prop folder whose descriptor carries the source; the `cutan-art-package` skill says how a carved part becomes a character's.
- **Art that shows part of a body** (a steering wheel with the driver's hands, a sleeve holding a cup), above all when an image model draws it: (1) **state the camera in the prompt, relative to the character**: "seen from in front of the driver, through the windscreen: the backs of his fingers curl over the rim towards the camera, his forearms go back behind the wheel to his shoulders"; never only "hands on a steering wheel", which models draw from the driver's seat. Better still, draw only the object and keep the hands as the rig's own parts. (2) **Declare it once, in the character's units**, in the prop's `prop.json` under `metadata.body_attachment`: `{"character": "paul", "view": "front", "sockets": [{"bone": "arm_l", "at": [u, v]}, {"bone": "arm_r", "at": [u, v]}]}`. `view` is the character's view the art is drawn in (`front`, `three_quarter`, `side`, `back`, any key of its `view` set, or `first_person` when the camera IS the character); each socket says where, in the art's 0..1 coordinates (outside the image is fine), that limb's joint would be on the character's REST view (the shoulder, for an arm; `arm_l` is the viewer's left on the unmirrored factory rig). One socket needs `scale` (the prop's scale relative to the character's). A scene binds a reusable prop to another character with `overrides: {body_of: jerry}`. (3) **Do not place it**: leave out `stage.at` on the prop entity and every shot derives its place and size from the character's (the `body_placement` compile pass), so a two-shot and a close-up cannot drift apart. `cutan.body_attachment.place_body_prop(...)` gives the same numbers when you must place one by hand. `an validate` checks every shot (`cutout.body_attachment`): first-person art with the character on screen, a view other than the character's, crossed limbs, a mirrored character with an unmirrored prop, a size off the declared relation by more than 5%, or a socket farther than a quarter of the shoulder span from its bone are errors, and the message says where it belongs; `cutout.body_attachment_consistency` flags the same prop changing size or place on the body between shots. Reported as info and not measured: a character in a view other than its rest view, a rotated prop or character, art the store cannot measure; **motion during the shot** is followed, not just checked (cutan#104): when the character moves (a tween or play on it or its parts, or any joint, `pin`, `pull` or hold that makes the shot solve) and the prop is placed by its body with no motion of its own, each socket becomes a `pin` from its point on the art to the character's bone, so the prop travels with the torso as it nods; `cutout.body_attachment` in `an validate` reports a pin the motion pulls off its bone (with the time), and a prop whose declared sockets do not fit the character's bones to within half a pixel (it is then placed once, not followed). A prop you tween yourself, or place by hand with `stage.at`, is left alone. It trusts the sockets you declared: look at one probe frame.
- **Impacts:** `an impacts clip` renders controlled test footage with exact ground truth. `--rise-sd/--fall-sd/--brake-sd` spread each stroke's timings (recorded per event in `truth.json`), and `--arc-radius` swings the ball on an arc instead of a straight fall (cutan#27).
- **Changing cutan itself:** `cutan/CLAUDE.md` and the `cutan-dev-*` skills.

- **Several shots of one place** (a two-shot and its close singles, a car and the road): describe the place once as the scene's `world` and give each shot a `viewpoint` (ADR 0009 in `an`; grammar and example in `an`'s skill reference `scene-and-shots.md`, "One world, many shots"). Characters are members at `[x, y, z]` with a `height`; a body-attached prop is `attached: {to: paul}` with no position and no `stage.at`, so the `body_placement` pass places it from the character's DERIVED placement in every framing and the wheel-to-Paul ratio cannot drift; a viewpoint `subject: paul, size: close_up` is a camera computed from the rig's measured extent (`SHOT_SIZES` is a human-proportion table until this genre registers rig landmarks: a factory head is 36 % of the body, so `close_up` cuts at the shoulders). `an validate` says what the world added, where a hand placement disagrees, and when two characters swap sides across a cut; `an world show <dir>` prints each framed shot as compiled. Views are not chosen from the viewpoint yet (a reverse angle still needs `view: back` by hand) and gaze is not checked against it: filed.

## Holding things: pick up, carry, put down, hand over, swap (an#502)

**Anything that falls, drops, tips over, knocks something else over, or a character who trips: the `cutan-physics` skill** (and its `cutan-physicist` subagent).

Never fake a hand-over with swap slots on the hands and a free prop flown between them. The core's hold verbs (`an` skill, `references/holding-things.md`) move the item between holders and move the hand to it; this genre names the hands: **`<character>@hand_r`** and **`@hand_l`** (`cutan.characters.hands`: the far end of the arm's chain, the forearm when the rig has an elbow, a `hand_r` part's middle when one is drawn; a `hand_r` bone, when a rig has one, wins). `hand_l` is the viewer's left on the unmirrored rig, so a character mirrored with a negative `scale_x` reaches toward the viewer's left with `hand_r`.

```yaml
# yaml shot:     solve: {ground: 502}      (the floor line, stage y)
# yaml entities: the item is its own prop, drawn over its carrier
- {kind: prop, id: musket, store: props, ref: weapon-musket-os, stage: {at: [-640, 480], scale: 0.706, after: stu}, overrides: {held_by: ground}}
# yaml actions
- {kind: grasp, by: stu@hand_r, item: musket, start: 2.0, reach: 0.55}          # bends to reach the floor
- {kind: place, item: musket, onto: nap/arm_r/weapon, start: 7.0}                # into the figurine's hand
- {kind: swap, holder: nap/arm_r/weapon, take: musket, give: sword, by: stu@hand_r, start: 10.4}
- {kind: release, item: musket, at: 13.4, onto: ground@-420, arc: 60}           # tossed onto the floor
```

- **The socket of a figurine** is its weapon slot's node (`nap/arm_r/weapon`): the item's grip goes to that node's pivot, aligned with it, at the item's own size. Draw the free item at the size the figurine's own drawing had (the stage scale that gives the same scene px per unit), and switch the figurine's own swap set to its empty key at 0 (`set nap/arm_r/weapon weapon none`) so only the free item is drawn. A figurine that never moves a hand is held still; it is not solved.
- **What a hand can reach.** A one-piece arm (a carved stick figure's, the factory's) reaches only points at its length from the shoulder: the body bends at the hip (`lean`, up to 60° by default) to bring nearer and farther points in, its head and other arm bending with it, its legs planted. Measured on the carved Stu at stage scale 2: an item lying on the floor beside him takes a 35-45° bend; his far hand handing something across his body to a figurine he stands next to took 71° (refused at the 60° default, with "move stu about 22 px to the right"). The factory figure (long legs, no knee) cannot reach the floor at all: put what it picks up on a crate or a table (`held_by: crate@top`, a socket bone at the height of the item's grip), or stage the character closer. A crouch (legs that bend) is not built.
- **`an validate` says it** when a hand cannot arrive (`unreachable_hold`, with which way and how far to move the carrier), when holds contradict (`hold_conflict`), and when an item lay above the floor when it was taken (`floating_item`: say `held_by: ground`). Fix the staging, never the hold.
- A carried item turns to how the hand holds things over the retract (`align`, as the figurine holds it: drawn as it is along the arm), mirrors when the character turns round, and keeps its pose at every change of hands. Lip-sync, gaze and expressions are untouched.

## Turning and facing

An `an character new --offline` character carries a **turnaround** (an#197): a `view` swap set with keys `front` (its rest), `three_quarter`, `side` and `back`, drawn on the head and torso, plus a **pose per view** in the descriptor's `swap_poses`: the back hides the whole face, the profile hides the far eye and arm and slides the near eye and the mouth to the edge, the three-quarter shifts the face toward the facing side. `side` is drawn facing the **viewer's right**; a negative `scale_x` on the character root mirrors it to face left.

- **In a world shot, the view follows the camera** (cutan#173, an `an` with `EntityKind.view_for`): give a world member a `facing` (a yaw in degrees, 0 along +z, positive toward +x) and the character takes the `view` whose range holds the camera's angle about it (front to 22.5°, three-quarter to 67.5°, side to 112.5°, back past that), at t=0, ahead of your own `view` swaps, which win. A profile is given only on the side its art faces; on the other side it shows from the front or back until a mirror channel exists (reeleehq/an#868). A member with no `facing` is unchanged.

- **Eyeline lint** (`cutout.eyeline`, a warning, cutan#173): in a profile (`side`) or three-quarter view, a speaker should face the one character it speaks to (placed with `at`), and a shot/reverse-shot pair in one set (same environment) should face opposite ways, or the cut jumps the line. A `front` character is not judged (it looks at the camera; direct it with gaze). Fix: turn one of them (`scale_x: -1` set at 0, or `args: {to: side, direction: left}`); a turn toward the listener during the line already clears the warning. The rules and their seams are in `cutan/verify/eyeline.py`.
- **A turn:** `{kind: play, target: ned, animation: turn, args: {to: back}, start: 1.2}` — `scale_x` squashes through 0 and the view swaps at the edge-on midpoint (0.3 s by default; `duration` stretches it). Face a profile left with `args: {to: side, direction: left}`. **A turn played by name opens from where the timeline left the character** (an#203): the compiler reads the latest earlier `scale_x` on the entity (an earlier turn, or your own set/tween) and fills in `from_direction`, so a chain needs none by hand:

  ```yaml
  # front -> side (facing left) -> back, one character, one shot
  - {kind: play, target: ned, animation: turn, args: {to: side, direction: left}, start: 1.0}
  - {kind: play, target: ned, animation: turn, args: {to: back}, start: 2.5}
  - {kind: play, target: ned, animation: turn, args: {to: front}, start: 4.0}
  ```

  An explicit `from_direction` is kept, and `an validate` warns when it contradicts the timeline (the character would flip to the other side before turning). In Python, `cutan.motion.turn(...)` builds the tweens straight away and cannot see the timeline: pass `from_direction` there, or append the `PlayAction` instead.
- **A cut to a view** (no animation): `{kind: set, target: ned, property: view, value: side, at: 0.0}` — on the CHARACTER itself, which the compiler fans out to every slot the set draws on and poses the face; add `{kind: set, target: ned, property: scale_x, value: -1.4, at: 0.0}` (minus the stage scale) to face left.
- **A view holds for its shot only.** Every shot is compiled on its own (by design), so a character that turned its back at the end of one shot needs the `set … view back` (and any negative `scale_x`) again at `at: 0.0` in the next. `an validate` warns when a character ends a shot turned (a view other than `front`, or facing left) and the very next shot has it without setting its view (or its `scale_x`, for the facing) at 0, and gives the line; setting them there — to `front` and a positive `scale_x` for a deliberate reset — silences it.
- **Legs in profile:** the side view keeps both legs — the near one (`leg_r`) forward and drawn over the far one (`leg_l`), overlapping at the hip, feet apart — so a walk in profile has two legs to alternate (rotate `leg_l`/`leg_r` about the hip; the view's own splay is the rest your tweens override while they run). A character given its views before an#203 keeps the old one-leg profile until `an character add-views <name>` is run again (it rewrites the poses; the art is unchanged).
- **Walking the way he faces:** a face drawn turned to one side (a carved `dozy`, `rage`, a photo profile) makes the character face that way whatever its view, and a walk never turns him. Declare it once in `character.json`, `metadata.faces: {face: {dozy: left, rage: left}}` (any swap set: `view: {side: right}`; a key not listed is a front face, not judged), and `an validate` (`facing_travel`, an#818) warns when he travels the other way: "'stu' moves right while facing left, from 4.90 s to 10.00 s". Fix it with flip-to-turn (the negative `scale_x`) before the walk; `turn` and `facing_at` still assume unmirrored art faces right (cutan#210), so for art drawn facing left set `scale_x` yourself. A carried item mirrors with him, so lettering on it reads backwards: give the item a pre-flipped drawing and set it while he is mirrored (an#819). A floor prop he must pass in front of: put it a little upstage of his feet (equal foot lines give no depth cue) and list him after it, with no `stage.after` that puts him before it (no check yet: an#820).
- **Looking at someone:** in Python, `cutan.motion.face_toward(shot, "ned", "carl", view="side", mall=mall)` returns the `turn` whose `direction` points at `carl`'s stage position.
- The face keeps working in every view: blinks and gaze run on the visible eye (a posed pupil still follows `gaze_x`), and lip-sync runs on the mouth in `front`, `three_quarter` and `side`; under `back` the mouth is hidden with the rest of the face, so a line said with the back turned is heard, not seen.
- **Never hide a face with `alpha` sets on `ned/head/left_eye`, `…/left_pupil`, `…/mouth` …** — that is what the view's pose is for, and a hand-set alpha on a face node overrides the view (authored wins) until the shot ends.
- **A face drawn differently in a view gets its own set, not a hide** (an#220): declare `eyelid@side` (`{OPEN, CLOSED}` → the profile's eye attachments, carried by the eye slots) and `viseme@side` (the profile's mouth shapes, on the mouth slot) and whenever `side` is in force the lids (blinks, expressions, a played `blink`) and the mouth (lines that start in it, and its rest between them) draw from them — the same for any view key (`eyelid@back` …). A view set lacking a key a line uses falls back to the plain set with a warning. A profile head carved with its eye and mouth baked in: carve them out as these per-view parts instead of hiding the face slots in `swap_poses` — **`an validate` warns when a line is spoken while the speaker's view hides its mouth** (alpha 0).
- **Characters made before an#202 (the turnaround) need `an character add-views <name>`** before any `view` set or `turn`; validate and compile both say so. A DiceBear or hand-drawn head cannot be turned by the factory; `an character contract` says how an illustrator declares views (`asset_sets.view` + `swap_poses`).

## Half-closed eyes (cutan#65)

A partial lid (`lid_open` between -0.35 and -0.85: a squint, suspicion, annoyance, `disgusted`) picks the eyelid set's `HALF` drawing; a rig with only `OPEN` and `CLOSED` shows the eyes OPEN, and `an validate` says so. An `an character new` character has one since cutan#61, and `angry` uses it as its glare. `an character add-half-lid <name>` makes the `HALF` drawing from the rig's own lids (the closed lid cut to its top half, under the open eye's outline; `--fraction` sets how far it closes) and maps it, for the factory's eyes or any SVG eye pair that shares a view box. A raster or differently boxed eye needs a hand-drawn `half` attachment mapped as `HALF` in `asset_sets.eyelid`.

## How big an eye is on screen (cutan#66)

A factory character's eye is about **9.4 px wide and 6.7 px tall at `stage.scale: 1`**, whatever the build (`regular`, `tall`, `squat`, `stick`: the face does not grow with the body), times `--head-scale`. A blink is a change of that size, so in a wide shot at 720p it reads as a dot that vanishes for a few frames. To make a blink or a lid read, frame the character so the eye is about 20 px or more: `stage.scale` ≈ 2.1 at head scale 1, or a close single, or `push_in` where the style allows it. A silhouette style that allows only `hold` and pans (Reiniger) has no push-in: scale the character, or let the head, gaze and arms carry the beat. A closed lid covers the eye white with a margin (`LID_COVER_PAD`), so no ring shows round a closed eye; a character built before that keeps its old lids until `an character add-gaze <name>` redraws its factory eyes.

## Speech without a mouth: how big the pulse is (cutan#67)

A silhouette, a baked face or a mime speaks by `speech: pulse` (`speech.pose_only`): on each syllable the head stretches its `scale_y` by `strength` (default 0.06) over `attack` (0.06 s) and settles over `release` (0.1 s). Measured: a factory head is 96 px tall at `stage.scale: 1` for every build, so the default pulse moves the head's top edge about **6 px for about 1.5 frames at 24 fps**. In a full-figure shot at 720p that is a small change; the second end-user test (Reiniger) saw it as faint, and a line read through a hop and a glance instead. To make it read: raise it on the character (`speech: {method: pulse, args: {strength: 0.12, release: 0.14}}` in its descriptor; 0 is a mime), frame closer, or carry the line's first beat with a `nod` or a `hop` and a gaze. A style whose guidance mimes (Reiniger) keeps the default and lets the body act.

## Walking: gaits (an#224)

`{kind: play, target: ned, animation: walk, args: {distance: 320, gait: bounce}}`. A walk's **gait** is a locomotion method chosen by what the character affords; with none asked, it is `legs` when the rig has a leg pair (`leg_l`/`leg_r` with art) and `glide` otherwise. Ask for one with `args: {gait: …}`, or declare `"gait": "…"` in `character.json` for every walk of that character. A style can prefer another (its `policy:`, carried by the StylePack the scene names: South Park walks its legged figures with `bounce`), and so can a shot's `policy` field (in its ` ```yaml shot ` block, `policy: {locomotion: [loco.glide]}`); your `gait`, or one the character declares, always wins (the `cutan-style` skill, step 3).

| gait | needs | reads as |
|---|---|---|
| `legs` | legs | legs swing in profile, lift facing the camera; body bobs, arms counter-swing |
| `profile` | legs + a side view, in force when the walk starts | the four-pose profile walk (contact, down, passing, up); Reiniger |
| `shuffle` | legs | short quick steps, feet barely lifting |
| `hem` | legs (the two hem halves of a robe) | hem halves tilt as mirror images (the hem opens and closes), body sways; in profile they swing like legs |
| `waddle` | nothing | body rocks foot to foot and bobs (legs lift if any) |
| `hop` | nothing | the figure jumps every step |
| `bounce` | nothing | slides with a pronounced bob, feet flick: South Park |
| `glide` | nothing | slides, leaning into the move, gentle bob: robe figures, the legless default |
| `rock` | nothing | the old legless walk: body rocks about its origin and bobs |

- **Lengths scale with the figure**: `step_length`, `bob` and `hop_height` default to values for a figure at scale 1 and grow with its stage scale (a `scale: 2` character steps twice as far); pass them to set scene px outright. Every parameter and its per-gait default: `misc/docs/locomotion_gaits.md`.
- **A gait the character cannot do is never silent**: `an validate` warns (`cutout.walk_gait`) with the gait it will use instead and what to add (`profile` on a front-only character: `an character add-views <name>`); the compile records it, fatal under `--strict-assets`. `an character capabilities <name>` lists every gait that applies and why the others do not.
- A walk never turns the character: `turn` first, then `walk`.

### Addressing a character's parts

A target is `<entity id>/<node>`. By default the rigs are FLAT except the face, whose parts are children of the head: `ned/head/mouth`, never `ned/mouth`. A character whose `character.json` says `"nesting": "bones"` (an#340) nests every part under the part of its parent bone, so its paths follow the chain: `ned/torso/arm_r`, `ned/torso/head/mouth`, and with an elbow `ned/torso/arm_r/fore_r` (`an validate` names the right path when a target misses: `did you mean 'ned/torso/arm_r/fore_r'?`). The node paths each rig builds, for an entity with id `c` (generated from the code; `tests/test_skill_rig_paths.py` fails if this list drifts):

<!-- rig-paths:begin (generated by tests/test_skill_rig_paths.py; do not edit by hand) -->
| rig | node paths |
|---|---|
| `an character new --offline` (default) | `c`, `c/arm_l`, `c/arm_r`, `c/head`, `c/head/left_brow`, `c/head/left_eye`, `c/head/left_pupil`, `c/head/left_sclera`, `c/head/mouth`, `c/head/right_brow`, `c/head/right_eye`, `c/head/right_pupil`, `c/head/right_sclera`, `c/leg_l`, `c/leg_r`, `c/torso` |
| `new_character(..., gaze=False)` | `c`, `c/arm_l`, `c/arm_r`, `c/head`, `c/head/left_brow`, `c/head/left_eye`, `c/head/mouth`, `c/head/right_brow`, `c/head/right_eye`, `c/leg_l`, `c/leg_r`, `c/torso` |
| the default rig with `"nesting": "bones"` (an#340) | `c`, `c/leg_l`, `c/leg_r`, `c/torso`, `c/torso/arm_l`, `c/torso/arm_r`, `c/torso/head`, `c/torso/head/left_brow`, `c/torso/head/left_eye`, `c/torso/head/left_pupil`, `c/torso/head/left_sclera`, `c/torso/head/mouth`, `c/torso/head/right_brow`, `c/torso/head/right_eye`, `c/torso/head/right_pupil`, `c/torso/head/right_sclera` |
| no descriptor (the placeholder rig) | `c`, `c/head`, `c/head/hair`, `c/head/left_brow`, `c/head/left_eye`, `c/head/mouth`, `c/head/right_brow`, `c/head/right_eye`, `c/left_arm`, `c/right_arm`, `c/torso` |
<!-- rig-paths:end -->

- **Rotation is radians, clockwise on screen** (y points down). An arm hangs from its shoulder, so a positive `rotation` swings its hand toward the viewer's LEFT: on an `an character new` character `arm_l` hangs on the viewer's left and `arm_r` on the right, so `+1.2` raises `arm_l` out to the side and swings `arm_r` across the chest, and `arm_r` is raised with a NEGATIVE angle (`-2.1` is up and out; alternate `-2.6`/`-2.2` for a wave — the same in front and three-quarter view). Another rig may put its arms the other way round: read the side off `an.motion.rest_pose(shot, "c/arm_r", mall=mall)["x"]` (negative is the viewer's left).
- **Joints that cannot fold through themselves:** `an character add-limits <name>` writes a range on the neck, the shoulders (and an elbow's or wrist's, when the arm has them) by part type; it matters only where a shot `pin`s or `pull`s a part, which then stops at the range or is refused (`unreachable_pin`) instead of folding the limb through itself. `--style marionette` writes the loose ranges of a puppet. A character made before keeps free pins until you run it.
- **Hands on a prop's grips (a wheel, a handlebar, a rope):** `an character add-forearms <name>` splits a factory character's arms at the elbow and gives each a hand (bones `forearm_l/r`, `hand_l/r`; `nesting: bones`, so paths are `ned/torso/arm_r/forearm_r/hand_r`; at rest the arm looks as it did), then `an character add-limits <name>` bounds the elbow and wrist. Declare the prop's grips as slotless bones (`cutan.carve.write_prop(landmarks={"grip_l": (x, y), "grip_r": (x, y)})`, or bones in `prop.json`), and pin the hands on: `{kind: pin, point: ned/hand_r@hand_r, to: wheel@grip_r}` (name the part, `ned/hand_r`, then its bone). The solver keeps both hands on their grips at every frame while the torso nods or the wheel turns (tween `ned/torso` and `wheel` as usual); it refuses a grip beyond reach with where to put it (`unreachable_pin`: move the wheel nearer, or scale the pair together in a close-up so the grip stays at the same fraction of the arm). Keep each grip within its arm's reach (the arm's length from the shoulder; a pin does not lean the torso, tween it yourself). Holds still say `ned@hand_r` (`grasp by: ned@hand_r`). A one-piece arm is still pinned the same way (`ned/arm_r@hand`) but reaches only at arm's length.
- **An elbow on a carved rig's one-stroke arms** (the OverSimplified persona's `(` `)`, cutan#208): `an character add-forearms <name>` sees raster arms and cuts each stroke across at `--elbow-at` (default 0.5) of its painted length (`cutan.characters.carved_arms.split_carved_arms`): `arm_*` keeps the upper half, a `forearm_*` slot hinges on the stroke's centre line at the cut, both halves get a cap of the stroke's ink on the elbow, a slotless `hand_*` bone sits at the stroke's end, and the rig nests by bones (paths `stu/torso/arm_r/forearm_r`, `stu/torso/head`). So a figure can carry a cup the way OverSimplified draws one: `held_by: stu@hand_r` on the mug (with `held_rotation: 0.0` to start it upright), `set stu/torso/arm_r rotation -0.1` and `set stu/torso/arm_r/forearm_r rotation 1.45` at 0 (the forearm across his front, the stroke's end in the handle). A carried item turns with the forearm: keep the forearm's total turn (upper + fore) near the carrying pose's when the arm moves, or the cup tips over in his hand. Nesting changes what a swap pose hides: a drawn face on a `face` bone under the head would draw INSIDE the head its pose hides, so the split moves that bone under the torso at the same place, as the flat rig drew it (and says so); such a face does not turn with a head tween, so tween `stu/torso/face` with `stu/torso/head`.
- **An elbow (a forearm that bends)** on a character the factory did not draw needs `nesting: bones` and a second bone, so edit the descriptor (for a factory character use `add-forearms` above). The factory's arm is ONE drawing (shoulder at the top of a 64x256 art box, hand at the bottom); split it in two with viewBox crops and hang the forearm from the arm bone, with its rest bend:
  ```python
  from pathlib import Path
  from cutan.characters.schema import Attachment, Bone, CharacterDescriptor, Slot
  d = Path("assets/characters/ned")
  desc = CharacterDescriptor.model_validate_json((d / "character.json").read_text())
  svg = (d / "parts/arm_r.svg").read_text()
  box = 'viewBox="0 0 64 256" width="64" height="256"'
  (d / "parts/upper_r.svg").write_text(svg.replace(box, 'viewBox="0 0 64 128" width="64" height="128"'))
  (d / "parts/fore_r.svg").write_text(svg.replace(box, 'viewBox="0 128 64 128" width="64" height="128"'))
  desc.nesting = "bones"
  desc.skins["default"].slots["arm_r"]["arm_r"] = Attachment(path="parts/upper_r.svg", anchor=(0.5, 0.0))
  desc.bones.append(Bone(name="fore_r", parent="arm_r", y=128, rotation_deg=-40))   # the elbow, and its rest bend
  desc.slots.append(Slot(name="fore_r", bone="fore_r", draw_order=2, attachment="fore_r"))
  desc.skins["default"].slots["fore_r"] = {"fore_r": Attachment(path="parts/fore_r.svg", anchor=(0.5, 0.0))}
  (d / "character.json").write_text(desc.model_dump_json(indent=2))
  ```
  Then `ned/torso/arm_r` raises the whole arm (forearm and hand follow) and `ned/torso/arm_r/fore_r` bends the elbow; a `rotation` tween is absolute, so `to: 0` straightens it. Each part's `anchor` is its joint (top centre), and its attachment offset stays 0. A part drawn behind its parent, or an unrelated part between a chain's parts in `draw_order`, is fine (the stage reorders and, if needed, paints the rig from one global order, an#403 / an#430). The cut through one drawing leaves a small seam at the elbow: a drawn joint cap (a circle at the forearm's top) hides it. The new files are your art: stamp their source (`an` skill, *Crediting your own art*) or `an credits` lists them UNVERIFIED. `an character validate` and `an character capabilities` (which then lists `rig.hierarchy`) check the result.
- `scale_x: -1` on the entity mirrors the whole character (a turn to face the other way): the arms swap sides on screen, and each is still raised by the same sign — `arm_l` with a positive angle, now on the viewer's right.

<!-- vocabulary:begin (generated by `python -m an.semantic.docs --write`; do not edit) -->
## Vocabulary (generated)

The names and methods the `cutout_animation` genre adds to the core vocabulary, with their versions and the spectrum levels each accepts (levels as in the `an` skill's vocabulary section, which lists the core names). `an.semantic.vocabulary()` returns the whole list as data. Regenerate with `python -m an.semantic.docs --write <this file> --owner cutout_animation`.

### Action kinds

| Name | Version | Levels | What it is |
|---|---|---|---|
| `play` | 1 | a | play a named animation (an action / animation clip) of the target entity's descriptor, falling back to a motion preset |
| `expression` | 1 | a | hold a facial expression (an expression-sheet preset) on a character |

### Entity kinds

| Name | Version | Levels | What it is |
|---|---|---|---|
| `character` | 1 | a | a rigged cut-out character: a skeleton of bones with slots, drawn by the stage engine; its nodes are stage nodes |

### Motion presets

| Name | Version | Levels | What it is |
|---|---|---|---|
| `pop_in` | 1 | a, b-name | Grow from nothing to full size, overshooting and settling (an entrance). |
| `hop` | 1 | a, b-name | Jump up by `height` scene pixels and land back where it started. |
| `shake` | 1 | a, b-name | Tremble side to side `cycles` times and come back to rest (on `x`). |
| `slide_in` | 1 | a, b-name | Whip in from `distance` pixels off to one side, overshoot, and settle. |
| `slide_out` | 1 | a, b-name | Exit `distance` pixels off to one side, accelerating (an exit). |
| `squash_stretch` | 1 | a, b-name | Squash (wide and short), stretch (narrow and tall), then settle. |
| `crawl` | 1 | a, b-name | An opening crawl: lay `target` on a plane tilted away, and slide it up and away. |
| `nod` | 1 | a, b-name | Dip the head `count` times (a rotation of `<target>/<part>`). |
| `point` | 1 | a, b-name | Swing an arm out to point, hold it, and lower it again. |
| `waddle` | 1 | a, b-name | A walk cycle for a rig with no legs to animate: rock and bob per step. |
| `turn` | 2 | a, b-name | Turn a character to the view `to` — the classic cut-out turn. |
| `walk` | 4 | a, b-name | Walk: the body travels on `x` while the gait moves it — legs that alternate, a hop, a bounce, a glide (an#214, an#224). |
| `speech_pulse` | 1 | a, b-name | Pulse a part on each syllable: speech carried without a mouth. |
| `trip` | 1 | a, b-name | A trip (cutan#203): the foot is caught, and the body pitches forward about the planted foot's toe, arms reaching out; it catches itself and comes back upright (`recover`, the default) or falls on its face. |

### Expression presets

| Name | Version | Levels | What it is |
|---|---|---|---|
| `neutral` | 1 | a, b-name | the rest face: every axis at its neutral value |
| `happy` | 1 | a, b-name | expression-sheet preset: brow_angle_l +0.1, brow_angle_r +0.1, brow_height_l +0.2, brow_height_r +0.2, lid_open_l -0.2, lid_open_r -0.2; mouth form 'happy' |
| `sad` | 1 | a, b-name | expression-sheet preset: brow_angle_l +0.6, brow_angle_r +0.6, brow_height_l +0.3, brow_height_r +0.3, lid_open_l -0.3, lid_open_r -0.3; mouth form 'sad' |
| `angry` | 2 | a, b-name | expression-sheet preset: brow_angle_l -0.8, brow_angle_r -0.8, brow_height_l -0.6, brow_height_r -0.6, lid_open_l -0.45, lid_open_r -0.45; mouth form 'angry' |
| `surprised` | 1 | a, b-name | expression-sheet preset: brow_angle_l +0, brow_angle_r +0, brow_height_l +1, brow_height_r +1, lid_open_l +0.4, lid_open_r +0.4; mouth form 'surprised' |
| `afraid` | 1 | a, b-name | expression-sheet preset: brow_angle_l +0.5, brow_angle_r +0.5, brow_height_l +0.7, brow_height_r +0.7, lid_open_l +0.5, lid_open_r +0.5; mouth form 'afraid' |
| `disgusted` | 1 | a, b-name | expression-sheet preset: brow_angle_l -0.3, brow_angle_r -0.3, brow_height_l -0.3, brow_height_r -0.3, lid_open_l -0.4, lid_open_r -0.4; mouth form 'disgusted' |
| `thinking` | 1 | a, b-name | expression-sheet preset: brow_angle_l +0.3, brow_angle_r -0.1, brow_height_l +0.5, brow_height_r -0.2, lid_open_l -0.1, lid_open_r -0.1 |
| `skeptical` | 1 | a, b-name | expression-sheet preset: brow_angle_l +0, brow_angle_r -0.2, brow_height_l +0.6, brow_height_r -0.3, lid_open_l +0, lid_open_r -0.2 |
| `amused` | 1 | a, b-name | expression-sheet preset: brow_angle_l +0.05, brow_angle_r +0.05, brow_height_l +0.1, brow_height_r +0.1, lid_open_l -0.1, lid_open_r -0.1; mouth form 'happy' |

### Methods, by aspect

Default chains: **locomotion** `loco.legged_cycle` → `loco.glide`; **speech** `speech.mouth_chart` → `speech.pose_only`; **expression** `expr.full_face` → `expr.without_brows`. 
`an character capabilities <name>` says which apply to a character and what is missing for the rest.

| Aspect | Method | Spelled | Version | Requires | What it is |
|---|---|---|---|---|---|
| locomotion | `loco.legged_cycle` | `legs` | 2 | `limbs.legs` | a legged walk cycle: in profile the legs swing about the hip in opposition, facing the camera the stepping leg lifts; the arms swing against the legs |
| locomotion | `loco.glide` | `glide` | 2 | nothing | the figure slides, leaning into the move with a gentle bob; no limb moves (a robe figure, a ghost, a sack — the default for any figure without legs) |
| locomotion | `loco.profile_cycle` | `profile` | 2 | `limbs.legs`, `swap.view:side` | the four poses of a walk seen in profile (contact, down, passing, up): with a side or three-quarter view showing the legs swing about the hip in opposition and the body sinks after each contact and rises before the next; asked while another view shows, it walks as legs (Reiniger's silhouettes, any figure drawn side-on) |
| locomotion | `loco.shuffle` | `shuffle` | 2 | `limbs.legs` | the feet barely leave the ground: short, quick steps with little bob and arms close to the body (the old, the tired, the cautious) |
| locomotion | `loco.hem_sway` | `hem` | 2 | `limbs.legs` | a robe figure's walk: the leg slots are the two halves of the hem, which tilt about the hip as mirror images (the hem opens and closes) while the body sways and bobs facing the camera; in profile they swing like legs |
| locomotion | `loco.waddle` | `waddle` | 2 | nothing | the body rocks from foot to foot and bobs on each step; legs, if any, lift in turn (a penguin, a toddler, a squat figure) |
| locomotion | `loco.hop` | `hop` | 2 | nothing | the whole figure jumps on every step while it travels (a bird, a kangaroo, a gleeful character, anything drawable) |
| locomotion | `loco.bounce` | `bounce` | 2 | nothing | the body bobs on every step while it slides; legs, if any, only flick (the South Park walk) |
| locomotion | `loco.rock` | `rock` | 2 | nothing | no leg moves: the body rocks side to side and bobs once per step while it travels (a blob, a sack, anything drawable) |
| speech | `speech.mouth_chart` | `mouth_chart` | 1 | `face.mouth` | lip-sync on the character's mouth chart: the line's visemes swap the mouth drawings (the nine Rhubarb shapes, or the character's own set) |
| speech | `speech.pose_only` | `pulse` | 1 | nothing | no lip-sync: the head (or the body) pulses on each syllable, so a baked face or a mime still reads as speaking |
| expression | `expr.full_face` | `full_face` | 1 | `face.brows` | the expression acts with the whole face: the brows rise, knit and tilt, the lids open and close, the pupils move and the mouth takes the preset's form |
| expression | `expr.without_brows` | `without_brows` | 1 | nothing | the brows cannot be seen acting (covered, or not drawn): the lids, the gaze and the mouth form carry the expression |
<!-- vocabulary:end -->
