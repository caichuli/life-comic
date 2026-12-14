#!/usr/bin/env python3
"""人生副本技能验证集：真跑校验脚本 + 叠字脚本的边界用例。

用法: python test/run_all.py
退出码: 0 = 全绿; 1 = 有用例失败。
所有夹具在临时目录现场合成，不依赖任何真实用户素材。
"""
import json
import os
import re
import subprocess
import sys
import tempfile

from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
try:
    from render_comic import layout_lines, split_highlight, crop_bottom_band
except ImportError:
    layout_lines = None
    crop_bottom_band = None
try:
    from build_style_index import find_styles
except ImportError:
    find_styles = None

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
VALIDATE = os.path.join(ROOT, "scripts", "validate_storyboard.py")
RENDER = os.path.join(ROOT, "scripts", "render_comic.py")
PY = sys.executable

passed = 0
failed = 0


def run(script, args):
    return subprocess.run([PY, script] + args, capture_output=True, text=True)


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print("  PASS  " + name)
    else:
        failed += 1
        print("  FAIL  " + name + ("  | " + detail if detail else ""))


def base_panel(**over):
    p = {
        "id": 1, "stage": "开场", "narration": "22岁那年，你独自来到北京，月租1800没有窗户。",
        "highlights": ["22岁", "1800"], "scene": "地铁口背影", "emotion": "怅然",
        "confirmed": True,
    }
    p.update(over)
    return p


def base_sb(panels=None):
    return {
        "title": "人生副本：测试", "style": "怀旧手绘",
        "canvas": {"width": 1080, "height": 1440},
        "theme": "今天你要体验的人生副本是：测试的普通人的一生",
        "copy": "测试文案",
        "panels": panels if panels is not None else [base_panel()],
    }


def dump(tmp, name, obj):
    path = os.path.join(tmp, name)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)
    return path


def test_validate():
    print("[A] validate_storyboard.py")
    with tempfile.TemporaryDirectory() as tmp:
        # A1 正常
        p = dump(tmp, "good.json", base_sb([base_panel(id=1), base_panel(id=2, stage="爬坡")]))
        r = run(VALIDATE, [p])
        check("A1 合规样例 EXIT 0", r.returncode == 0, r.stdout + r.stderr)
        # A2 标红非子串
        p = dump(tmp, "hl.json", base_sb([base_panel(highlights=["不存在的词"])]))
        r = run(VALIDATE, [p])
        check("A2 标红非子串 EXIT 1", r.returncode == 1, r.stdout)
        # A3 第三人称
        p = dump(tmp, "3rd.json", base_sb([base_panel(narration="他拖着行李箱来到北京。")]))
        r = run(VALIDATE, [p])
        check("A3 第三人称 EXIT 1", r.returncode == 1, r.stdout)
        # A4 画幅错
        sb = base_sb(); sb["canvas"] = {"width": 1080, "height": 1920}
        p = dump(tmp, "canvas.json", sb)
        r = run(VALIDATE, [p])
        check("A4 非3:4画幅 EXIT 1", r.returncode == 1, r.stdout)
        # A5 id 重复
        p = dump(tmp, "dup.json", base_sb([base_panel(id=1), base_panel(id=1)]))
        r = run(VALIDATE, [p])
        check("A5 id重复 EXIT 1", r.returncode == 1, r.stdout)
        # A6 空 panels
        p = dump(tmp, "empty.json", base_sb([]))
        r = run(VALIDATE, [p])
        check("A6 空分镜 EXIT 1", r.returncode == 1, r.stdout)
        # A7 缺必填字段
        bad = base_panel(); del bad["scene"]
        p = dump(tmp, "miss.json", base_sb([bad]))
        r = run(VALIDATE, [p])
        check("A7 缺必填字段 EXIT 1", r.returncode == 1, r.stdout)
        # A8 非平实用词
        p = dump(tmp, "ai.json", base_sb([base_panel(narration="你仿佛置身梦境，不禁泪目。")]))
        r = run(VALIDATE, [p])
        check("A8 非平实用词 EXIT 1", r.returncode == 1, r.stdout)
        # A9 文件不存在
        r = run(VALIDATE, [os.path.join(tmp, "nope.json")])
        check("A9 文件不存在 EXIT 1", r.returncode == 1, r.stdout)
        # A10 用法错误
        r = run(VALIDATE, [])
        check("A10 无参数 EXIT 2", r.returncode == 2, r.stdout)


def make_bg(path, blank=True, dark=False):
    color = (28, 28, 30) if dark else (235, 228, 210)
    img = Image.new("RGB", (1080, 1440), color)
    if not blank:
        # 在顶部文案区画密集高对比条纹，模拟复杂背景
        from PIL import ImageDraw
        d = ImageDraw.Draw(img)
        for x in range(0, 1080, 12):
            d.line((x, 0, x, 480), fill=(10, 10, 10), width=6)
    img.save(path)


def test_render():
    print("[B] render_comic.py")
    with tempfile.TemporaryDirectory() as tmp:
        sb = dump(tmp, "sb.json", base_sb())
        bg = os.path.join(tmp, "bg.png")
        make_bg(bg, blank=True)
        out = os.path.join(tmp, "out.png")
        # B1 正常叠字
        r = run(RENDER, [bg, sb, "1", out])
        check("B1 正常叠字 EXIT 0", r.returncode == 0, r.stdout + r.stderr)
        check("B1b 输出文件存在", os.path.isfile(out))
        # B2 确定性
        out2 = os.path.join(tmp, "out2.png")
        r2 = run(RENDER, [bg, sb, "1", out2])
        same = os.path.isfile(out2) and open(out, "rb").read() == open(out2, "rb").read()
        check("B2 同输入字节一致", same)
        # B3 未确认门禁
        sb_uc = dump(tmp, "uc.json", base_sb([base_panel(confirmed=False)]))
        r = run(RENDER, [bg, sb_uc, "1", os.path.join(tmp, "x.png")])
        check("B3 未确认拒绝出图 EXIT 1", r.returncode == 1, r.stdout)
        # B4 找不到格
        r = run(RENDER, [bg, sb, "99", os.path.join(tmp, "y.png")])
        check("B4 不存在的格 EXIT 1", r.returncode == 1, r.stdout)
        # B5 深色背景：羽化衬底后黑字可读（背景亮度显著提升）
        bg_dark = os.path.join(tmp, "bgdark.png")
        make_bg(bg_dark, blank=True, dark=True)
        out5 = os.path.join(tmp, "z.png")
        r = run(RENDER, [bg_dark, sb, "1", out5])
        if r.returncode == 0 and os.path.isfile(out5):
            from PIL import ImageStat
            im5 = Image.open(out5).convert("L")
            luma = ImageStat.Stat(im5.crop((0, 68, 1080, 300))).mean[0]
            check("B5 深色背景衬底后亮度达标", luma > 140, "亮度=%.1f" % luma)
        else:
            check("B5 深色背景衬底后亮度达标", False, r.stdout + r.stderr)
        # B5b 复杂背景不再一刀切拒绝，靠衬底处理仍出图
        bg_c = os.path.join(tmp, "bgc.png")
        make_bg(bg_c, blank=False)
        r = run(RENDER, [bg_c, sb, "1", os.path.join(tmp, "zc.png")])
        check("B5b 复杂背景衬底处理出图 EXIT 0", r.returncode == 0, r.stdout + r.stderr)
        # B6 图像工具取整尺寸(1072×1440)自动归一化成功
        bg_int = os.path.join(tmp, "int.png")
        Image.new("RGB", (1072, 1440), (230, 230, 230)).save(bg_int)
        out6 = os.path.join(tmp, "w.png")
        r = run(RENDER, [bg_int, sb, "1", out6])
        ok6 = r.returncode == 0 and os.path.isfile(out6) and Image.open(out6).size == (1080, 1440)
        check("B6 取整尺寸1072x1440归一化成功", ok6, r.stdout + r.stderr)
        # B6b 底图过小仍拒绝
        bg_tiny = os.path.join(tmp, "tiny.png")
        Image.new("RGB", (300, 400), (230, 230, 230)).save(bg_tiny)
        r = run(RENDER, [bg_tiny, sb, "1", os.path.join(tmp, "t.png")])
        check("B6b 过小底图 EXIT 1", r.returncode == 1, r.stdout)
        # B7 用法错误
        r = run(RENDER, [])
        check("B7 无参数 EXIT 2", r.returncode == 2, r.stdout)
        # B7a 裁底函数规则级断言：底部带被裁掉、ratio=0 原样返回
        if crop_bottom_band:
            t = Image.new("RGB", (100, 100), (255, 255, 255))
            c = crop_bottom_band(t, 0.06)
            z = crop_bottom_band(t, 0)
            check("B7a 裁底6%高度变94", c.size == (100, 94), str(c.size))
            check("B7a2 ratio=0原样返回", z.size == (100, 100), str(z.size))
        # B7b --crop-bottom 0 保留全图高度（归一化后仍 1080x1440，但底图不被裁）
        out_full = os.path.join(tmp, "full.png")
        r = run(RENDER, [bg, sb, "1", out_full, "--crop-bottom", "0"])
        check("B7b crop-bottom=0 EXIT 0", r.returncode == 0, r.stdout + r.stderr)
        # B7c 非法裁底比例被拒
        r = run(RENDER, [bg, sb, "1", os.path.join(tmp, "bad.png"), "--crop-bottom", "0.9"])
        check("B7c 非法裁底比例 EXIT 2", r.returncode == 2, r.stdout)
        # B7d 裁底默认生效的端到端提示（输出信息含"裁底去水印"）
        r = run(RENDER, [bg, sb, "1", os.path.join(tmp, "wm.png")])
        check("B7d 默认裁底生效", "裁底去水印 6%" in r.stdout, r.stdout)
        # B8 超长文案溢出
        long_text = "你" * 400
        sb_long = dump(tmp, "long.json", base_sb([base_panel(narration=long_text, highlights=["你"])]))
        r = run(RENDER, [bg, sb_long, "1", os.path.join(tmp, "l.png")])
        check("B8 超长文案拒绝 EXIT 1", r.returncode == 1, r.stdout)
        # B9 标红词不被换行拆散（规则级断言）
        if layout_lines:
            from PIL import ImageDraw, ImageFont
            try:
                from render_comic import FONT_CANDIDATES
            except ImportError:
                FONT_CANDIDATES = []
            dummy = Image.new("RGB", (10, 10))
            d = ImageDraw.Draw(dummy)
            f = ImageFont.load_default()
            for fp in FONT_CANDIDATES:
                if os.path.isfile(fp):
                    try:
                        f = ImageFont.truetype(fp, 46)
                        break
                    except OSError:
                        continue
            text = "今天你要体验的人生副本是：北漂十年最终返乡的普通人"
            lines = layout_lines(text, ["北漂十年", "返乡"], d, f, f, 936)
            joined = "".join("".join(seg for seg, _ in ln) for ln in lines)
            row_strs = ["".join(s for s, _ in ln) for ln in lines]
            # 每个标红词必须完整落在同一行内（不能被换行拆散）
            whole = all(any(w in row for row in row_strs) for w in ["北漂十年", "返乡"])
            check("B9 标红词整块不拆行", joined == text and whole, repr(row_strs))


def test_style_index():
    print("[C] handraw 风格索引")
    idx_path = os.path.join(ROOT, "references", "style_library.json")
    if not os.path.isfile(idx_path):
        check("C1 风格索引存在", False, "缺少 style_library.json")
        return
    with open(idx_path, "r", encoding="utf-8") as f:
        idx = json.load(f)
    check("C1 风格索引382条", idx.get("total") == 382 and len(idx.get("styles", [])) == 382,
          "total=%s len=%s" % (idx.get("total"), len(idx.get("styles", []))))
    nums = [s["number"] for s in idx["styles"]]
    check("C2 编号连续1-382", sorted(nums) == list(range(1, 383)))
    # 每条必备字段
    need = ("number", "code", "name_en", "author", "group", "traits_zh", "ref_image")
    ok_fields = all(all(k in s for k in need) for s in idx["styles"])
    check("C3 字段齐全", ok_fields)
    if find_styles:
        crayon = find_styles(idx, "蜡笔")
        check("C4 中文气质检索命中蜡笔风", any(s["code"] == "FH-014" for s in crayon),
              str([s["code"] for s in crayon[:5]]))
        bycode = find_styles(idx, "FB-006")
        check("C5 按代号检索命中", len(bycode) >= 1 and bycode[0]["code"] == "FB-006",
              str([s["code"] for s in bycode[:3]]))
        bynum = find_styles(idx, "#041")
        check("C6 按编号检索命中", any(s["number"] == 41 for s in bynum),
              str([s["number"] for s in bynum[:3]]))
        none = find_styles(idx, "")
        check("C7 空关键词返回空", none == [])
    # 编号不进提示词：提示词模板只用 author/name_en/traits，不含 #NNN
    s0 = idx["styles"][0]
    anchor = "%s 的 %s" % (s0["author"], s0["name_en"])
    check("C8 风格锚点不含编号", "#" not in anchor and not re.search(r"\b[FGH][A-I]-\d{3}\b", anchor), anchor)


if __name__ == "__main__":
    print("=== 人生副本技能验证集 ===")
    test_validate()
    test_render()
    test_style_index()
    print("\n总计: %d 通过 / %d 失败" % (passed, failed))
    sys.exit(1 if failed else 0)
