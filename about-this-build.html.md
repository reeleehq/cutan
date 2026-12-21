# About this build

This documentation was built on **2026-12-21 14:33 UTC** from commit 8fb77ab on branch main, for **cutan 0.0.148** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.0.148) is behind the latest release on PyPI (0.0.149): `pip install cutan` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 8fb77ab2c4b756f295c4c969b6a1f84381331d57 |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/reeleehq/cutan        |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | reeleehq/cutan                                                                |
| Run          | 50821708479                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 8fb77ab2c4b756f295c4c969b6a1f84381331d57 (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.26  |
| Sphinx   | 9.1.1   |
| docutils | 0.22.4  |
| Python   | 3.12.16 |

## Configuration as resolved

|               |                                         |
|---------------|-----------------------------------------|
| theme         | auto (Sphinx theme sphinxawesome_theme) |
| accent        | #703e8c                                 |
| api_generator | autosummary                             |
| ignore        | tests/, scrap/, examples/               |
| agent_outputs | true                                    |
| aggregates    | md                                      |
| ai_artifacts  | true                                    |

## Package on PyPI

Latest release: 0.0.149, newer than the documented version (0.0.148).

## Reproduce

```bash
git clone https://github.com/reeleehq/cutan && cd cutan
git checkout 8fb77ab2c4b756f295c4c969b6a1f84381331d57
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
