<div align="center">

<img src="assets/banner.zh-CN.svg" alt="CacheKeyAtlas · 两份请求指纹共用一个缓存键" width="100%">

**找出混用不同请求的缓存键，定位差异字段，报告不输出请求值。**

[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/CacheKeyAtlas/actions/workflows/ci.yml)

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

</div>

即使提示内容相同，缓存摘要也可能返回错误的语言。按键归组后，直接核对**哪些请求路径发生了变化**。

## 一分钟上手 · 找出缓存键遗漏的维度

两个请求用同一个 `summary` 缓存键，却选择不同语言。加入 `"explain_collisions":true` 即可定位哪些字段可能被缓存键遗漏。

在仓库根目录使用 Python 3.11+，无需安装。

```bash
python cachekeyatlas.py examples/locale_collision.json --json
```

[完整输入](examples/locale_collision.json) · [完整报告](examples/locale_collision.report.json) · 退出码 `1` · `details.collisions[0].differing_paths`

```json
["/options/locale"]
```

每个键下的不同请求都与摘要排序第一的请求比较。`differing_paths` 给出排序去重后的前 20 个路径，`path_count` 是总数。整棵子树缺失时只列其根路径，空字符串表示请求根本身变化。诊断不附请求值，但键名、路径和摘要仍可能透露信息。仅有碎片化时继续提示而不判失败。

<img src="assets/demo.zh-CN.svg" alt="locale_collision.json 的终端结果及退出码 1" width="100%">

## 为什么用 CacheKeyAtlas

- 新模型沿用旧键。
- 提示词变化没有体现在键中。
- 相同请求分散到不同键。

<img src="assets/concept.zh-CN.svg" alt="两份请求指纹共用一个缓存键" width="100%">

这两份请求只有 `/options/locale` 不同。跨语言复用响应之前，应确认是否要把语言区域加入缓存键。

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python cachekeyatlas.py examples/clean.json
python -m pip install .
cachekeyatlas examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
cachekeyatlas examples/flagged.json
```

## 工作原理

先按实际缓存键对请求分组，再对 JSON 对象键排序，按请求摘要反向归组。一个键指向不同请求属于冲突，会导致检查失败。同一请求对应多个键则提示可能存在复用机会。

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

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

预期摘要

```json
{
  "observations": 2,
  "keys": 1,
  "collisions": 1,
  "fragmented_requests": 0
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
cachekeyatlas examples/clean.json --json > report.json
```

## 输入与输出

`records` 至少有一项。每项将非空字符串 `key` 与 JSON 值 `request` 配对。请在请求中记录模型、提示词、工具配置及相关版本，才能识别这些输入的变化。

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `records` | 数组 (2) | 数组 (3) |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `observations` | `2` | `3` |
| `keys` | `1` | `2` |
| `collisions` | `0` | `1` |
| `fragmented_requests` | `0` | `1` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
cachekeyatlas [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

比较依据是规范化后的 JSON，无法推断语义等价性或恢复缺失字段。报告省略请求正文，但会列出缓存键。启用解释时还会列出差异字段路径。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，零运行依赖，版本 0.1.0，Ruff 0.17.8，0BSD" height="22">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
