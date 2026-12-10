# 如何评测benchmark质量与搭建 RSI 评测体系

围绕评测集质量评估与意图记忆 Agent 自进化（RSI）评测体系搭建，核心解决三件事：

1. **检查做得规不规范（对照 BetterBench）**：从设计思路、代码复现、文档说明到日常维护，查清还缺哪些基础环节（如参照基线、置信区间、同义扰动与防泄题机制等）。
2. **用指标验证这批题目的质量**：结合业界指标适用边界，直接舍弃不适用的多模型榜单指标，聚焦异常题排查、抽样与自动裁判一致性校验、双源记忆真实性检查，以及分层维度与交互配置校验。
3. **构造验证意图记忆 Agent 自进化（RSI）能力的评测集**：针对联接 Agent 外部只读能力收口（业务规则、白名单、套餐与 MOS 模型）、核心难点集中在**多意图拆解与参数复用**以及**异构记忆信息源准确处理**等的特点，采用 `Dev（迭代进化）→ Eval（门禁校验）→ Held-out（新用户盲测）` 隔离流水线——让 Agent 基于运行错因自主改写**记忆相关 Prompt** 与 **意图相关 Skill**，并在从未见过的新用户组合上验证记忆指标、意图全量匹配率（`EM`），交互轮数减少是否同步提升。

> **举例说明**：
> - **多意图拆解 Skill 自进化**：`Dev` 集中用户一次说三件事（如“明早 9 点在会议室保 2 小时腾讯会议；明晚 8 点回家用小破站，时长也按早上的来；另外抖音那个这次先不用开，顺便问下我套餐够吗”）。初始 Skill 容易出现漏拆、漏继承“2 小时”、误拆“不用开”的抖音，或某一单超套餐 MOS 时把整句一起驳回。自进化模块分析错因后，自主改写拆解 Skill（规范“剔除否定/咨询 → 分任务解析继承与记忆 → 逐项独立查表算 MOS”步骤）；随后在全新组合的 `Held-out` 盲测集上对比改写前后，验证相关指标是否显著上涨。
> - **记忆模块 Prompt/Skill 自进化**：`Dev` 集中暴露出系统常把“纯咨询对话”、“`<5` 分钟短单”或“弱信号卡顿单”误写入长期偏好，且多意图下不同场景（如白天公司与夜间居家）互相干扰。自进化模块结合写入与检索日志，自主优化记忆提取过滤 Prompt 与按“时间段 + 场所 + 应用”分场景独立查记忆的 Skill；拿到全新用户流（含不同应用简称与噪声记录）的 `Held-out` 上测试，验证**记忆提取 F1、更新准确率提升，同时无关记忆误引入率（`FRR`）与负干扰致错率（`NIR`）下降**。

---

## 整体评估流程

```mermaid
flowchart LR
    A[双源评测集构造<br/>以考定史 · 状态机 · 反向质检] --> B[一、工程规范自查<br/>BetterBench 46 项准则]
    A --> C[二、题目质量检验<br/>异常题排查 · 抽样/裁判一致 · 双源记忆校验 · 维度与配置分层]
    B --> D[补齐基线/置信区间/扰动/防污染]
    C --> E[筛除过简单、错标与低记忆依赖题]
    D --> F[三、构造 Prompt/Skill 自进化基准<br/>Dev 错因改写 → Eval 门禁 → Held-out 新组合盲测]
    E --> F
    F --> G[定量评估自进化收益<br/>Held-out 净增益 · 拆解/复用率 · 记忆 F1/NIR · 底线与代价]
```

---

## 目录索引

| 笔记文档 | 核心解决的问题 | 关键参考与基准 |
| :--- | :--- | :--- |
| [[00_评测集构造方法论_业界范式与双源融合方案]] | 按“业界怎么做 → AISF 怎么做 → 我们怎么做”梳理记忆、表达交互、轨迹质检与双源融合五步造题方案 | $\tau^2$-bench (`2506.07982`)、`MemoryAgentBench` (`2507.05257`)、`HaluMem`、`BEAM`、`PersonaMem`、`TACT`、`CLINC150`、`RUT-Bench`、`Hy-MultiTurn`、AISF |
| [[01_BetterBench_评测基准生命周期质检与自查]] | 评测集工程规范是否达标、缺少哪些基础组件 | BetterBench (`arXiv:2411.12990`) |
| [[02_评测集质量量化指标_区分度与一致性检验]] | 盘点并舍弃不适用的多模型榜单指标，聚焦异常题、一致性、双源记忆与维度组合检查 | BetterBench (`2411.12990`)、BenchBench (`2407.13696`)、Arena-Hard/IRT 适用边界 |
| [[03_意图记忆RSI数据集构造与评测方法]] | 如何面向多意图拆解、参数复用与记忆处理构造 Prompt/Skill 自进化 Benchmark | `MemRSI` (`2611.36706`)、`Evo-Memory` (`2511.20857`)、`EvoMemBench` (`2605.18421`)、`PAST-Bench` (`2608.04003`)、`Drift-Bench++` (`2609.38604`) |

---

## 关联文献笔记

`../rsi/` 目录下的前沿基准分析可作为本框架的参考：
- [[../rsi/01_Evo_Memory_2025.excalidraw.md|Evo-Memory (2025) · 流式测试时自进化基准]]
- [[../rsi/02_EvoMemBench_2026.excalidraw.md|EvoMemBench (NeurIPS 2026) · 知识与执行二维记忆基准]]
- [[../rsi/03_Drift_Bench_Plus_2026.excalidraw.md|Drift-Bench++ (2026) · 误沟通与意图演化交互基准]]
- [[../rsi/04_PAST_Bench_2026.excalidraw.md|PAST-Bench (2026) · 个人 Agent 自进化因果归因与 Hermes+]]

---

## 参考文献（含检索来源链接）

1. BetterBench: Reuel et al., *BetterBench: Assessing AI Benchmarks, Uncovering Issues, and Establishing Best Practices*, NeurIPS 2024 Spotlight, https://arxiv.org/abs/2411.12990
2. Arena-Hard: Li et al., *From Crowdsourced Data to High-Quality Benchmarks: Arena-Hard and BenchBuilder Pipeline*, 2024, https://arxiv.org/abs/2406.11939
3. BenchBench: Perlitz et al., *Do These LLM Benchmarks Agree? Fixing Benchmark Evaluation with BenchBench*, 2024, https://arxiv.org/abs/2407.13696
4. Lost in Benchmarks (PSN-IRT): *Lost in Benchmarks? Rethinking Large Language Model Benchmarking with Item Response Theory*, 2025, https://arxiv.org/abs/2505.15055
5. Auditing Benchmarks with IRT: Land & Bikel, *Auditing LLM Benchmarks with Item Response Theory*, 2026, https://arxiv.org/abs/2605.30504
6. Can We Trust IRT: *Can We Trust Item Response Theory for AI Evaluation?*, 2026, https://arxiv.org/abs/2607.15190
7. Evo-Memory: Wei et al., *Evo-Memory: Benchmarking LLM Agent Test-time Learning with Self-Evolving Memory*, 2025, https://arxiv.org/abs/2511.20857
8. EvoMemBench: Wang et al., *EvoMemBench*, NeurIPS 2026 D&B Track, https://arxiv.org/abs/2605.18421
9. PAST-Bench: Xue et al., *PAST-Bench*, 2026, https://arxiv.org/abs/2608.04003
10. Drift-Bench++: Zhang et al., *Drift-Bench++*, 2026, https://arxiv.org/abs/2609.38604
11. MemRSI: *MemRSI: Learning Self-Improving Memory Agents via Recursive Policy-Harness Evolution*, 2026, https://arxiv.org/abs/2611.36706
