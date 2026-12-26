"""Check evidence, dependencies and human decisions. Never grants approval."""

import hashlib
import json
import re
import sys
from pathlib import Path

MAIN = ["叙事", "连续性", "构图", "可读性", "声画", "完整性"]
EXTRA = ["表演", "服装", "光影", "景别", "转场", "画面重复度"]


def require(ok, why):
    if not ok:
        raise ValueError(why)


def note(s):
    return (
        isinstance(s, str)
        and len(s.strip()) >= 4
        and not re.search(
            r"待填|待复核|未确认|未检查|请填写|待验证|待检查|尚未|占位|未观看|未播放|未验收|未实测",
            s,
        )
    )


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


# 登记中的显式否定、待定和疑问不能当成同意。消息真实性仍由操作者核对。
BLOCKED_DECISION = re.compile(
    r"待确认|未确认|未通过|不同意|不通过|驳回|暂缓|未授权|无授权|不授权|待授权|"
    r"(?:暂不|先不|先别|不要|不能)(?:再)?(?:授权|确认|制作|开工|推进|继续|通过|交付|进入|做)|"
    r"暂停制作|待修改|改完再|改后再|暂时不|还没通过|(?:通过|同意|确认|继续)(?:了|吗)?[?？]"
)


def decision(d, scope, h):
    require(
        d["通过"] is True and d["范围"] == scope and d["sha256"] == h,
        "未确认当前范围与版本 " + scope,
    )
    quote = d["原话"]
    require(
        isinstance(quote, str)
        and quote.strip()
        and not BLOCKED_DECISION.search(quote)
        and note(d["消息来源"]),
        "缺少有效决定或消息定位 " + scope,
    )


def inspect(row, base, confirm):
    scope = row["范围"]
    root = base / row["review"]
    report = root / "media.json"
    require(digest(report) == row["报告sha256"], "审片报告已变化")
    m = json.loads(report.read_text(encoding="utf-8"))
    h = digest(root / m["video"])
    require(h == m["sha256"] == row["sha256"], "视频版本不匹配")
    require(m["issues"] == [] and row["红线"] == [], "技术失败或红线")
    require(
        type(m["warnings"]) is list
        and len(m["warnings"]) == len(row["警告复核"])
        and all(note(x) for x in row["警告复核"]),
        "警告未逐条复核",
    )
    if scope in ("开幕","样片","整片"):
        from importlib.util import spec_from_file_location, module_from_spec
        path=Path(__file__).resolve().parents[3]/"motion-showreel/scripts/cinema_review.py"
        require(path.is_file(),"缺少 Garden 逐镜验收工具")
        loader=spec_from_file_location("cinema_review",path)
        cinema=module_from_spec(loader)
        loader.loader.exec_module(cinema)
        folder=root/"garden"
        require((folder/"review.json").is_file() and digest(folder/"review.json")==row.get("Garden复核sha256"),"Garden 复核未绑定或已变")
        master=base/row["主轴"]
        receipt=cinema.verify(folder,h,digest(master))
        clock=cinema.read(master)
        require(clock.get("opening") is None and clock["fps"]==m["fps"],"神话主轴错误")
        if scope=="整片":
            require(m["frames"]==clock["frames"],"神话成片未覆盖全片")
        require(receipt["count"]==m["frames"] and (scope=="样片" or receipt["start"]==0) and
                receipt["shots"]==cinema.samples(clock,receipt["start"],m["frames"]),"Garden 取证范围不符")
    ev = m["evidence"]
    for pat in (r"overview\.jpg", r"motion-\d+\.jpg", r"frame-\d+\.png"):
        require(any(re.fullmatch(pat, k) for k in ev), "缺少抽帧证据")
    for k, v in ev.items():
        require(Path(k).name == k and digest(root / k) == v, "抽帧文件不匹配")
    for k in ["逐帧", "正常速度", "声轨", "重渲", "接缝", "小屏"]:
        require(note(row["复核"][k]), "缺少复核 " + k)
    if scope == "整片":
        require(note(row["复核"]["交付物"]), "未核交付物")
    total = 0
    for group, keys in [("评分", MAIN), ("专项", EXTRA)]:
        require(set(row[group]) == set(keys), "评分项不完整")
        for key in keys:
            val, proof = row[group][key]
            require(note(proof), key + " 缺少证据")
            if group == "专项" and val == "不适用":
                require(
                    proof.startswith("无此项：") and len(proof) > 8,
                    key + " 缺少不适用依据",
                )
                continue
            require(type(val) is int and 8 <= val <= 10, key + " 未达 8 分或非整数")
            if group == "评分":
                total += val
    require(total >= 51, "平均低于 8.5")
    if confirm:
        decision(row["用户确认"], scope, h)
    return total


def check(spec, base):
    action = spec["动作"]
    n = spec["总章数"]
    rows = spec["记录"]
    require(
        type(n) is int and n >= 1 and isinstance(rows, list) and rows, "缺少章数或记录"
    )
    chapters = [f"C{i:02}" for i in range(1, n + 1)]
    scopes = [r["范围"] for r in rows]
    if action == "送审":
        require(
            len(rows) == 1
            and scopes[0] in ["开幕", "试镜", "最难镜", "样片", "整片", *chapters],
            "一次仅可内审一个有效范围",
        )
        total = inspect(rows[0], base, False)
        return f"仅本版内审合格 {total}/60，送审前核对进度，不代表批准或获准推进"
    if action=="神话交付":
        require(scopes==["样片","整片"],"需连续样片和全片证据")
        if spec.get("handoff") or spec.get("handoff_sha256"):
            from importlib.util import spec_from_file_location, module_from_spec
            helper=Path(__file__).resolve().parents[3]/"ezra-cinematic-director/scripts/handoff.py"
            loader=spec_from_file_location("exchange",helper)
            exchange=module_from_spec(loader)
            loader.loader.exec_module(exchange)
            doc=json.loads((base/spec["handoff"]).read_text(encoding="utf-8"))
            clock=json.loads((base/rows[1]["主轴"]).read_text(encoding="utf-8"))
            require(doc["series"]=="myth" and exchange.validate(doc,True,clock)==spec["handoff_sha256"],"神话交接版本不符")
        else:
            require(note(spec.get("旧稿依据","")), "需已确认交接件或原工程锁稿依据")
        for name in ("标题","文案","风格帧"):
            item=spec[name]
            decision(item,name,digest(base/item["文件"]))
        require(digest(base/rows[0]["主轴"])==digest(base/rows[1]["主轴"]),"样片和全片的主轴不一致")
        for row in rows:
            inspect(row,base,False)
        require(rows[0]["sha256"]!=rows[1]["sha256"],"样片不能替代全片")
        return "神话制作检查已完成，仍须核实确认来源与交付范围"
    require(action in ["制样", "首章", "下一章", "合片", "交付"], "未知动作")
    draft = spec["创意"]
    decision(draft, "创意", digest(base / draft["文件"]))
    if action == "制样":
        expected = ["最难镜"]
    elif action == "首章":
        expected = ["最难镜", "样片"]
    elif action == "下一章":
        k = len(rows) - 2
        require(1 <= k < n, "章数与动作不符")
        expected = ["最难镜", "样片", *chapters[:k]]
    elif action == "合片":
        expected = ["最难镜", "样片", *chapters]
    else:
        expected = ["最难镜", "样片", *chapters, "整片"]
    require(scopes == expected, "缺少前序记录、跳章或顺序错误")
    chapter_versions = [r["sha256"] for r in rows if r["范围"] in chapters]
    require(
        len(set(chapter_versions)) == len(chapter_versions), "重复章节文件不能冒充新章"
    )
    if action != "制样":
        auth = spec["正式制作授权"]
        require(note(auth) and not BLOCKED_DECISION.search(auth), "缺少正式制作授权定位")
    for row in rows:
        inspect(row, base, row["范围"] != "最难镜")
    return "已核验登记顺序和版本 " + action + "，仍须对照真实消息与锁定分镜"


if __name__ == "__main__":
    try:
        f = Path(sys.argv[1])
        print(check(json.loads(f.read_text(encoding="utf-8")), f.parent))
    except (IndexError, KeyError, TypeError, ValueError, OSError, AttributeError) as e:
        sys.exit("BLOCKED " + str(e))
