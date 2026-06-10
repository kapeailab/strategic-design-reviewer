# 多语言映射：原则到语言的落地

> 原书例子以 Java/C++ 为主。本文件把"模块、接口、异常、隐藏、注释"等核心概念映射到各主流语言。
> **本 SKILL 的主适配栈：前端 Vue + ElementUI + JavaScript，后端 Java（含 Spring），以及 C# / .NET**——这三栈做详尽专项；其余语言保留简要。
> SKILL 启动时识别技术栈，按需精读对应小节。

## 目录
1. [通用映射总表](#通用映射总表)
2. [深邃度如何跨语言衡量](#深邃度如何跨语言衡量)
3. [前端：Vue + ElementUI + JavaScript（主栈·详尽）](#前端vue--elementui--javascript主栈详尽)
4. [后端：Java（含 Spring）（主栈·详尽）](#后端java含-spring主栈详尽)
5. [C# / .NET（主栈·详尽）](#c-net主栈详尽)
6. [C / C++（简要）](#c--c简要)
7. [Go / Python / Rust（简要）](#go--python--rust简要)
8. [识别技术栈](#识别技术栈)

---

## 通用映射总表

| 设计概念 | 通用含义 |
|---|---|
| **模块** | 有接口+实现的代码单元：组件 / 类 / 服务 / 函数 / store |
| **接口（正式）** | 签名、类型、参数：函数签名 / 类型签名 / props 定义 |
| **接口（非正式）** | 行为、约束、调用顺序：注释/doc 约定（Javadoc / JSDoc / XML doc） |
| **深邃模块** | 简单接口藏复杂实现——见[深邃度衡量](#深邃度如何跨语言衡量) |
| **信息隐藏** | 设计决策不外泄：访问控制 + 不暴露内部表示 |
| **异常** | 改变正常控制流的条件：异常 / 错误返回值 / 状态码 / Result |
| **通用容器陷阱** | Pair/Tuple/Object 掩盖语义 |

---

## 深邃度如何跨语言衡量

跨语言通用的"深度"直觉判据（不依赖语法）：

```
深度信号 = (对外暴露的 API 表面 + 必须读的文档量)  相对  (内部实现规模/复杂度)
```
- 接口薄、实现厚 → 深；接口≈实现 → 浅。

**可操作的近似指标**（启发式，非教条）：
- 公共 API 数量 vs 实现行数。
- 使用者需读多少文档才能正确调用。
- 一个常见用例要调用几次、传多少参数。
- 是否有"必须先调 A 再调 B""构造/init 后必须配置"等隐性时序约束。

---

## 前端：Vue + ElementUI + JavaScript（主栈·详尽）

### 模块单元
- `.vue` SFC 组件（template / script / style 三段）是**首要模块**。
- 组合式函数（composable，`useXxx`）是可复用的深邃模块单元。
- Pinia / Vuex store、路由守卫、API 封装层（axios 实例/拦截器）、工具函数。

### 接口
- **props** 是组件的正向接口；**emit / defineExpose** 是反向接口；**slot** 是内容扩展点。
- composable 的**返回值结构**即其接口——返回过大的 reactive 对象 = 接口臃肿（RF04）。

### 主栈高发红旗

| 红旗 | Vue/ElementUI 中的表现 | 维度 |
|---|---|---|
| **props 透传多层**（prop drilling） | 把用户信息/配置从根组件逐层传到深层组件，每层都声明同名 prop | RF05/D3 → provide/inject 或 composable |
| **mixin 混入** | 隐式注入 data/methods，来源不明、同名冲突难追 | D2 未知的未知 → 优先组合式函数（显式 import） |
| **巨型 SFC** | 单组件上千行，template 里几十个 `v-if`，setup() 包揽一切 | D1 浅而臃肿 + D2 信息混合 → 按职责拆分/composable 抽取 |
| **直接改 props** | 子组件直接 mutate 传入的 prop 对象，违反单向数据流 | D1 虚假抽象 → emit 事件由父修改 |
| **全局事件总线 / EventBus** | `bus.$emit/$on` 散落，谁监听了什么无从知晓 | D2 隐性依赖 → Pinia/明确的事件类型 |
| **`::v-deep` 穿透 ElementUI** | 用深度选择器改 `el-table`/`el-form` 内部 class | D2 信息泄漏（依赖第三方内部结构）→ 用 props/官方扩展点 |
| **巨型 `el-form`** | 一个表单塞所有字段、所有校验、所有联动 | RF04 过度暴露 → 分步/子表单组件 |
| **watch 链式副作用** | A 变→watch 改 B→B 的 watch 改 C，控制流难追 | D7 非明显 → computed 派生或显式 action |
| **store 暴露原始 state** | Pinia store 直接 export 可变 state，组件随处改 | D2 → 只导出 actions/getters，state 封装 |

### 错误处理（D4）
- 前端错误**聚合到边界**：axios 响应拦截器统一处理 HTTP 错误 + `app.config.errorHandler` + 组件 `errorCaptured`。
- 避免**每个请求各 try/catch**（应聚合）；避免吞掉错误（`catch(e){}` 空处理 = 战术痕迹）。
- "定义掉"：表单校验失败不抛异常，用 ElementUI 的 `validate` 返回值驱动 UI 反馈。

### 信息隐藏要点
- 组件只 `defineProps`/`defineEmits` 必要项；内部状态用 `ref`/`reactive` 私有。
- composable 只返回调用方需要的最小集合；内部辅助函数不导出。
- API 封装层隐藏 baseURL/拦截器/序列化细节，调用方只管业务方法。

---

## 后端：Java（含 Spring）（主栈·详尽）

### 模块单元
- `@Service` / `@Repository` / `@Component` / `@Controller`(`@RestController`) 是模块边界；`package` 是更大边界。
- 分层本身就是信息隐藏：Controller 隐藏协议、Service 隐藏业务、Repository 隐藏持久化。

### 接口
- 服务类的 **public 方法 + Javadoc** 是接口（非正式部分靠 Javadoc，缺则"未知的未知"）。
- REST 端点签名 + 请求/响应 DTO 是对前端的接口。

### 主栈高发红旗

| 红旗 | Java/Spring 中的表现 | 维度 |
|---|---|---|
| **上帝 Service** | 一个 `@Service` 几千行、几十个 public 方法，所有业务塞一起 | D1 浅而臃肿 → 按领域拆 |
| **字段注入 `@Autowired`** | `@Autowired private X x;` 散落各处，依赖不明显 | D2 → 构造器注入（依赖显式、可测） |
| **Entity 直接返回前端** | `@RestController` 返回 JPA Entity，泄漏持久化结构 | D2 信息泄漏 → DTO 隔离 + Mapper |
| **Mapper/Converter 散落** | Entity↔DTO 转换规则在各 Service 手写、重复 | RF02/RF06 → 统一转换模块 |
| **`@Transactional` 范围过大** | 整个方法包事务，含远程调用/慢操作 | D7 非明显 + 性能 → 收窄事务边界 |
| **异常各处 try/catch** | 每个 Service 方法各 catch、各返回不同错误码 | D4 → 自定义业务异常 + `@ControllerAdvice` 聚合 |
| **Lombok `@Data`/`@Setter` 暴露 Entity** | Entity 全暴露 getter/setter，等于 public | D2 → Entity 字段按需只读，DTO 用 record |
| **静态工具类滥用** | `XxxUtils` 里堆各种不相关静态方法 | D3 专用污染 → 归入有状态的领域服务 |
| **配置硬编码 / 散落** | 魔法值、URL 散在多处 `@Value` | RF02 → 集中配置类 |

### 错误处理（D4，与原书高度相关）
- **聚合优先**：自定义清晰的**少数**业务异常（如 `BizException(code,msg)`），让它们抛到 Controller 层，由 `@ControllerAdvice` 统一转成响应。**不要**每个方法各 try/catch。
- **定义掉**：可恢复的业务前置条件（如"已存在则返回 existing"），用幂等方法而非抛异常。
- 受检异常（checked）慎用——会污染所有调用者签名；倾向 unchecked 业务异常 + 聚合。

### 信息隐藏要点
- Controller 不接触 Entity，Service 不接触 HTTP 细节——分层即隐藏。
- Repository 接口隐藏查询实现（Spring Data 的 interface 即深邃接口典范）。
- 构造器注入使依赖显式、可测、可被 IDE 追踪（把"不明显依赖"变"明显"）。

---

## C# / .NET（主栈·详尽）

### 模块单元
- `class` / `record`（不可变 DTO 首选）/ `interface` / `struct`；`namespace` / `assembly` 作边界。
- ASP.NET Core 中 Controller / Service / Repository 模式同 Java Spring。

### 接口
- `interface` 显式契约；**XML 文档注释（`///`）**是非正式接口的载体（缺则未知的未知）。

### 主栈高发红旗

| 红旗 | C#/.NET 中的表现 | 维度 |
|---|---|---|
| **`async void`** | 事件处理器外的 `async void`，异常无法捕获（黑洞） | D4 → `async Task` + 顶层聚合 |
| **`IDisposable` 释放散落** | 各处手写 `Dispose`/漏 `using`，资源管理不集中 | D2 → 工厂/统一生命周期管理 |
| **LINQ 链过长** | 多层 `.Where().Select().GroupBy()...` 嵌套难读 | D7 非明显 → 拆中间变量 + 注释意图 |
| **God object** | 巨型 `Form`/`Controller`/Manager 集中过多职责 | D1 → 按领域拆分 |
| **异常层级过深** | 大量自定义 `XxxException` 继承链，抛多处理少 | D4 → 聚合到中间件/过滤器 |
| **`dynamic`/`object` 滥用** | 绕过类型系统，接口不可知 | D7 → 强类型 / record |
| **DTO/Entity 转换重复** | 手写映射散落（同 Java） | RF06 → AutoMapper 统一或 record 表达式拷贝 |

### 错误处理（D4）
- 倾向**中间件 / 异常过滤器**聚合（ASP.NET Core 的 `UseExceptionHandler`），而非每个 action 各 try/catch。
- C# 无受检异常，但同样遵循"定义掉 → 屏蔽 → 聚合 → 崩溃"优先级。
- `Result<T>` / OneOf 模式可用于把可恢复错误建模为值（呼应"定义掉"思想）。

---

## C / C++（简要）

- 模块单元：C 的 `.h`/`.c`（头文件即接口）；C++ 的 class、pImpl 惯用法隐藏实现布局。
- 接口：头文件是最纯粹的接口隔离；C++ 公开头文件会暴露布局 → 优先 pImpl。
- 异常：C 靠返回码（注意每处检查的认知负担，聚合或崩溃）；C++ 异常跨 FFI/ABI 边界问题多。
- 深邃度典范：Unix/POSIX 系统调用正是原书核心正例。

## Go / Python / Rust（简要）

- **Go**：无异常，错误是返回值（天然契合"思考处理"，但仍需聚合）；interface 应**小**（`io.Reader` 典范）；panic 仅用于不可恢复。导出标识符必须有 godoc 注释（= 非正式接口）。
- **Python**：duck typing → 类型注解 + docstring 是接口契约；`Protocol`/`ABC` 显式契约；`dict.get` 幂等缺省是"定义掉"典范；忌 `*args,**kwargs` 滥用（接口不可知）。
- **Rust**：`Result`/`Option` 是"定义掉"哲学典范；`unwrap()`/`expect()` 仅用于确不可恢复；`?` 运算符受控传播 + 顶层聚合；封装强项，易做深邃模块。

---

## 识别技术栈

审核开始时，快速判定技术栈以选择映射小节：

- **前端**：`package.json` 看 `dependencies`——`vue`→Vue（看是否配 `element-ui`/`element-plus`）；`react`/`angular` 另算。
- **后端**：`pom.xml`/`build.gradle`→Java（看是否有 `spring-boot-starter-*`）；`*.csproj`/`.sln`→C#/.NET。
- **多语言项目**（典型：Vue 前端 + Java/C# 后端）：**按子目录分别识别，审核报告按技术栈分节呈现**。
- 单体仓库：每个子项目作独立审核范围。

> 原则通用、载体各异。无论何种语言，审核的终极判据不变：**这段设计是否引入了不必要的依赖或模糊？**（见 [complexity-theory.md](complexity-theory.md)）
