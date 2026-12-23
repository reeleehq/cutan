# About this build

This documentation was built on **2026-12-23 10:13 UTC** from commit 2ba5b4f on branch main, for **cutan 0.0.153** (from pyproject.toml).

#### NOTE
Nothing suggests a mismatch: the tree was clean at the commit above, and the documented version is the one on PyPI.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 2ba5b4f52da55251067393993b5e87142d37eac6 |
| Branch              | main                                     |
| Tags at this commit | 0.0.153                                  |
| Working tree        | clean                                    |
| Remote              | https://github.com/reeleehq/cutan        |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | reeleehq/cutan                                                                |
| Run          | 51305233826                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | d895e411145d9a037301f7bb8e64037245d6cdb6 (in the history of the built commit) |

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
git checkout 2ba5b4f52da55251067393993b5e87142d37eac6
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
