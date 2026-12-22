# About this build

This documentation was built on **2026-12-22 02:08 UTC** from commit 9a45e92 on branch main, for **cutan 0.0.149** (from pyproject.toml).

#### NOTE
Nothing suggests a mismatch: the tree was clean at the commit above, and the documented version is the one on PyPI.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 9a45e92bb15c4a4eec53712769f59946871dc04e |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/reeleehq/cutan        |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | reeleehq/cutan                                                                |
| Run          | 50949845522                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 9a45e92bb15c4a4eec53712769f59946871dc04e (in the history of the built commit) |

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

Latest release: 0.0.149, the same as the documented version.

## Reproduce

```bash
git clone https://github.com/reeleehq/cutan && cd cutan
git checkout 9a45e92bb15c4a4eec53712769f59946871dc04e
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
