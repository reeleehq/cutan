# cutan.verify.eyeline

The eyeline lint: do two characters in an exchange look at each other?

Three rules, all advisory (a warning is the author’s to override on purpose), all
about the SIGN a character faces (`scale_x`), the only facing a flat timeline
carries ([`cutan.characters.play.facing_at()`](cutan.characters.play.html.md#cutan.characters.play.facing_at)):

* **Within a shot** ([`shot_findings()`](#cutan.verify.eyeline.shot_findings)): a character speaking to the one other
  character on screen should face their side of the frame. `at: [x, y]` places
  them; a speaker left of the listener who faces left looks away.
* **A declared look** ([`look_findings()`](#cutan.verify.eyeline.look_findings), catalogue C5): a character that says
  `overrides: {looks_at: <entity>}` should face the side of the frame the target
  is on, whoever speaks. `looks_at` is the constraint’s declaration; the check
  compares the facing with the target’s `at`; the target may be a placed prop, not
  only a character, and [`derive_looks()`](#cutan.verify.eyeline.derive_looks) states the facing a declaration asks for
  (the constraint form); [`apply_looks()`](#cutan.verify.eyeline.apply_looks) writes it into a shot as `scale_x` sets.
  A prop the shot opens with in someone’s hold (`overrides.held_by`) stands where its
  holder does. A look at something off screen is judged across the cut instead
  ([`offscreen_look_findings()`](#cutan.verify.eyeline.offscreen_look_findings)).
* **The pupils** ([`pupil_findings()`](#cutan.verify.eyeline.pupil_findings), an#882): authored gaze (an `expression`’s
  `gaze_x`) of a character that declares `looks_at` should point to the target’s side
  of the screen, mirroring included. This one judges a `front` view too, where gaze is
  all that directs the eyes.
  A `looks_at` naming no entity of ANY shot of the scene is reported as a likely
  typo ([`unknown_look_findings()`](#cutan.verify.eyeline.unknown_look_findings), an#882): off screen is fine, off the scene
  is not a place.
* **Across a cut** ([`cut_findings()`](#cutan.verify.eyeline.cut_findings)): a shot/reverse-shot pair keeps the line
  (the 180-degree rule). `A` speaks alone in one shot, `B` answers alone in the
  next; `A` should face one way and `B` the other. Both facing the same way
  makes the cut jump the line, and the pair read as one looking past the other.

The rules are pure functions over small records ([`Presence`](#cutan.verify.eyeline.Presence)), so they are
tested without a store or a scene; [`check_eyeline()`](#cutan.verify.eyeline.check_eyeline) is the adapter from a
scene’s resolved timelines, and `cutout.eyeline` registers it on the genre.

Only a view that SHOWS a direction is judged (`DIRECTIONAL_VIEWS`: the profile
and the three-quarter). A `front` character looks at the camera, and mirroring it
is invisible as an eyeline (gaze, not facing, directs it); a `back` one looks away
from it. Lines are judged at their start AND end, and warned only when the speaker
faces wrongly at both: a turn toward the listener during the line is the author’s fix.

```pycon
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
```

### Module Attributes

| [`LOOKS_AT_KEY`](#cutan.verify.eyeline.LOOKS_AT_KEY)   | The `overrides` key that declares who a character looks at (catalogue C5).               |
|-----------------------------------------------------------------|------------------------------------------------------------------------------------------|
| [`REST_DIRECTION`](#cutan.verify.eyeline.REST_DIRECTION) | the rig's rest (`scale_x` > 0; the factory draws its profile facing the viewer's right). |
| [`MIN_GAZE`](#cutan.verify.eyeline.MIN_GAZE)       | A gaze shallower than this (axis units, -1 to 1) points nowhere in particular.           |
| [`MIN_AWAY_SHARE`](#cutan.verify.eyeline.MIN_AWAY_SHARE) | The share of a shot the pupils must point away before it is more than a glance.          |

### Functions

| [`check_eyeline`](#cutan.verify.eyeline.check_eyeline)(ctx, \*[, directional_views, ...])   | The cut-out genre's eyeline warnings: a speaker facing away from the one character it speaks to, a character facing away from the entity its `overrides.looks_at` names, and a shot/reverse-shot pair whose speakers face the same way.   |
|-----------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`apply_looks`](#cutan.verify.eyeline.apply_looks)(shot, \*[, override])                  | `shot` with the facing each declared look asks for set: the *applying* step (an#882).                                                                                                                                                     |
| [`cut_findings`](#cutan.verify.eyeline.cut_findings)(before, after)                        | A shot/reverse-shot pair whose speakers face the same way (the line is jumped).                                                                                                                                                           |
| [`derive_looks`](#cutan.verify.eyeline.derive_looks)(present)                              | The facing each declared look implies: `{looker: "left" | "right"}` (an#882).                                                                                                                                                             |
| [`facing_toward`](#cutan.verify.eyeline.facing_toward)(x, target_x)                         | The direction a character at `x` faces to look at something at `target_x`.                                                                                                                                                                |
| [`look_findings`](#cutan.verify.eyeline.look_findings)(present)                             | An entity facing away from the one it declares it looks at.                                                                                                                                                                               |
| [`pupil_findings`](#cutan.verify.eyeline.pupil_findings)(present, gaze, \*[, min_gaze, ...]) | Authored pupils that point away from what the character says it looks at (an#882).                                                                                                                                                        |
| [`offscreen_look_findings`](#cutan.verify.eyeline.offscreen_look_findings)(before, after)             | A look off screen that the next shot does not answer (an#882).                                                                                                                                                                            |
| [`shot_findings`](#cutan.verify.eyeline.shot_findings)(present)                             | A speaker facing away from the one other character in the shot.                                                                                                                                                                           |
| [`unknown_look_findings`](#cutan.verify.eyeline.unknown_look_findings)(declared, known)             | A `looks_at` that names no entity anywhere in the scene (an#882): a mistyped id, since a look at something off screen still names an entity some shot shows.                                                                              |

### Classes

| [`EyelineFinding`](#cutan.verify.eyeline.EyelineFinding)(entity, message)               | One thing to warn about: which entity, and what is wrong with its facing.   |
|------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------|
| [`Presence`](#cutan.verify.eyeline.Presence)(entity[, direction, x, speaks, ...]) | A character on screen at one instant of a shot.                             |

### *class* cutan.verify.eyeline.EyelineFinding(entity, message)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One thing to warn about: which entity, and what is wrong with its facing.

### cutan.verify.eyeline.LOOKS_AT_KEY *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)* *= 'looks_at'*

The `overrides` key that declares who a character looks at (catalogue C5).

### cutan.verify.eyeline.MIN_AWAY_SHARE *: [float](https://docs.python.org/3/builtins/functions.html#float)* *= 0.5*

The share of a shot the pupils must point away before it is more than a glance.

### cutan.verify.eyeline.MIN_GAZE *: [float](https://docs.python.org/3/builtins/functions.html#float)* *= 0.2*

A gaze shallower than this (axis units, -1 to 1) points nowhere in particular.

### *class* cutan.verify.eyeline.Presence(entity, direction=None, x=None, speaks=False, looks_at=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A character on screen at one instant of a shot.

`direction` is `"left"`/`"right"`, or `None` when it is not judged (a
view that shows no direction); `x` its horizontal screen position, or
`None` when the shot does not place it; `speaks` whether it is the shot’s
speaker in the exchange.

#### looks_at *: [Optional](https://docs.python.org/3/library/typing.html#typing.Optional)[[str](https://docs.python.org/3/builtins/stdtypes.html#str)]* *= None*

Who it declares it looks at (`overrides.looks_at`), if anyone.

### cutan.verify.eyeline.REST_DIRECTION *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)* *= 'right'*

the rig’s rest (`scale_x` > 0; the
factory draws its profile facing the viewer’s right).

* **Type:**
  What a character faces when nothing set it

### cutan.verify.eyeline.apply_looks(shot, `*`, override=False)

`shot` with the facing each declared look asks for set: the *applying* step (an#882).

[`derive_looks()`](#cutan.verify.eyeline.derive_looks) states the facing; this writes it. For every character of `shot`
whose `overrides.looks_at` names a placed entity of the shot (at a different `x`) it
appends a `SetAction` of `scale_x` at 0. A `set` of `scale_x` in a shot’s own
actions is absolute in `an` (it replaces the placement’s scale), so the value is the
character’s `stage.scale` signed: positive when the art faces the wanted way, negative
when it faces the other (the art faces `overrides.faces` when that is a single facing,
else right, the factory’s drawing; the character’s descriptor is not read here). Only
characters look; a prop can be a target, never a looker.

A character whose actions already move `scale_x` keeps the author’s facing. With
`override` true, the derived set replaces the author’s only when every `scale_x` the
author wrote for that character is a plain top-level `set` at 0; any other form (a
tween, a later or event-timed `set`, or one nested in a composite such as the
`parallel` a turn emits) means the author animates the facing, and the character is
left as written. A world-framed shot (one with a `viewpoint`) is returned unchanged:
its members’ size comes from the world, which this cannot see. A shot with no declared
look comes back unchanged (the same object).

* **Return type:**
  [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)

### cutan.verify.eyeline.check_eyeline(ctx, \*, directional_views=frozenset({'side', 'three_quarter'}), rest_direction='right', share_a_place=<function \_share_a_place>)

The cut-out genre’s eyeline warnings: a speaker facing away from the one
character it speaks to, a character facing away from the entity its
`overrides.looks_at` names, and a shot/reverse-shot pair whose speakers face
the same way. Needs the characters store, like the other turn checks (without it
the check did not run). Keyword-only parameters are the seams a host
registers its own check with (`functools.partial`): the views that show a
direction, what a character faces at rest, and what makes two shots one place.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### cutan.verify.eyeline.cut_findings(before, after)

A shot/reverse-shot pair whose speakers face the same way (the line is jumped).

Judged only for a true pair: each shot holds exactly one character, and they
differ. The finding is on the second shot’s character, the one to turn.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`EyelineFinding`](#cutan.verify.eyeline.EyelineFinding)]

### cutan.verify.eyeline.derive_looks(present)

The facing each declared look implies: `{looker: "left" | "right"}` (an#882).

The constraint form of `looks_at`: instead of only checking the facing an author set,
say which one the declaration asks for, so a host can set it (a negative `scale_x` for
`"left"`). A look is derived when the target is in `present`, and both are placed at
different `x`; the looker’s own direction is not read. The target may be a prop or any
placed entity, not only a character.

```pycon
>>> p = [Presence("ana", x=-1.0, looks_at="ben"), Presence("ben", x=2.0), Presence("cy", x=0.0)]
>>> derive_looks(p)
{'ana': 'right'}
```

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### cutan.verify.eyeline.facing_toward(x, target_x)

The direction a character at `x` faces to look at something at `target_x`.

`None` when either is not placed or they stand at the same `x` (no side to face).
The one place “toward” is defined: the lint judges a facing against it and
[`derive_looks()`](#cutan.verify.eyeline.derive_looks) hands it back as the value to set.

```pycon
>>> facing_toward(-1.0, 1.0), facing_toward(1.0, -1.0), facing_toward(0.0, 0.0)
('right', 'left', None)
```

* **Return type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### cutan.verify.eyeline.look_findings(present)

An entity facing away from the one it declares it looks at.

Judged only when the target is in the shot (a character or a placed prop), both are
placed at different `x` and the looker’s direction is known (a front or back view
shows none).

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`EyelineFinding`](#cutan.verify.eyeline.EyelineFinding)]

### cutan.verify.eyeline.offscreen_look_findings(before, after)

A look off screen that the next shot does not answer (an#882).

A character of `before` declares `looks_at` an entity that is not in that
shot but IS in `after`: the cut shows who it was looking at, so the two should
face opposite ways (the 180-degree rule, as [`cut_findings()`](#cutan.verify.eyeline.cut_findings) does for
speakers). The finding is on the target, the one to turn. Judged only when both
directions are known; a look at an entity no later shot shows is not judged.

```pycon
>>> a = [Presence("ana", "right", looks_at="ben")]
>>> [f.entity for f in offscreen_look_findings(a, [Presence("ben", "right")])]
['ben']
>>> offscreen_look_findings(a, [Presence("ben", "left")])
[]
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`EyelineFinding`](#cutan.verify.eyeline.EyelineFinding)]

### cutan.verify.eyeline.pupil_findings(present, gaze, `*`, min_gaze=0.2, min_away_share=0.5)

Authored pupils that point away from what the character says it looks at (an#882).

`gaze` maps an entity to its horizontal pupil offsets ON SCREEN, sampled evenly
over the shot (positive: the viewer’s right; mirroring already applied). Offsets
shallower than `min_gaze` look nowhere in particular. Warned only when the eyes
never point to the target’s side and point away for more than `min_away_share`
of the shot: a glance elsewhere is acting, not a mistake.

```pycon
>>> p = [Presence("ana", x=-1.0, looks_at="ben"), Presence("ben", x=1.0)]
>>> [f.entity for f in pupil_findings(p, {"ana": [0.0, -0.8, -0.8]})]
['ana']
>>> pupil_findings(p, {"ana": [-0.8, 0.8]}), pupil_findings(p, {"ana": [0, 0, -0.8]})
([], [])
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`EyelineFinding`](#cutan.verify.eyeline.EyelineFinding)]

### cutan.verify.eyeline.shot_findings(present)

A speaker facing away from the one other character in the shot.

Judged only with exactly one other character, both placed, at different `x`
and a known direction: with more people the addressee is not knowable here.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`EyelineFinding`](#cutan.verify.eyeline.EyelineFinding)]

### cutan.verify.eyeline.unknown_look_findings(declared, known)

A `looks_at` that names no entity anywhere in the scene (an#882): a mistyped
id, since a look at something off screen still names an entity some shot shows.
`declared` is `(looker, target)` pairs; `known` every entity id of the scene.
The nearest known id, if one is close, is offered.

```pycon
>>> [f.entity for f in unknown_look_findings([("ana", "bne")], {"ana", "ben"})]
['ana']
>>> unknown_look_findings([("ana", "ben")], {"ana", "ben"})
[]
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`EyelineFinding`](#cutan.verify.eyeline.EyelineFinding)]
