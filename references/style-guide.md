# 内置风格库与风格提示词

## 已内置的能力（无需安装任何外部技能）

本技能包内置 `style_library.json`——**382 种手绘风格的结构化索引**（9 组 FA–FI），从公开项目 yang0/handraw-style 的风格图鉴预解析而来，随包分发、运行时无需联网或安装该项目。每条含：

- `number`：全局编号 1–382
- `code`：分类编号，如 `FB-006`
- `group` + `group_name`：所属分组
- `name_en`：英文风格名
- `author`：参考作者
- `traits_zh`：核心特征（中文）
- `ref_image`：参考图相对路径（本包不含参考图，走纯文字模式）

另有 5 条**内置风格配方**作为兜底（见文末），即使索引丢失也能出图。

## 四条硬约束（写画面提示词时必须遵守）

1. **纯图模式**：只要画面提示词，**不要把文字画进画面**——AI 画中文易错字且无法精确标红。文字由 `render_comic.py` 叠在留白区。
2. **上方留白**：画面主体（人物/场景）压在下方，上方约 40% 是尽量干净的背景（天空、白墙、虚化远景、纯色渐层），不放关键元素。提示词写：`top forty percent kept clean and empty as plain background for text overlay; main subject in the lower portion`。
3. **全篇统一**：同一个人生副本的所有分镜用**同一风格 + 同一主角外形描述**（年龄变化用「同一个人的不同年龄，五官/发型/标志物一致」锁定），避免风格漂移。
4. **编号不进提示词**：提示词正文里**禁止出现任何编号**（`#018` / `SC-021` / `FB-006` 等），只用自然语言风格名，否则生图模型会把编号当文字画进画面。编号只用于内部检索。

## 选风格流程

1. **用户怎么点风格**，三种都接受：
   - 报编号/代号：`FB-006`、`#041`、`168号`；
   - 说中文气质词：治愈/水墨/蜡笔/绘本/社论幽默/日系/国风/黏土……——用 `find_styles(index, 关键词)` 检索，把命中候选（编号+英文名+作者）列给用户选，或按主题气质自动选一个并说明理由；
   - 不指定——按主题深层语境从全库开放式推荐 1 款（严禁写死"主题→编号"映射），简述 1 句理由。
2. **检索方法**（在技能目录内）：
   ```python
   import sys, json; sys.path.insert(0, "scripts")
   from build_style_index import find_styles
   idx = json.load(open("references/style_library.json", encoding="utf-8"))
   hits = find_styles(idx, "蜡笔")   # 中文/英文/作者/编号模糊匹配
   ```
3. **定下来后锁定**：把选中的 `code`/`number` 记入本次任务，全篇 5–7 格都用它，不中途换。

## 拼装提示词模板（每格）

取选中风格的 `author` + `name_en` + `traits_zh`（过滤掉含"避免/不要/不准/禁止"的否定句，只留正向特征），按下面拼：

```
【画面】{panels[].scene 的内容}
【风格锚点】参考作者与风格名称：{author} 的 {name_en}
【风格特征】{traits_zh 的正向部分，用中文自然语言转述}
【构图】竖版3:4，上方约40%留干净背景用于放文字（无人物和重要元素），主体人物和场景集中在下方，画面不出现任何文字
【角色一致性】同一个中国男性/女性，短发，旧夹克，五官/发型/标志物前后一致（年龄变化保留特征）
【情绪】{panels[].emotion}
EN: {scene 译英}, style of {author} / {name_en}, {traits 译英正向部分}, vertical 3:4, top forty percent kept clean and empty as plain background for text overlay with no text in image, main subject in the lower portion, consistent character appearance, {emotion 译英}
```

> 风格锚点只用**作者名+英文风格名+正向特征**。编号绝不写进提示词正文。若 traits 为空（约 21 条无特征），只用作者名+英文名，仍可出图。

## 兜底：内置风格配方（索引不可用或用户只要基础风格时）

| 配方 | 中文风格串 | 英文风格串 | 适用 |
| --- | --- | --- | --- |
| 怀旧手绘 | 怀旧铅笔手绘漫画，柔和线稿，暖黄怀旧色调，纸张颗粒质感，简约治愈 | nostalgic hand-drawn pencil comic, soft line art, warm vintage tone, paper grain texture, minimalist healing style | 返乡/童年/回忆类 |
| 手绘蜡笔 | 手绘蜡笔风格插画，蜡笔笔触与颗粒质感，粗犷彩色线条，蜡笔涂色，手工绘本感，温暖明快 | hand-drawn crayon style illustration, visible crayon strokes and waxy grain texture, bold colorful lines, crayon coloring, handmade picture-book feel, warm and bright | 回忆/温情/治愈类 |
| 城市写实 | 写实向手绘插画，清冷都市色调，细腻光影，电影感构图 | realistic hand-drawn illustration, cool urban palette, delicate lighting, cinematic composition | 北漂/大厂/职场类 |
| 平涂绘本 | 扁平手绘绘本风，柔和撞色，圆润线条，温暖治愈 | flat hand-drawn picture book, soft color blocking, rounded lines, warm and healing | 教师/家庭/温情类 |
| 水墨写实 | 当代水墨漫画，留白构图，淡彩，东方意境 | contemporary ink comic, generous negative space, light wash, oriental mood | 镇长/乡土/人生感悟类 |

拼装模板同上，把【风格锚点】【风格特征】两行合并为 `【风格】{内置配方中文风格串}` 即可。

## 索引重建（可选）

本包已内置成品索引，一般无需重建。若你手上有更新版的风格图鉴 `STYLES.md`，可用 `python scripts/build_style_index.py <STYLES.md> [输出路径]` 重建——脚本会校验解析出的条数与编号连续性，确定性输出。

## 留白与可读性处理

文字区可读性由 `render_comic.py` 的羽化渐变衬底兜底：按背景亮度自适应铺暖白纱（越暗越浓、底部淡出到 0），深色背景也能保证黑字清晰。只有当主体人物被画进上方文字区、文字压到人物脸上时才需重出图（提示词加强 `main subject strictly in the lower portion, keep top area empty`）。
