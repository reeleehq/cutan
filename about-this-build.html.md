# About this build

This documentation was built on **2026-12-23 04:01 UTC** from commit 8a1d1dc on branch main, for **cutan 0.0.150** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.0.150) is behind the latest release on PyPI (0.0.151): `pip install cutan` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 8a1d1dc4787678711c99923e32ded23300940bf2 |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/reeleehq/cutan        |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | reeleehq/cutan                                                                |
| Run          | 51241610714                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 8a1d1dc4787678711c99923e32ded23300940bf2 (in the history of the built commit) |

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

Latest release: 0.0.151, newer than the documented version (0.0.150).

## Reproduce

```bash
git clone https://github.com/reeleehq/cutan && cd cutan
git checkout 8a1d1dc4787678711c99923e32ded23300940bf2
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
