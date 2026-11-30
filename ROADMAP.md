# Roadmap

定位：生态的**评测旗舰**——归因先于指标，双轨断言，badcase 回流，CI 门禁，judge 校准。
版本遵循 SemVer；每个里程碑附自测 + [CHANGELOG](CHANGELOG.md) + GitHub Release。

## v0.2.0（下一步：自举故事）

- [ ] eval-pipeline × marketing-skills-cn 打通：LLM judge 评 skill 输出质量（κ>=0.7 校准后才信），替代纯词面代理评测
- [ ] skill-output 评测适配器 + 首批 3 个 skill 的质量套件
- [ ] judge 校准工作流文档化（human_labels 种子 → 一致性/κ → 轮换保留集）

## v0.3.0

- [ ] 评测成本熔断：单 run token/费用上限 + 超限即停告警（交叉审核 round-3 high R4 _triage：接受为 roadmap）
- [ ] 定时漂移巡检：每月给 heng-erp / afterpilot 跑全量评测 + 漂移对比报告
- [ ] 轮换保留集（holdout rotation）防过拟合
- [ ] dashboard 历史对比与归因趋势

## v0.4.0（保留方案：外部 agent 串联交叉审核 · 暂不构建）

> 状态：**reserved**（2026-11-30 用户决策：现有项目已可完成交叉审核，串联方案留待合适时机）。
> 设计见 [docs/交叉审核与发布门禁.md](docs/交叉审核与发布门禁.md) §4–§5。

- [ ] WorkBuddy(spec作者) → Codex(实现+自测, CLIAdapter) → Qoder(独立评审+集成测试) → CI/CD 串联编排
- [ ] agent-base 三个 YAML spec 承载角色；crossreview/gate 作为门禁节点；Dify/Coze 仅作演示面
- [ ] G0/G1 方案评审挂 GitHub Actions（PR 含方案文档变更自动触发双族评审）

**启动条件（满足任一才开工）**：① 月均跨仓库 PR/方案变更 ≥10 次，人工编排成本超过串联建设成本；
② Qoder/WorkBuddy 提供稳定 CLI/API 且底层模型族与现有评审族独立；③ 有第二贡献者需要异步协作门禁。
**复用点**：CLIAdapter（codex exec 协议已支持）、crossreview 族矩阵与工件交接、evalpipe gate、afterpilot 租约队列模式。

## 已完成

- [x] v0.1.0：沙箱任务套件、双轨断言、归因分类、badcase 回流、`evalpipe gate` 门禁、judge 校准（κ）、heng-erp 评测桥、双语 README、治理文档
- [x] v0.1.1：AI-native 边界系统（AGENTS.md + ADR + 注意力预算）、需求规格模板、人工纠正回流入口、ROADMAP

反馈与 badcase：[docs/badcases/](docs/badcases/)；决策记录：[docs/decisions/](docs/decisions/)；需求入口：[docs/specs/](docs/specs/)。
