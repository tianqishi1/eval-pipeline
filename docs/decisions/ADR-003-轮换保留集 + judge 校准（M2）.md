# ADR-003: 轮换保留集 + judge 校准（M2）

- 状态: 已采纳
- 日期: 2026-11-29（沉淀自既有设计与实现）

## 背景

固定评测集会被过拟合；LLM judge 不可盲信。

## 决策

rotate 按 seed 轮换 holdout；judge 与人工标注一致率 + Cohen κ ≥ 0.7 才可信。

## 理由

防过拟合与防 judge 漂移都需要可复现机制。

## 演进

校准表人工填写；AI 不得代填 human_cls。
