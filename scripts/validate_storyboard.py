#!/usr/bin/env python3
"""校验人生副本分镜 JSON 是否满足数据契约。

用法: python validate_storyboard.py <storyboard.json>
退出码: 0 = 通过; 1 = 数据不合规; 2 = 用法/文件错误。
只读，不修改任何文件。
"""
import json
import sys


REQUIRED_TOP = ("canvas", "panels")
REQUIRED_PANEL = ("id", "stage", "narration", "highlights", "scene", "emotion", "confirmed")


def fail(msg):
    print("ERROR: " + msg)
    return 1


def validate(data):
    errs = []
    if not isinstance(data, dict):
        return ["根节点必须是 JSON 对象"]

    for k in REQUIRED_TOP:
        if k not in data:
            errs.append("缺少顶层字段: " + k)

    canvas = data.get("canvas")
    if canvas is not None:
        if not isinstance(canvas, dict):
            errs.append("canvas 必须是对象")
        else:
            for ck in ("width", "height"):
                if ck not in canvas:
                    errs.append("canvas 缺少 " + ck)
                elif not isinstance(canvas[ck], int) or canvas[ck] <= 0:
                    errs.append("canvas." + ck + " 必须是正整数")
            if isinstance(canvas.get("width"), int) and isinstance(canvas.get("height"), int):
                if canvas["width"] != 1080 or canvas["height"] != 1440:
                    errs.append("画幅必须是 1080×1440（当前 %sx%s）" % (canvas["width"], canvas["height"]))

    panels = data.get("panels")
    if panels is not None:
        if not isinstance(panels, list) or not panels:
            errs.append("panels 必须是非空数组")
        else:
            seen_ids = set()
            for i, p in enumerate(panels):
                if not isinstance(p, dict):
                    errs.append("panels[%d] 必须是对象" % i)
                    continue
                for pk in REQUIRED_PANEL:
                    if pk not in p:
                        errs.append("panels[%d] 缺少字段 %s" % (i, pk))
                pid = p.get("id")
                if not isinstance(pid, int):
                    errs.append("panels[%d].id 必须是整数" % i)
                else:
                    if pid in seen_ids:
                        errs.append("panels[%d].id 重复: %s" % (i, pid))
                    seen_ids.add(pid)
                narration = p.get("narration")
                if not isinstance(narration, str) or not narration.strip():
                    errs.append("panels[%d].narration 必须是非空字符串" % i)
                else:
                    if "他" in narration or "主人公" in narration:
                        errs.append("panels[%d].narration 含第三人称，人生副本须用第二人称「你」" % i)
                    marks = [x for x in ("仿佛", "宛如", "不禁", "破防", "泪目", "yyds") if x in narration]
                    if marks:
                        errs.append("panels[%d].narration 含非平实用词: %s" % (i, "/".join(marks)))
                hl = p.get("highlights")
                if not isinstance(hl, list):
                    errs.append("panels[%d].highlights 必须是数组" % i)
                else:
                    if not (1 <= len(hl) <= 3):
                        errs.append("panels[%d].highlights 数量须在 1–3（当前 %d）" % (i, len(hl)))
                    if isinstance(narration, str):
                        for w in hl:
                            if not isinstance(w, str) or not w:
                                errs.append("panels[%d].highlights 含空/非字符串" % i)
                            elif w not in narration:
                                errs.append("panels[%d].highlights「%s」不是 narration 的子串" % (i, w))
                for sk in ("stage", "scene", "emotion"):
                    sv = p.get(sk)
                    if not isinstance(sv, str) or not sv.strip():
                        errs.append("panels[%d].%s 必须是非空字符串" % (i, sk))
                if not isinstance(p.get("confirmed"), bool):
                    errs.append("panels[%d].confirmed 必须是布尔" % i)
    return errs


def main():
    if len(sys.argv) != 2:
        print("用法: python validate_storyboard.py <storyboard.json>")
        return 2
    path = sys.argv[1]
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return fail("文件不存在: " + path)
    except json.JSONDecodeError as e:
        return fail("JSON 解析失败: " + str(e))
    except OSError as e:
        return fail("读取失败: " + str(e))

    errs = validate(data)
    if errs:
        print("分镜校验 FAIL（%d 项）:" % len(errs))
        for e in errs:
            print("  - " + e)
        return 1
    n = len(data.get("panels", []))
    conf = sum(1 for p in data["panels"] if p.get("confirmed"))
    print("分镜校验 PASS：%d 格，已确认 %d 格，画幅 %sx%s" % (
        n, conf, data["canvas"]["width"], data["canvas"]["height"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
