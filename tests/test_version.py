# SPDX-License-Identifier: Apache-2.0
"""回归:发布版本元数据一致性(nightly 2026-11-30 发现 tag 与 pyproject/__version__ 漂移)。
用正则解析而非 tomllib,兼容 CI 矩阵里的 Python 3.10。"""
import re
from pathlib import Path

import evalpipe


def _pyproject_version() -> str:
    text = (Path(__file__).resolve().parents[1] / "pyproject.toml").read_text(encoding="utf-8")
    m = re.search(r'^version\s*=\s*"([^"]+)"', text, re.M)
    assert m, "project version not found in pyproject.toml"
    return m.group(1)


def test_pyproject_version_matches_package_version():
    assert _pyproject_version() == evalpipe.__version__
