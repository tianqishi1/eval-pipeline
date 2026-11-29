# Changelog

All notable changes to this project will be documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/), and this project adheres to [Semantic Versioning](https://semver.org/).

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
