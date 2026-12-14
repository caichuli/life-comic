#!/usr/bin/env python3
"""风格索引：内置成品检索 + 可选从外部 STYLES.md 重建。

本技能包已随包内置 references/style_library.json（382 种风格，无需联网或外部技能）。
日常用法只有一种——import find_styles 做检索：
    from build_style_index import find_styles
    hits = find_styles(index, "蜡笔")

仅在需要更新风格库时，才需要一份外部风格图鉴 STYLES.md 来重建：
    python build_style_index.py <STYLES.md 路径> [输出 JSON 路径]
无参数运行时会提示用法并校验内置索引是否存在，不接触任何外部目录。

退出码: 0 成功; 1 解析异常(条数不符); 2 依赖/用法错误。
确定性: 同输入必得同输出(固定排序、固定缩进)。
"""
import json
import os
import re
import sys

EXPECTED_COUNT = 382

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(HERE, "..", "references", "style_library.json")

# 分组标题: ## FA · 国际社论幽默（FA-001–FA-040 · 40 种）
RE_GROUP = re.compile(r"^##\s+([A-Z]{2})\s+·\s+(.+?)（", re.M)
# 单条: <img src='...' alt='CODE NAME'><br>**CODE** <small>(#N)</small> · NAME<br><sub>参考: AUTHOR</sub>[<br><details>...TRAITS</details>]
# 注意：约20个条目没有 <details> 核心特征，故 traits 段设为可选。
# alt 内容用非贪婪匹配到 "'><br>**CODE**" 之前，规避个别英文名含撇号(如 Don't)导致 HTML 分隔引号提前闭合。
RE_ITEM = re.compile(
    r"<img\s+src='([^']+)'[^>]*alt='(.*?)'>\s*<br>\s*"
    r"\*\*([A-Z]{2}-\d{3})\*\*\s*<small>\(#(\d+)\)</small>\s*·\s*(.*?)<br>\s*"
    r"<sub>参考:\s*(.*?)</sub>"
    r"(?:\s*<br>\s*<details><summary>[^<]*</summary><br>(.*?)</details>)?",
    re.S,
)


def clean(s):
    """清理 HTML 残留与多余空白。"""
    if not s:
        return ""
    s = re.sub(r"<br\s*/?>", " ", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = s.replace("&nbsp;", " ").replace("&amp;", "&")
    return re.sub(r"\s+", " ", s).strip()


def parse(styles_md):
    with open(styles_md, "r", encoding="utf-8") as f:
        text = f.read()

    # 建立"字符位置 -> 分组"映射，按分组切段解析
    groups = [(m.start(), m.group(1), clean(m.group(2))) for m in RE_GROUP.finditer(text)]
    if not groups:
        raise ValueError("未解析到任何风格分组标题")

    items = []
    for idx, (start, code, gname) in enumerate(groups):
        end = groups[idx + 1][0] if idx + 1 < len(groups) else len(text)
        segment = text[start:end]
        for m in RE_ITEM.finditer(segment):
            img, alt, style_code, num, name_en, author, traits = m.groups()
            items.append({
                "number": int(num),          # 全局编号 1..382（handraw 提示词用这个）
                "code": style_code.strip(),  # 分类编号 FA-001 等
                "group": code,
                "group_name": gname,
                "name_en": clean(name_en),
                "author": clean(author),
                "traits_zh": clean(traits),
                "ref_image": img.strip(),
            })

    # 去重（同一风格可能在导航/正文重复出现）并按全局编号排序
    seen = {}
    for it in items:
        seen[it["code"]] = it
    items = sorted(seen.values(), key=lambda x: x["number"])
    return items


def find_styles(index, keyword):
    """按中文/英文/作者/编号模糊检索，返回命中列表。供其它脚本 import 使用。
    编号支持三种写法：'#041' / '41' / 'FB-006'。"""
    kw = (keyword or "").strip().lower()
    if not kw:
        return []
    # 编号写法归一化：#041 / 041 / 41 都视作整数 41
    digits = kw.lstrip("#")
    as_num = int(digits) if digits.isdigit() else None
    out = []
    for it in index["styles"]:
        fields = [it["code"], it["name_en"], it["author"], it["traits_zh"], it["group_name"]]
        hay = (" ".join(fields) + " " + str(it["number"]) + " " + "%03d" % it["number"]).lower()
        if kw in hay or (as_num is not None and it["number"] == as_num):
            out.append(it)
    return out


def main():
    if len(sys.argv) < 2:
        # 无参数：只做内置索引自检，不接触任何外部路径
        if os.path.isfile(DEFAULT_OUT):
            idx = json.load(open(DEFAULT_OUT, encoding="utf-8"))
            n = idx.get("total", 0)
            print("内置风格索引就位: %s（%d 种风格）" % (DEFAULT_OUT, n))
            print("检索用法: from build_style_index import find_styles; find_styles(idx, '关键词')")
            return 0 if n == EXPECTED_COUNT else 1
        print("用法: python build_style_index.py <STYLES.md 路径> [输出 JSON 路径]")
        print("（本包应已内置 references/style_library.json；若无，请提供外部风格图鉴重建）")
        return 2
    src = sys.argv[1]
    dst = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_OUT
    if not os.path.isfile(src):
        print("ERROR: 找不到 STYLES.md: " + src, file=sys.stderr)
        return 2
    try:
        items = parse(src)
    except (OSError, ValueError) as e:
        print("ERROR: 解析失败: " + str(e), file=sys.stderr)
        return 1

    if len(items) != EXPECTED_COUNT:
        print("ERROR: 解析到 %d 条风格，期望 %d 条——STYLES.md 格式可能已变，请检查解析器"
              % (len(items), EXPECTED_COUNT), file=sys.stderr)
        return 1

    numbers = [it["number"] for it in items]
    if sorted(numbers) != list(range(1, EXPECTED_COUNT + 1)):
        print("ERROR: 全局编号不连续（%d 条），STYLES.md 可能换版" % len(numbers), file=sys.stderr)
        return 1

    payload = {
        "source": "https://github.com/yang0/handraw-style",
        "source_file": "STYLES.md",
        "total": len(items),
        "groups": sorted({it["group"] for it in items}),
        "styles": items,
    }
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print("OK: 解析 %d 种风格 -> %s" % (len(items), dst))
    print("分组: " + ", ".join(payload["groups"]))
    print("样例: #%d %s (%s) - %s" % (
        items[0]["number"], items[0]["name_en"], items[0]["code"], items[0]["author"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
