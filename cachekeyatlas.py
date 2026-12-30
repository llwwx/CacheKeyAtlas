"""Find request aliasing and needless cache fragmentation."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "CacheKeyAtlas"
TAGLINE = "Find request aliasing and needless cache fragmentation."


def _changed_paths(left, right, path=""):
    """Yield pointer paths only. Missing subtrees contribute their root."""
    if type(left) is not type(right):
        yield path
    elif isinstance(left, dict):
        for field in left.keys() | right.keys():
            child = path + "/" + field.replace("~", "~0").replace("/", "~1")
            if field not in left or field not in right:
                yield child
            else:
                yield from _changed_paths(left[field], right[field], child)
    elif isinstance(left, list):
        for index, (a, b) in enumerate(zip(left, right, strict=False)):
            yield from _changed_paths(a, b, f"{path}/{index}")
        for index in range(min(len(left), len(right)), max(len(left), len(right))):
            yield f"{path}/{index}"
    elif json.dumps(left, allow_nan=False) != json.dumps(right, allow_nan=False):
        yield path


def _explain(digests, payloads):
    # Compare each distinct request to a stable reference instead of all pairs.
    reference = payloads[digests[0]]
    paths = set()
    for key in digests[1:]:
        paths.update(_changed_paths(reference, payloads[key]))
    return {"differing_paths": sorted(paths)[:20], "path_count": len(paths)}


def analyze(data, base_dir):
    from collections import defaultdict

    explain = data.get("explain_collisions", False)
    if not isinstance(explain, bool):
        raise ValueError("explain_collisions must be boolean")
    payloads = {}
    grouped = defaultdict(set)
    reverse = defaultdict(set)
    rr = rows(data, "records")
    if not rr:
        raise ValueError("need at least one record")
    for r in rr:
        k = r["key"]
        if not isinstance(k, str) or not k:
            raise ValueError("key must be nonempty")
        payload = json.dumps(
            r["request"], sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
        )
        digest = hashlib.sha256(payload.encode()).hexdigest()
        if explain:
            payloads.setdefault(digest, r["request"])
        grouped[k].add(digest)
        reverse[digest].add(k)
    clashes = [
        {"key": k, "request_digests": sorted(v)} for k, v in sorted(grouped.items()) if len(v) > 1
    ]
    if explain:
        for item in clashes:
            item.update(_explain(item["request_digests"], payloads))
    fragments = [
        {"request_digest": k, "keys": sorted(v)} for k, v in sorted(reverse.items()) if len(v) > 1
    ]
    return report(
        not clashes,
        {
            "observations": len(rr),
            "keys": len(grouped),
            "collisions": len(clashes),
            "fragmented_requests": len(fragments),
        },
        {"collisions": clashes, "fragmentation": fragments},
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, OverflowError, OSError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
