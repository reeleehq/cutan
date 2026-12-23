# About this build

This documentation was built on **2026-12-23 07:09 UTC** from commit df2c0ca on branch main, for **cutan 0.0.151** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.0.151) is behind the latest release on PyPI (0.0.152): `pip install cutan` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | df2c0ca4fa532f61fe0e0fc04215865191cf708e |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/reeleehq/cutan        |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | reeleehq/cutan                                                                |
| Run          | 51271304843                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | df2c0ca4fa532f61fe0e0fc04215865191cf708e (in the history of the built commit) |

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

Latest release: 0.0.152, newer than the documented version (0.0.151).

## Reproduce

```bash
git clone https://github.com/reeleehq/cutan && cd cutan
git checkout df2c0ca4fa532f61fe0e0fc04215865191cf708e
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
