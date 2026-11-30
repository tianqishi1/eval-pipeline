# Changelog

All notable changes to this project will be documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/), and this project adheres to [Semantic Versioning](https://semver.org/).

## [0.2.0] - 2026-11-30

### Fixed

- `dep_missing` 探针不再假设宿主机未安装 numpy：改为声明哨兵依赖 `probe-missing-dep`（任何环境
  都不存在），归因链路在装有 numpy 的开发机上同样确定性归到"环境"。此前该假设导致 Windows 本机
  `pytest` 20/21（`test_probes_attribution` 失败），仅 CI 干净环境全绿。

### Added

- 探针任务支持 `expected_cls`：`probes_verified` 从"非通过即算验证"收紧为"必须精确命中期望归因
  类别"，归因金丝雀能再捕获"归到错误类别"的回归（旧结果数据无该字段时回退旧语义，report.json
  契约向后兼容）。见 ADR-005。
- 版本元数据对齐：pyproject/`__version__` 0.1.0 → 0.2.0（此前落后于已发布的 v0.1.1 tag）；
  `tests/test_version.py` 回归断言两者一致，防止再次漂移。

## [0.1.1] - 2026-11-29

### Added

- AI-native boundary system: `AGENTS.md` + `docs/decisions/` ADR sediment (attribution-first, dual-track, rotating holdout + judge calibration, badcase backflow) with per-iteration retrieval and write-back.
- `scripts/check_agents_md.py` attention-budget check wired into CI.
- Ask-first layer in `AGENTS.md` (deps / DB schema / CI & release config / eval baselines require human approval first).
- `docs/specs/` one-page requirement spec template (mandatory for L2 changes).
- `docs/badcases/` human-correction entry point complementing the built-in `evalpipe backflow`.
- `ROADMAP.md` and this changelog.

### Fixed

- `scripts/demo_eval.py` crashed on Windows GBK consoles (UnicodeEncodeError printing gate output); stdout now reconfigured to UTF-8.

## [0.1.0] - 2026-11-27

First tagged release.

### Added

- Attribution-first evaluation pipeline: isolated sandbox runs, dual-track assertions (outcome + evidence), failure attribution classes.
- Badcase backflow (`evalpipe backflow`) and CI regression gate (`evalpipe gate`, pinned baselines).
- LLM judge calibration: agreement + Cohen's kappa against human labels before trusting a judge.
- HengERP automatic evaluation bridge + scheduled patrol + evolution closed loop hooks.
- Dashboard (metric cards / attribution breakdown / per-case evidence / history).
- Offline self-tests, bilingual README, Apache-2.0, governance docs (CONTRIBUTING / CoC / SECURITY / templates).

### Fixed

- CLI local import shadowing `write_badcases` (UnboundLocalError); regression test added.
