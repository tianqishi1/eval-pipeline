# AGENTS.md — eval-pipeline 仓库边界（对任何在此仓库工作的 AI agent 强制生效）

## 0. 使命与非目标

归因先于指标的 coding/agent 评测流水线：隔离复现、双轨断言、失败归因、badcase 回流、CI 门禁。
非目标：不做训练框架；不做通用 CI 平台；不替被测系统改代码。

## 1. 硬约束（不可协商）

1. 每个失败必须**归因 + 证据**；禁止只报 pass rate 的评测输出。
2. 评测任务在隔离沙箱运行；适配器之间不得共享状态。
3. 门禁基线 pinned；**禁止调低 eps 阈值或改基线让 CI 变绿**（阈值变更 = L2）。
4. LLM judge 未经校准（与人工标注 Cohen κ ≥ 0.7）不得作为门禁依据；未校准结果必须标注。
5. 评测集只增不删；holdout 轮换必须 seed 可复现；禁止 holdout 泄漏进 dev。
6. probes 是归因金丝雀：CI 要求 3/3 verified；**禁止删 probes 让门禁通过**。

## 2. 风险分层（人参与边界）

| 层 | 变更类型 | 门禁 | 人 |
|---|---|---|---|
| L0 | 文档、新增评测用例、报告样式 | 自测+门禁全绿 | 自动合并 |
| L1 | 归因逻辑、适配器、runner | 全绿+归因分布对比 | 异步审证据 |
| L2 | eps/基线、holdout 策略、judge 校准阈值、**本文件** | — | 必须人审 |

## 2.5 Ask-first（先问人，再动手）

以下变更无论层级，必须先问人并获同意再动手：新增依赖（运行时/开发）；DB schema/迁移；
CI/发布配置；评测基线/阈值/judge 校准种子；新增外部写操作；放宽硬约束或修改本文件。
L2 变更还必须先填 `docs/specs/TEMPLATE.md`（一页纸规格，人写意图与验收，批准后才动代码）。

## 3. 变更流程（每次迭代必须走）

1. 读本文件 → 被改模块边界。
2. 检索 `docs/decisions/` 相关 ADR + `runs/*/badcases.jsonl` 历史失败（按需）。
3. 提案 = 代码 + 评测用例同一提交；回归用例并入所属套件。
4. 跑门禁（§6）。
5. 按 §2 路由。
6. 回写：新决策→ADR；新坑→§5；失败→suites 候选用例（backflow 产物人工审入库）。

## 4. 沉淀地图

- `docs/decisions/`：方法论决策（归因/双轨/holdout/judge）。
- `docs/评测流水线设计.md`：完整设计（按需检索，不全量读）。
- `suites/` + `baselines/`：可执行行为边界与 pinned 基线。
- `runs/`：历史运行与 badcase（搜索，不加载）。
- `docs/specs/`：一页纸需求规格（L2 强制；人写意图+验收，agent 写实现+回归）。
- `docs/badcases/`：人工纠正 → 候选评测用例回流（模板见 docs/badcases/TEMPLATE.md）。

## 5. 坑（已知误导点）

- **禁止在 main() 内重复 import 顶层已导入的名字**：会使其成为局部变量，其他分支

  UnboundLocalError（write_badcases 真实事故，2026-11-27；回归测试 tests/test_cli_run.py）。

- `report.json` 的 metrics 结构是契约（dashboard/gate/backflow 都读）；改字段 = 破坏性变更。
- heng_bridge 默认 HENG_ROOT = 同级目录 heng-erp（env 可覆盖）；禁止硬编码绝对路径。
- mutant 适配器是"故意失败"练归因的，不是 bug；不要"修复"它们。
- judge 校准表 cal.csv 的 human_cls 列必须人工填写，AI 不得代填。

## 6. 验证命令

```bash
pip install -e .
python -m pytest                                    # 22 项自测
python -m evalpipe run suites/probes --adapter mutant:hallucination --out runs/probes_check
python -m evalpipe gate runs/probes_check/report.json --baseline baselines/coding_mini_oracle.json
python scripts/check_agents_md.py
```
