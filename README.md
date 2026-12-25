# CacheKeyAtlas

**Find request aliasing and needless cache fragmentation.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Why

Compare actual observed keys against canonical request digests. One key for two distinct requests is unsafe; one canonical request across multiple keys is a reuse opportunity.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
cachekeyatlas examples/clean.json
cachekeyatlas examples/flagged.json --json
```

Or run without installing: `python cachekeyatlas.py examples/clean.json`.

## Input contract

records: objects with string key and JSON request. The complete request should include model, tool configuration, prompt, and relevant version identifiers. See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from cachekeyatlas import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
observations: 2
keys: 1
collisions: 0
fragmented_requests: 0
exit: 0
```
### Flagged fixture

```text
observations: 3
keys: 2
collisions: 1
fragmented_requests: 1
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Limits

Equality is canonical JSON equality, not semantic equivalence. Never prints request bodies.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.
