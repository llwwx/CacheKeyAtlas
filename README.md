<div align="center">

<img src="assets/banner.svg" alt="CacheKeyAtlas · Two different request fingerprints share one cache key" width="100%">

**Find cache keys that mix distinct requests and locate the differing fields without printing request values.**

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/CacheKeyAtlas/actions/workflows/ci.yml)

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

</div>

A cached summary can surface in the wrong language even though the prompt is unchanged. Group requests by key and inspect **which paths differ**.

## One minute · Find the omitted cache dimension

Two requests use `summary` for different locales. Add `"explain_collisions":true` to see which request fields the key may be missing.

Run from the checkout with Python 3.11+. No install needed.

```bash
python cachekeyatlas.py examples/locale_collision.json --json
```

[Input](examples/locale_collision.json) · [Full report](examples/locale_collision.report.json) · Exit `1` · `details.collisions[0].differing_paths`

```json
["/options/locale"]
```

For each key, distinct requests are compared to the request with the first sorted digest. `differing_paths` lists the first 20 sorted unique pointers, and `path_count` gives the full count. A missing subtree contributes its root. An empty string means the request itself changed. Values stay out of diagnostics, but key names, paths and digests may still disclose information. Fragmentation alone remains advisory.

<img src="assets/demo.svg" alt="locale_collision.json · CacheKeyAtlas terminal output and exit 1" width="100%">

## Why CacheKeyAtlas?

- A model revision reuses a stale key.
- A prompt change disappears from the key.
- Equivalent requests split across aliases.

<img src="assets/concept.svg" alt="Two different request fingerprints share one cache key" width="100%">

Only `/options/locale` differs in this pair. Decide whether locale belongs in the key before reusing responses across languages.

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python cachekeyatlas.py examples/clean.json
python -m pip install .
cachekeyatlas examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
cachekeyatlas examples/flagged.json
```

## How it works

Group requests by observed key, then group keys by the digest of each request after sorting its JSON object keys. One key spanning different requests is a collision and fails the check. Multiple keys for a single request indicate a possible reuse opportunity.

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

```python
import json
from pathlib import Path
from cachekeyatlas import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["records"][1]["request"]["model"] = "b"
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

Expected summary

```json
{
  "observations": 2,
  "keys": 1,
  "collisions": 1,
  "fragmented_requests": 0
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
cachekeyatlas examples/clean.json --json > report.json
```

## Input and output

The `records` list needs at least one entry. Each entry pairs a nonempty string `key` with a JSON `request`. Include the model, prompt, tool configuration and relevant versions so that changes to these inputs are visible.

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `records` | array (2) | array (3) |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `observations` | `2` | `3` |
| `keys` | `1` | `2` |
| `collisions` | `0` | `1` |
| `fragmented_requests` | `0` | `1` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
cachekeyatlas [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

Equality is based on canonical JSON. The checker cannot infer semantic equivalence or recover omitted fields. Reports omit request bodies but include cache keys and, when requested, differing field paths.

## Development

<img src="assets/badges.svg" alt="Python 3.11+, no dependencies, v0.1.0, Ruff 0.17.8, 0BSD" height="22">

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
