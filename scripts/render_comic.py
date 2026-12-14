#!/usr/bin/env python3
"""在底图上方文案区叠加黑色文案，highlights 词标红。

要点：文案区约上方 42%（不再严格 1/3）；先铺一层羽化渐变浅色衬底，
alpha 按背景亮度自适应（越暗越浓），保证黑字可读且与画面无硬分隔线；
字号 54；标红词整块不被换行拆散；默认裁掉底部一条去掉图像工具的 AI 水印。

用法: python render_comic.py <底图> <storyboard.json> <格id> <输出图> [--crop-bottom 0.06]
退出码: 0 = 成功; 1 = 运行时错误(受控); 2 = 用法/依赖错误。
确定性: 同输入(底图+数据+字体)必得同输出。
"""
import json
import os
import sys

FONT_CANDIDATES = [
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/msyhbd.ttc",
    "C:/Windows/Fonts/simhei.ttf",
    "C:/Windows/Fonts/simsun.ttc",
    "/System/Library/Fonts/PingFang.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
]

INK = (28, 28, 30)          # 正文近黑
RED = (198, 40, 40)         # 重点标红
WASH = (250, 246, 236)      # 羽化衬底色（暖白，配怀旧风）
TEXT_RATIO = 0.42           # 文案区占画面高度（放宽，不再严格1/3）
FONT_SIZE = 54              # 字号（加大一号）
MARGIN_X = 76
TOP_PAD = 68
LINE_GAP = 20
TARGET_LUMA = 205           # 衬底后期望达到的背景亮度
ALPHA_MIN = 0.20            # 浅色背景也铺一层薄纱，统一观感
ALPHA_MAX = 0.90            # 深色背景上限，仍保留画面质感
CROP_BOTTOM = 0.06          # 默认裁掉底部6%去掉 AI 水印（0=不裁）


def err(msg, code=1):
    print("ERROR: " + msg)
    return code


def load_pillow():
    try:
        from PIL import Image, ImageDraw, ImageFont, ImageStat
        return Image, ImageDraw, ImageFont, ImageStat
    except ImportError:
        print("ERROR: 缺少 Pillow。请先执行: pip install Pillow")
        sys.exit(2)


def pick_font(size, bold=False):
    from PIL import ImageFont
    order = FONT_CANDIDATES[:]
    if bold:
        order.sort(key=lambda p: 0 if ("msyhbd" in p.lower()) else 1)
    for p in order:
        if os.path.isfile(p):
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                continue
    return None


def split_highlight(text, highlights):
    """把文本切成 [(片段, 是否标红)]，按 highlights 优先最长匹配。"""
    if not highlights:
        return [(text, False)]
    marks = sorted([w for w in highlights if w], key=len, reverse=True)
    tokens = []
    i = 0
    n = len(text)
    while i < n:
        hit = None
        for w in marks:
            if text.startswith(w, i):
                hit = w
                break
        if hit:
            tokens.append((hit, True))
            i += len(hit)
        else:
            tokens.append((text[i], False))
            i += 1
    merged = []
    for seg, red in tokens:
        if merged and merged[-1][1] == red:
            merged[-1] = (merged[-1][0] + seg, red)
        else:
            merged.append((seg, red))
    return merged


def layout_lines(text, highlights, draw, font, red_font, max_width):
    """按像素宽度换行，返回 [[(片段,是否标红)]]
    中文逐字断行，标点不爆头，标红词作为不可分割整体不被换行拆散。
    """
    segs = split_highlight(text, highlights)
    lines = [[]]
    cur_w = 0.0
    no_start = "，。！？、；：）》」』】,.!?;:)]}"
    for seg, red in segs:
        f = red_font if red else font
        if red:
            seg_w = sum(draw.textlength(ch, font=f) for ch in seg)
            if seg_w <= max_width:
                if cur_w + seg_w > max_width and lines[-1]:
                    lines.append([])
                    cur_w = 0.0
                lines[-1].append((seg, red))
                cur_w += seg_w
            else:
                for ch in seg:
                    w = draw.textlength(ch, font=f)
                    if cur_w + w > max_width and lines[-1]:
                        lines.append([])
                        cur_w = 0.0
                    lines[-1].append((ch, red))
                    cur_w += w
        else:
            for ch in seg:
                w = draw.textlength(ch, font=f)
                if cur_w + w > max_width and lines[-1]:
                    if ch in no_start:
                        lines[-1].append((ch, red))
                        cur_w += w
                        continue
                    lines.append([])
                    cur_w = 0.0
                lines[-1].append((ch, red))
                cur_w += w
    return lines


def crop_bottom_band(img, ratio):
    """裁掉图片底部 ratio 比例的一条，去掉图像工具打的 AI 生成水印。
    ratio<=0 时原样返回。水印位于右下角约底部 4.5% 内，默认 6% 覆盖。"""
    if ratio <= 0:
        return img
    ratio = min(ratio, 0.4)
    keep = max(1, int(img.height * (1 - ratio)))
    if keep >= img.height:
        return img
    return img.crop((0, 0, img.width, keep))


def normalize_image(img, cw, ch):
    """把底图居中裁剪到画布比例再缩放到画布尺寸，消除图像工具取整误差。"""
    from PIL import Image as _Image
    if img.width < cw // 2 or img.height < ch // 2:
        return None
    target = cw / ch
    cur = img.width / img.height
    if cur > target:
        nw = int(img.height * target)
        left = (img.width - nw) // 2
        img = img.crop((left, 0, left + nw, img.height))
    elif cur < target:
        nh = int(img.width / target)
        top = (img.height - nh) // 2
        img = img.crop((0, top, img.width, top + nh))
    return img.resize((cw, ch), _Image.Resampling.LANCZOS)


def apply_wash(img, zone_h):
    """在文案区铺羽化渐变浅色衬底：alpha 按背景亮度自适应，底部淡出到0。
    返回叠加后的 RGB 图。"""
    from PIL import Image as _Image, ImageDraw as _Draw, ImageStat as _Stat
    gray = img.crop((0, 0, img.width, zone_h)).convert("L")
    mean_luma = _Stat.Stat(gray).mean[0]
    frac = (TARGET_LUMA - mean_luma) / TARGET_LUMA
    frac = max(ALPHA_MIN, min(ALPHA_MAX, frac))
    alpha_top = int(frac * 255)

    layer = _Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = _Draw.Draw(layer)
    for y in range(zone_h):
        t = y / zone_h
        # 顶部平、底部快速淡出（ease-in 曲线），与画面柔和衔接无硬边
        a = int(alpha_top * (1.0 - t ** 1.6))
        if a > 0:
            d.line((0, y, img.width, y), fill=WASH + (a,))
    base = img.convert("RGBA")
    return _Image.alpha_composite(base, layer).convert("RGB")


def parse_args(argv):
    """解析位置参数与可选 --crop-bottom <0~0.4>。返回 (args, crop_bottom, err_code)。"""
    crop = CROP_BOTTOM
    pos = []
    i = 0
    while i < len(argv):
        if argv[i] == "--crop-bottom":
            if i + 1 >= len(argv):
                return None, None, err("--crop-bottom 缺少数值", 2)
            try:
                crop = float(argv[i + 1])
            except ValueError:
                return None, None, err("--crop-bottom 必须是 0~0.4 的小数", 2)
            if not (0 <= crop <= 0.4):
                return None, None, err("--crop-bottom 超出范围（0~0.4）", 2)
            i += 2
        elif argv[i].startswith("--"):
            return None, None, err("未知参数: " + argv[i], 2)
        else:
            pos.append(argv[i])
            i += 1
    if len(pos) != 4:
        print("用法: python render_comic.py <底图> <storyboard.json> <格id> <输出图> [--crop-bottom 0.06]")
        return None, None, 2
    return pos, crop, 0


def main():
    Image, ImageDraw, ImageFont, ImageStat = load_pillow()
    pos, crop_bottom, code = parse_args(sys.argv[1:])
    if code:
        return code
    bg_path, sb_path, pid_s, out_path = pos
    try:
        pid = int(pid_s)
    except ValueError:
        return err("格id 必须是整数", 2)

    try:
        with open(sb_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        return err("读取分镜失败: " + str(e), 2)

    panel = None
    for p in data.get("panels", []):
        if p.get("id") == pid:
            panel = p
            break
    if panel is None:
        return err("找不到 id=%s 的分镜" % pid)
    if not panel.get("confirmed"):
        return err("该格 confirmed=false，未经确认不得出图（两段式门禁）")

    try:
        img = Image.open(bg_path).convert("RGB")
    except OSError as e:
        return err("底图打开失败: " + str(e))

    cw, ch = data.get("canvas", {}).get("width"), data.get("canvas", {}).get("height")
    if (cw, ch) != (1080, 1440):
        return err("canvas 必须为 1080×1440", 2)
    # 先在原底图上裁掉底部水印带，再归一化
    img = crop_bottom_band(img, crop_bottom)
    norm = normalize_image(img, cw, ch)
    if norm is None:
        return err("底图尺寸 %sx%s 过小，无法归一化到 %sx%s" % (img.width, img.height, cw, ch))
    img = norm

    zone_h = int(img.height * TEXT_RATIO)
    img = apply_wash(img, zone_h)

    font = pick_font(FONT_SIZE, bold=False)
    red_font = pick_font(FONT_SIZE, bold=True)
    if font is None or red_font is None:
        return err("未找到可用中文字体，请安装微软雅黑/苹方/Noto CJK", 2)

    draw = ImageDraw.Draw(img)
    max_width = img.width - 2 * MARGIN_X
    text = panel["narration"]
    highlights = panel.get("highlights", [])
    lines = layout_lines(text, highlights, draw, font, red_font, max_width)

    line_h = FONT_SIZE + LINE_GAP
    if TOP_PAD + len(lines) * line_h > zone_h:
        return err("文案 %d 行超出文案区容量，请缩短 narration 或减少字数" % len(lines))

    y = TOP_PAD
    for line in lines:
        x = MARGIN_X
        for seg, red in line:
            f = red_font if red else font
            draw.text((x, y), seg, font=f, fill=RED if red else INK)
            x += draw.textlength(seg, font=f)
        y += line_h

    try:
        img.save(out_path)
    except OSError as e:
        return err("保存失败: " + str(e))
    print("OK: 已生成 %s（%d 行，标红 %d 词，字号 %d，裁底去水印 %d%%）" % (
        out_path, len(lines), len(highlights), FONT_SIZE, int(crop_bottom * 100)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
