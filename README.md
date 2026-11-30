# ChatGPT Legacy：可安装的对话风格 skill

这是一套给 Codex 和其他会读取 skill 的代理使用的长期行为规范。它把一种已经用过的回答方式固定下来：理解表面问题背后的真实意图，把分析写清楚，核对事实，用标题、表格和真正有帮助的图组织信息。简单问题短而完整，复杂问题充分展开。回答用自然、成熟的中文，不用工程状态汇报，也不用客服话术。信息类回答结束后停住，不再追加引导性提问。

换模型时，保留的是这套行为，而不是某一版模型的权重或 ChatGPT 的原生界面。入口是根目录 [SKILL.md](SKILL.md)。

仓库里的 47 则对话和 105 张图是完整语料，供对照风格。使用时阅读它们，不要改写原回答，也不要另造图片冒充原图。

## 怎么约束 Codex

需要两层一起用。`~/.codex/AGENTS.md` 是每次对话都在的精简底线；本技能在问题匹配时再加载排版、推理、视觉细则和范例。只装技能、不合并全局指令，其他项目里不会自动带上这套底线。只复制全局指令、不安装技能，代理看不到范例和细则。

推理强度和回答长短是两件事。下面的 `model_reasoning_effort = "high"` 提高的是分析投入。简单题仍然应当短而完整，复杂题展开到什么程度，由 [AGENTS.md](AGENTS.md) 第 4 节和 [SKILL.md](SKILL.md) 决定，不由这个配置项决定。

### 1. 合并全局行为规范

| 系统 | 全局指令 |
| --- | --- |
| macOS / Linux | `~/.codex/AGENTS.md` |
| Windows | `C:\Users\<username>\.codex\AGENTS.md` |

- 该路径还没有文件：把本仓库的 [AGENTS.md](AGENTS.md) 复制过去。
- 该路径已经有别的指令：把本文件的十节合并进去，留下你原有的、与这套风格不冲突的规则。不要先清空再整文件覆盖。

在本仓库里工作时，Codex 也会读项目根目录的 `AGENTS.md`。具体项目里的指令可能盖过全局偏好。希望所有项目都沿用这套底线时，仍然要写入上面的全局路径。

本仓库不会自动修改你电脑上的 Codex 配置。

### 2. 合并三个配置键

配置文件路径：macOS / Linux 为 `~/.codex/config.toml`，Windows 为 `C:\Users\<username>\.codex\config.toml`。

打开现有文件，只新增或更新下面三个键，其余键保持不动（包括模型名、沙箱、审批、MCP 和项目信任等）：

```toml
model_reasoning_effort = "high"
personality = "friendly"
web_search = "live"
```

含义与可选档位见 [config.example.toml](config.example.toml)。建议组合是 High、Friendly 和 Live Search。若某个键已经存在，只改它的值，不要删除文件里的其他设置。客户端若把同类选项写在别的表里，以该客户端的实际结构为准，仍然只动这三项。

`model_reasoning_effort` 不是输出长度开关。调到 `"high"` 之后，模型可以想得更充分，最后仍可能只写出很短的文字。该长该短，看 [AGENTS.md](AGENTS.md)。

### 3. 安装技能本身

Codex 读取的是 `~/.codex/skills/<目录名>/SKILL.md`。把本仓库整个目录装到技能名对应的文件夹，使目录名与 [SKILL.md](SKILL.md) 开头的 `name: chatgpt-legacy` 一致。只拷贝一个 `SKILL.md`、不带同目录的规范、`examples/` 和 `evals/`，文中的链接会失效。

macOS / Linux：

```bash
mkdir -p ~/.codex/skills
git clone https://github.com/CoraEJones/chat_style.git ~/.codex/skills/chatgpt-legacy
```

Windows（PowerShell 或命令提示符里的 `git`）：

```bat
git clone https://github.com/CoraEJones/chat_style.git %USERPROFILE%\.codex\skills\chatgpt-legacy
```

已经克隆过时，在该目录执行 `git pull` 更新。其他会加载 Agent Skill 的代理，把同一目录放到它的 skills 路径，入口仍是根目录 `SKILL.md`。临时使用时，也可以在本仓库的工作目录里直接让代理阅读 `SKILL.md`。

安装后可以用类似下面的话开头：

```text
使用 chatgpt-legacy 回答。先理解我的真实意图。复杂问题充分展开，简单问题短而完整。需要核对的事实请查来源，并分开事实、分析和推测。有助于理解时，用对比图、大数字指标卡、条形图或并列流程卡。不要用工程状态汇报或客服口吻。信息类回答结束后不要追问。
```

界面元数据在 [agents/openai.yaml](agents/openai.yaml)。

## 文件地图

| 路径 | 作用 |
| --- | --- |
| [SKILL.md](SKILL.md) | 技能入口：何时使用、先读哪些文件、回答时遵守什么、如何对照范例 |
| [AGENTS.md](AGENTS.md) | 十节精简底线，复制或合并进 `~/.codex/AGENTS.md` |
| [config.example.toml](config.example.toml) | 建议合并的三个配置键，不是已经写好的本机配置 |
| [STYLE.md](STYLE.md) | 语言气质和 Markdown 排版 |
| [REASONING.md](REASONING.md) | 分析框架、输出深度、事实与来源 |
| [VISUALIZATION.md](VISUALIZATION.md) | 图文、数据图和交互页面的使用边界，以及已入库的视觉形式 |
| [examples/](examples/INDEX.md) | 47 则真实对话和 105 张图。总表是 [examples/INDEX.md](examples/INDEX.md)，原文在 `examples/collected/`，图片在 `examples/collected/assets/` |
| [evals/test_questions.md](evals/test_questions.md) | 固定测试题。换模型时用同一组题，不要替换旧题 |
| [evals/quality_rubric.md](evals/quality_rubric.md) | 八个维度的风格评分和权重 |
| [evals/USER_MATERIALS.md](evals/USER_MATERIALS.md) | 若继续补充个人真实问题或新范例，需要哪些材料 |
| [scripts/](scripts/) | 从公开分享页提取可见文本的维护脚本。使用技能时不必运行 |
| [agents/openai.yaml](agents/openai.yaml) | Codex 技能列表中的显示名和默认提示 |

分类导读：`examples/science.md`、`history.md`、`philosophy.md`、`finance.md`、`technology.md`、`garment.md`、`conversation.md`、`complex.md`、`visualization.md`。

## 语料里有什么

八类都已有案例：科学、历史政治、哲学、经济金融、日常交流（含旅行与生活决策）、技术（含服装外贸与打板）、作为图文能力出现的视觉呈现，以及一则独立的跨领域综合。图片覆盖对比图、大数字指标卡、条形图、并列流程卡，以及各类里已经保存的层次条、因果图、折线和结构示意。索引和每张图的归属以 [examples/INDEX.md](examples/INDEX.md) 为准。

这些是风格样本，不是新的事实数据库。回答当前问题时仍要核对时效性和专业事实，不能把范例里的数字搬到另一题上。

## 换模型之后怎么检查

用 [evals/test_questions.md](evals/test_questions.md) 的同一组通用题作答，再按 [evals/quality_rubric.md](evals/quality_rubric.md) 打分。先看八个维度各自的升降，再看综合分。字数和有没有加粗，不能代替这个检查。通用题末尾留有个人真实问题的位置；补入之后与通用题一起保留，不要用新题换掉旧题。
