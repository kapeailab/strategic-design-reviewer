---
name: strategic-design-reviewer
description: 软件战略设计审核器。依据 Ousterhout《软件设计哲学》16 条设计原则与 14 个红旗信号，审核软件设计层面的复杂性负债——衡量代码是否制造了不必要的依赖或模糊（导致变更放大、认知负担、未知的未知）。覆盖模块深邃度、信息隐藏、抽象分层、错误处理、注释契约、命名一致性、明显性七大维度；默认两层审核（红旗扫描+深度原则审查），输出结构化 Markdown 报告；多语言适配（Java/Vue/C#/TS 等）。触发：设计审核、设计评审、复杂性负债排查、模块深邃度/信息泄漏评估、重构前设计体检、design review、design audit。定位为设计质量审核，不挑 bug、不查安全漏洞、不做补丁简化，与 code-review / security-review / simplify 互补。
metadata:
  author: yankan
  version: V1.0.0
---

# 软件设计哲学审核

## 定位：是什么 / 不是什么

这是**设计哲学层面的复杂性体检**，不是 bug 扫描、不是安全审计、也不是单纯的补丁简化。

| 关心 | 不关心（交给其他工具） |
|---|---|
| 模块够不够深、接口藏没藏住实现 | 会不会抛 NPE、逻辑是否正确 → `code-review` |
| 有没有信息泄漏、传递方法、虚假抽象 | SQL 注入、越权、密钥泄漏 → `security-review` / `code-audit-med` |
| 错误处理能否"定义掉"、注释契约是否清晰 | 顺手简化一两处冗余 → `simplify` |

终极判据只有一条——**这段设计是否引入了不必要的依赖或模糊，从而加重了变更放大、认知负担或未知的未知？** 判据根基见 [references/complexity-theory.md](references/complexity-theory.md)；**判据存疑时必读它**。

## 审核对象：先识别输入类型

四种输入，处理重点不同：

| 对象 | 处理要点 | 报告形态 |
|---|---|---|
| **整库/子系统** | 先建"复杂性地形图"，用 `C=Σcₚ×tₚ` 识别热点模块（变更频繁 × 被依赖广） | 完整三段报告 |
| **PR / git diff** | 聚焦变更的设计影响；第一层只扫 diff；省略地形图 | 精简：发现清单 + 零容忍项 |
| **单个模块/接口** | 对该模块逐维度深度审查 | 发现清单 + 重构方向 |
| **设计文档（无代码）** | 侧重 D1/D2/D3 抽象质量 + D7"设计两次"痕迹；以"设计风险"而非"代码位置"表述 | 设计风险清单 |

技术栈识别按项目根文件——**主适配栈：前端 Vue+ElementUI+JS、后端 Java(Spring)、C#(.NET)**；其他语言（C/C++/Go/Python/Rust 等）亦支持。多语言项目按子目录分别识别、报告按技术栈分节呈现。详见 [references/language-mappings.md](references/language-mappings.md)。

## 两层审核流程

### 第一步 · 准备
1. 确认审核对象类型与技术栈（必要时读 language-mappings 对应小节）。
2. 整库审核时，先标出**热点模块**（变更频繁 + 被广泛依赖）——这是复杂性贡献最大的部分。

### 第二步 · 第一层：红旗扫描（高召回、机械、可并行）
用 14 个红旗做快速扫描，**只标候选，不确认**。

- **机械辅助**：对审核范围跑扫描脚本（半自动、跨语言、仅标准库）：
  ```bash
  python scripts/scan_red_flags.py <path> [--lang auto] [--format md|json] [--min-repeat 5]
  ```
  脚本检测 RF05 传递方法、RF06 重复块、RF11 模糊名、RF14 通用容器、战术痕迹。**它只是候选，必须人工确认。**
- **人工核对**：脚本覆盖不到的红旗（信息泄漏、时间分解、虚假抽象、非明显代码等）按 [references/red-flags-checklist.md](references/red-flags-checklist.md) 逐条核对。
- **可并行 fan-out**：把范围切成文件/模块，每块一个扫描代理持清单核对。

### 第三步 · 第二层：深度原则审查（高精度、需推理）
对热点模块和第一层候选，按 **7 个维度**逐个评估。每命中一个维度，读对应判据文档：

| 维度 | 一句话 | 何时精读 |
|---|---|---|
| **D1 模块深邃度** | 接口是否换来了足够的隐藏复杂性？ | 浅类/薄包装/类炎/虚假抽象 → [dimension-deep-modules.md](references/dimension-deep-modules.md) |
| **D2 信息隐藏** | 改一条设计决策要动几个模块？ | 知识散落、时间分解、过度暴露 → [dimension-info-hiding.md](references/dimension-info-hiding.md) |
| **D3 抽象与分层** | 相邻层抽象是否相同？净收益？ | 传递方法、重复、专用污染 → [dimension-abstraction.md](references/dimension-abstraction.md) |
| **D4 错误处理** | 异常能否定义掉/屏蔽/聚合/崩溃？ | 异常过多、到处 try/catch → [dimension-errors.md](references/dimension-errors.md) |
| **D5 注释契约** | 注释描述"不明显"之物？接口/实现分离？ | 注释复述代码、接口污染实现 → [dimension-comments.md](references/dimension-comments.md) |
| **D6 命名与一致性** | 名字精确？相似事物相似方式？ | 模糊名、难挑名、同名两用 → [dimension-naming.md](references/dimension-naming.md) |
| **D7 明显性与战略心态** | 读者第一猜测正确？战术负债？ | 非明显代码、违反读者期望、战术痕迹 → [dimension-strategy.md](references/dimension-strategy.md) |

### 第四步 · 评级与报告
按 [references/report-template.md](references/report-template.md) 产出三段式报告：复杂性地形图 → 发现清单（按严重度）→ 战略建议。

## 关键纪律（不可违背）

1. **判据卡**：每条发现必须能填满——`症状（变更放大/认知负担/未知未知）+ 病因（依赖/模糊）+ 证据(file:line) + 红旗编号 + 违反原则 + ≥2 个重构方向`。填不满 → **否决，不要凑数**。
2. **设计两次**：每条发现给**至少两个**候选重构方案（哪怕其中一个明显次优），这本身就是在践行原则。
3. **零容忍**：小问题也要记录，用**低严重度 + 批量修复建议**呈现，**绝不因"小"而忽略**——复杂性是增量累积的。
4. **症状优先级**：恶化"未知的未知"的发现，默认不低于"中"，多数为"高"。
5. **区分性质**：bug 交 `code-review`，风格偏好不计入，**只有设计层面的复杂性负债才进本报告**。
6. **可追溯**：每条发现引用对应的红旗编号与原则，必要时指向原书章节（[软件设计哲学.md](软件设计哲学.md)）。

## 参考资料索引（按需加载，勿一次性全读）

- 判据根基：[references/complexity-theory.md](references/complexity-theory.md)（审核前必读，判据存疑时复读）
- 第一层：[references/red-flags-checklist.md](references/red-flags-checklist.md)（14 红旗速查）
- 七维度细则：`references/dimension-{deep-modules,info-hiding,abstraction,errors,comments,naming,strategy}.md`（命中哪个读哪个）
- 多语言落地：[references/language-mappings.md](references/language-mappings.md)（识别技术栈后读对应小节）
- 报告骨架：[references/report-template.md](references/report-template.md)（产出报告时读）
- 扫描脚本：[scripts/scan_red_flags.py](scripts/scan_red_flags.py)（第一层机械辅助）
- 原书全文：[软件设计哲学.md](软件设计哲学.md)（章节级精读依据）

## 设计原则速览（16 条，报告时引用编号）

复杂性增量累积须关注小事 · 仅工作代码不够 · 持续小投资改进设计 · 模块应深邃 · 接口使常见使用最简 · 接口比实现更需简单 · 通用模块更深邃 · 分离通用与专用代码 · 不同层不同抽象 · 向下拉低复杂性 · 定义错误使之不存在 · 设计两次 · 注释描述不明显之物 · 软件为易读非易写设计 · 增量应是抽象非功能 · 分离并强调重要事物。
