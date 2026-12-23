# About this build

This documentation was built on **2026-12-23 10:43 UTC** from commit 1682f3b on branch main, for **cutan 0.0.153** (from pyproject.toml).

#### NOTE
Nothing suggests a mismatch: the tree was clean at the commit above, and the documented version is the one on PyPI.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 1682f3b78176151ab692bd1920b29d4b9383a27a |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/reeleehq/cutan        |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | reeleehq/cutan                                                                |
| Run          | 51311179330                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 1682f3b78176151ab692bd1920b29d4b9383a27a (in the history of the built commit) |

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

Latest release: 0.0.153, the same as the documented version.

## Reproduce

```bash
git clone https://github.com/reeleehq/cutan && cd cutan
git checkout 1682f3b78176151ab692bd1920b29d4b9383a27a
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
