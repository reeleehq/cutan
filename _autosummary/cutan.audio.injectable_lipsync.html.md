# cutan.audio.injectable_lipsync

Lip-sync provider that consumes pre-computed word timings.

Useful when an upstream system already has authoritative word-level
timings and would otherwise force `an` to re-transcribe the same
audio. The canonical case is `muvid`, where the lyric → audio
alignment store (`lacing`) is the SSOT and re-running
`WhisperLipSync` on the audio produces a redundant (and possibly
divergent) word-timestamp set.

Two pieces:

- [`StaticWordTimings`](#cutan.audio.injectable_lipsync.StaticWordTimings) — a `WordTimingProvider` over a
  fixed list of `(word, start, end)` tuples.
- [`WordTimingsLipSync`](#cutan.audio.injectable_lipsync.WordTimingsLipSync) — a `LipSyncProvider` that reads
  from any `WordTimingProvider` and runs the same
  word→viseme conversion as `WhisperLipSync` (via
  `word_timings_to_visemes()`), so output is shape-compatible with
  > the rest of the cutout pipeline.

Drop-in usage:

```default
from cutan.audio.injectable_lipsync import (
    StaticWordTimings, WordTimingsLipSync,
)

timings = [("hello", 0.5, 1.0), ("world", 1.2, 1.8)]
lipsync = WordTimingsLipSync(StaticWordTimings(timings))
track = lipsync.align(audio_clip, "hello world")
```

### Module Attributes

| [`MIN_GAP_FOR_REST`](#cutan.audio.injectable_lipsync.MIN_GAP_FOR_REST)   | How long a silence between two words must be, seconds, to close the mouth.   |
|---------------------------------------------------------------------|------------------------------------------------------------------------------|

### Classes

| [`StaticWordTimings`](#cutan.audio.injectable_lipsync.StaticWordTimings)(words, \*[, label])   | A `WordTimingProvider` over a fixed list of timings.   |
|------------------------------------------------------------------------------------------|--------------------------------------------------------|
| [`WordTimingsLipSync`](#cutan.audio.injectable_lipsync.WordTimingsLipSync)(provider, \*[, ...]) | `LipSyncProvider` driven by a `WordTimingProvider`.    |

### cutan.audio.injectable_lipsync.MIN_GAP_FOR_REST *: [float](https://docs.python.org/3/builtins/functions.html#float)* *= 0.2*

How long a silence between two words must be, seconds, to close the mouth.

### *class* cutan.audio.injectable_lipsync.StaticWordTimings(words, `*`, label='static')

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A `WordTimingProvider` over a fixed list of timings.

#### *property* cache_version *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

A digest of the words, so corrected timings are a new mouth track.

```pycon
>>> before = StaticWordTimings([("hello", 0.5, 1.0)])
>>> after = StaticWordTimings([("hello", 0.4, 1.0)])
>>> before.name == after.name, before.cache_version == after.cache_version
(True, False)
```

### *class* cutan.audio.injectable_lipsync.WordTimingsLipSync(provider, `*`, char_to_viseme=None, convention='rhubarb', rest_viseme='X', min_gap_for_rest=0.2)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

`LipSyncProvider` driven by a `WordTimingProvider`.

Skips transcription entirely. Use this when the caller already has
authoritative word timings (e.g. from a separate lyric-alignment
pipeline).

* **Parameters:**
  * **provider** (`WordTimingProvider`) – any `WordTimingProvider`.
  * **char_to_viseme** ([`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)] | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – optional override of the character→viseme code
    mapping; defaults to the one shared with
    `OfflineLipSync` / `WhisperLipSync`.
  * **convention** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – declared viseme convention string for the produced
    track. Defaults to `"rhubarb"` for compatibility with the
    existing cutout adapter.
  * **rest_viseme** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – code emitted in silent gaps. Defaults to
    `_REST_VISEME`.
  * **min_gap_for_rest** ([`float`](https://docs.python.org/3/builtins/functions.html#float)) – minimum inter-word silence (seconds) before
    we insert a rest keyframe. Defaults to `0.20`.

#### *property* cache_version *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

What re-keys this provider’s cached tracks (`an.audio.lipsync.
CACHE_VERSION_ATTR`): how a clip’s phones are read (an#491, an#727); the
word provider’s own `cache_version`, when it states one; and this
object’s settings, when they are not the defaults.

A provider whose words can change under one `name` states one, as
[`StaticWordTimings`](#cutan.audio.injectable_lipsync.StaticWordTimings) does; without it the old track is reused.

#### emits_word_timings *: [bool](https://docs.python.org/3/builtins/functions.html#bool)* *= True*

Built from words, so the track carries them (an#96).
