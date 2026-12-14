# 人生副本图文漫画 · 独立技能包

把「人生副本」主题写成爆款叙事文案 + 分镜，确认后产出**上方留白、黑字、重点标红的竖版图文漫画**。

## 特点

- **完全自包含**：内置 382 种手绘风格索引、叙事方法论、分镜模板、叠字脚本。不依赖任何外部技能或仓库，运行时无需联网。
- **跨工具通用**：遵循通用 `SKILL.md` 规范（frontmatter 仅 `name` / `description` / `version`），可装进任何支持该规范的 AI 助手。
- **两段式硬门禁**：先出文案分镜给你确认，确认后才出图，绝不擅自出图。
- **文字零错字**：文案由本地脚本叠在留白区（黑字 + 重点标红），不依赖 AI 画中文。

## 目录结构

```
life-comic/
├── SKILL.md                        技能入口（通用 frontmatter）
├── README.md                       本说明
├── references/
│   ├── viral-narrative.md          爆款叙事方法论与范例拆解
│   ├── style-guide.md              内置风格库用法 + 风格配方
│   └── style_library.json          382 种风格结构化索引（内置）
├── scripts/
│   ├── build_style_index.py        风格检索 find_styles() + 可选重建
│   ├── validate_storyboard.py      分镜数据校验
│   └── render_comic.py             叠字 / 裁底 / 衬底合成
├── templates/
│   ├── storyboard.schema.json      分镜数据契约
│   └── copywriting-template.md     文案版式
└── test/
    └── run_all.py                  自验证集（35 例）
```

## 安装（按你的 AI 工具选择）

技能规范是通用的：**把整个 `life-comic/` 目录放到工具约定的 skills 目录即可**。各工具常见位置：

| AI 工具 | 安装位置（放整个 `life-comic/` 目录） |
| --- | --- |
| Claude Code | `~/.claude/skills/life-comic/`（项目级 `.claude/skills/`） |
| Cursor | 项目内 `.cursor/rules/` 或工具的设置目录（按其 skill 规范） |
| Gemini CLI | `~/.gemini/skills/life-comic/`（`GEMINI.md` 声明） |
| OpenAI Codex / 通用 Agent | 任意 skills 目录，在 agent 配置中指向该 `SKILL.md` |
| WorkBuddy | `~/.workbuddy/skills/life-comic/` |

> 若某工具使用 `AGENTS.md` / `GEMINI.md` 等清单文件，在其中加入一行指向本技能的 `SKILL.md` 即可被发现。具体目录以你所装工具的版本文档为准——本包不绑定任何工具的专属路径。

## 运行依赖（一次性准备）

```bash
pip install Pillow          # 图片合成
```

- **Python 3.8+**：运行脚本。
- **Pillow**：`render_comic.py` 依赖；缺失时脚本会给出安装提示。
- **中文字体**：Windows 微软雅黑 / macOS 苹方 / Linux Noto CJK 任一即可，脚本会按内置候选路径自动查找。
- **图像生成工具**：出底图用你当前 AI 环境自带的任意图像生成能力；若环境没有，技能会停在出图前，交付完整提示词清单供你自行出图。

## 自检

在 `life-comic/` 目录下运行：

```bash
python test/run_all.py
```

全绿（35 通过 / 0 失败）即表示校验、叠字、裁底、风格检索全部正常。

## 用法

对 AI 助手说：

- 出文案分镜：`人生副本，镇长的一生，水墨写实风`
- 指定风格编号：`人生副本，北漂十年返乡，FB-006 风格`
- 只要文案：`帮我写「外卖骑手的一生」的爆款文案和分镜`
- 确认后出图：`确认` / `定稿，进画面`

流程：解析主题 → 写文案 → 切分镜 → **停下问你确认** → 确认后逐格出图 → 叠字裁底 → 交付成品。

## 成品规格

1080×1440（3:4）竖版，上方约 42% 为黑字文案区（重点词标红、羽化衬底无硬边），下方约 58% 为画面。支持 `--crop-bottom` 裁掉图像工具打的底部水印带。

## 数据与版权说明

- 风格索引源自公开项目 `yang0/handraw-style` 的风格图鉴，已预解析为 JSON 随包分发，运行时不依赖该项目。参考图未随包附带，走纯文字提示词模式。
- 文案只写原创叙事，借鉴的是结构（人生阶梯 + 具体数字 + 反问收尾），不整段复制网上爆款原文。
- AI 生成内容的标识应遵守所用图像平台及当地规定；本包仅裁掉落在底部水印带内的平台标识，不提供刻意抹除超出该区域标识的能力。

版本：1.4.0（独立自包含版）
