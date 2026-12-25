#!/usr/bin/env python3
"""文案语义+形式双检查（书籍解释视频链路第 9 步）。

用法: python3 check_copy.py narration.json [--anchor 位置]
输入 JSON: {"anchor": "位置", "duration": 255.18, "groups": [
  {"id": "g01", "start": 0.09, "end": 4.10, "lines": ["你以为，这本书写的是偷情。"],
   "function": "钩子", "source": "个人读法", "anchor": false, "chapter": "钩子"}]}
function 取值: 钩子/证据/转折/呼吸/收尾
source 取值: 原著明文/转述/个人读法/导演增设/读者样本
ERROR 退出码 1，WARN 不阻断但须写入校验报告。
"""
import argparse, json, re, sys

FUNCS = {"钩子", "证据", "转折", "呼吸", "收尾"}
SOURCES = {"原著明文", "转述", "个人读法", "导演增设", "读者样本"}
STAT = re.compile(r"(\d+|[一二三四五六七八九十]+)\s*(篇|成|%|％)")
DENOM = re.compile(r"(里|中|篇中|个里|分母|最高赞|样本)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--anchor", default=None)
    a = ap.parse_args()
    data = json.load(open(a.file, encoding="utf-8"))
    groups = data.get("groups", [])
    anchor = a.anchor or data.get("anchor", "")
    duration = data.get("duration") or (groups[-1]["end"] if groups else 0)
    errors, warns = [], []
    if not groups:
        print("ERROR 无 groups"); return 1
    if not (180 <= duration <= 420):
        warns.append(f"总时长 {duration:.1f}s 不在 3–7 分钟（180–420s）")
    dashes = 0
    for g in groups:
        gid = g.get("id", "?")
        lines = g.get("lines", [])
        text = "".join(lines)
        dashes += text.count("—") + text.count("–")
        if g.get("function") not in FUNCS:
            errors.append(f"{gid} function 缺失或非法: {g.get('function')!r}")
        src = str(g.get("source", ""))
        if not any(src.startswith(s) for s in SOURCES):
            errors.append(f"{gid} source 缺失或非法: {src!r}（无来源主张不得保留）")
        if len(lines) > 2:
            errors.append(f"{gid} 超过两行")
        for ln in lines:
            n = len(re.sub(r"[\[\]\s]", "", ln))
            if n > 18:
                errors.append(f"{gid} 单行 {n} 字 > 硬上限 18: {ln}")
            elif n > 16:
                warns.append(f"{gid} 单行 {n} 字 > 16: {ln}")
        dwell = g.get("end", 0) - g.get("start", 0)
        chars = len(re.sub(r"[\[\]\s，。：；、！？「」《》]", "", text))
        if dwell < 2.2:
            errors.append(f"{gid} 停留 {dwell:.2f}s < 2.2s")
        if dwell and chars / dwell > 5.5:
            errors.append(f"{gid} 阅读速度 {chars/dwell:.1f} 字/秒 > 5.5")
        if STAT.search(text) and not DENOM.search(text):
            warns.append(f"{gid} 统计句疑似无分母/口径: {text}")
    if dashes > 3:
        errors.append(f"破折号 {dashes} 处 > 3")
    # 锚词回扣：钩子区 / 中段 / 结尾区各至少一次
    if anchor:
        hits = [g for g in groups if g.get("anchor") or anchor in "".join(g.get("lines", []))]
        pos = [g["start"] / duration for g in hits] if duration else []
        if len(hits) < 3:
            errors.append(f"锚词「{anchor}」回扣 {len(hits)} 次 < 3（钩子/中段/结尾）")
        else:
            if min(pos) > 0.15: warns.append(f"锚词首次出现 {min(pos):.0%}，钩子区未出现")
            if max(pos) < 0.85: warns.append(f"锚词末次出现 {max(pos):.0%}，结尾未重答")
            if not any(0.3 <= p <= 0.75 for p in pos): warns.append("锚词中段无回扣")
    # 反转位置约 58%
    turns = [g for g in groups if g.get("function") == "转折"]
    if not turns:
        errors.append("无 function=转折 的组（概念反转缺失）")
    elif duration:
        p = turns[0]["start"] / duration
        if not (0.45 <= p <= 0.70):
            warns.append(f"首个转折在 {p:.0%}，偏离约 58%（45–70% 外）")
    # re-hook：1/3 与 2/3 附近应有钩子组
    if duration:
        hooks = [g["start"] / duration for g in groups if g.get("function") == "钩子"]
        for target in (1/3, 2/3):
            if hooks and min(abs(h - target) for h in hooks) > 0.12:
                warns.append(f"{target:.0%} 附近无 re-hook（钩子组）")
    # 每章信息增量：至少一个证据或转折组
    chapters = {}
    for g in groups:
        chapters.setdefault(g.get("chapter", "未分章"), []).append(g)
    for ch, gs in chapters.items():
        if ch in ("钩子", "片名", "片尾", "未分章"):
            continue
        if not any(g.get("function") in ("证据", "转折") for g in gs):
            warns.append(f"章节「{ch}」无证据/转折组，疑似纯复述")
    # 开幕十秒：正文首组不应晚于 10s 太多，首组应在 5s 内出现中心句/钩子
    if groups[0].get("start", 0) > 5:
        warns.append(f"首组 {groups[0]['start']}s 才出现，开幕十秒内无文字钩子")
    for w in warns: print("WARN ", w)
    for e in errors: print("ERROR", e)
    print(f"共 {len(groups)} 组 / {duration:.1f}s，ERROR {len(errors)}，WARN {len(warns)}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
