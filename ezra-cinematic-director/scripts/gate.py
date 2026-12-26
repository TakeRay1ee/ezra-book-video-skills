"""Check evidence, dependencies and human decisions. Never grants approval."""

import hashlib
import json
import re
import sys
from pathlib import Path

from art_gate import check_art, checklist, direction
from visual_plan import load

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
            r"待填|待复核|未确认|未检查|请填写|待验证|待检查|尚未|占位|未观看|未播放|未验收|未实测|未测|NOT_TESTED|NEEDS_FIX|未通过",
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
        isinstance(quote, str) and not re.search(r"[?？]|是否|吗$|能否", quote.strip()),
        "疑问不构成批准 " + scope,
    )
    if scope == "样片":
        quote = re.split(
            r"[，,。；]\s*(?:但)?(?:暂不|不|先别|别)(?:授权|开工|制作|做|进入)", quote
        )[0]
    deny = r"不批准|未批准|不可以|不要|不授权|别做|不允许|禁止|不予|先不|不要开始|别开始|不启动|先别|不许|别开工|不准|待定|拒绝|否决|不行|不能|不做|未同意|不确认|不想|不希望|不建议|不继续|还没|暂缓|暂不"
    require(not re.search(deny, quote), "决定含否定或暂缓 " + scope)
    if scope == "正式制作":
        require(
            re.search(
                r"(?:正式制作|开工|开拍|做第一章|进入首章|开始制作|授权制作)", quote
            ),
            "缺少正式制作授权原话",
        )
    require(
        isinstance(quote, str)
        and re.search(
            r"确认|同意|通过|批准|可以|授权|开工|开始|进入|做第一章|没问题|就用|^好[的了。！!]*$|^OK[!。！]*$",
            quote,
            re.IGNORECASE,
        )
        and not BLOCKED_DECISION.search(quote)
        and note(d["消息来源"]),
        "缺少有效决定或消息定位 " + scope,
    )


def inspect(row, base, confirm, mode, spec):
    scope = row["范围"]
    root = base / row["review"]
    report = root / "media.json"
    require(digest(report) == row["报告sha256"], "审片报告已变化")
    m = json.loads(report.read_text(encoding="utf-8"))
    h = digest(root / m["video"])
    require(h == m["sha256"] == row["sha256"], "视频版本不匹配")
    require(m["issues"] == [] and row["红线"] == [], "技术失败或红线")
    require(
        row["声轨约定"] in ("静音", "有声")
        and m["silent"] is (row["声轨约定"] == "静音"),
        "音轨与约定不符",
    )
    if not m["silent"]:
        require(
            m["audio"] and m["rms_dbfs"] and max(m["rms_dbfs"]) >= -60, "约定音轨未测"
        )
    if scope == "开幕":
        require(m["frames"] > 11 * m["fps"], "开幕缺11秒落角实帧")
    require(
        type(m["warnings"]) is list
        and len(m["warnings"]) == len(row["警告复核"])
        and all(note(x) for x in row["警告复核"]),
        "警告未逐条复核",
    )
    if scope in ("开幕","样片","整片"):
        from importlib.util import spec_from_file_location, module_from_spec
        path=Path(__file__).resolve().parents[2]/"motion-showreel/scripts/cinema_review.py"
        require(path.is_file(),"缺少 Garden 逐镜验收工具")
        loader=spec_from_file_location("cinema_review",path)
        cinema=module_from_spec(loader)
        loader.loader.exec_module(cinema)
        folder=root/"garden"
        require((folder/"review.json").is_file() and digest(folder/"review.json")==row.get("Garden复核sha256"),"Garden 复核未绑定或已变")
        master=root/load(root/"visual-review.json")["inputs"]["timeline"]["file"]
        receipt=cinema.verify(folder,h,digest(master))
        clock=cinema.read(master)
        require(receipt["count"]==m["frames"] and receipt["start"]==0 and
                receipt["shots"]==cinema.samples(clock,0,m["frames"]),"Garden 取证范围不符")
    ev = m["evidence"]
    for pat in (r"overview\.jpg", r"motion-\d+\.jpg", r"frame-\d+\.png"):
        require(any(re.fullmatch(pat, k) for k in ev), "缺少抽帧证据")
    for k, v in ev.items():
        require(Path(k).name == k and digest(root / k) == v, "抽帧文件不匹配")
    require(
        row["字幕检查"] == "PASS"
        and note(row["复核"]["字幕"])
        and not re.search(
            r"需要返修|(?<!没有)(?<!无)(?<!没有发现)字幕遮挡(?!检查|测试)|未通过|待修|未测",
            row["复核"]["字幕"],
        ),
        "字幕检查失败或未测",
    )
    if mode == "快速":
        require(row["档位"] == "快速" and note(row["复核"]["字幕"]), "快速档缺字幕检查")
        for file in ("visual-review.json", "art-review.json"):
            if (root / file).exists():
                data = load(root / file)
                require(
                    all(
                        data.get(k) != "NEEDS_FIX"
                        for k in ["audio", "playback", "measurements", "art"]
                    ),
                    "快速内审已有失败",
                )
                require(
                    data["sha256"] == h
                    and data["scope"] == scope
                    and not data.get("flags")
                    and not data.get("red_flags")
                    and all(
                        x["status"] != "NEEDS_FIX"
                        for x in [
                            *data.get("scores", {}).values(),
                            *data.get("shots", []),
                        ]
                    ),
                    "快速内审存在硬缺陷或错版",
                )
        return None
    require(type(row["书籍"]) is bool, "缺题材标记")
    if spec.get("handoff") or spec.get("handoff_sha256"):
        from handoff import validate
        doc=load(base/spec["handoff"])
        inputs=load(root/"visual-review.json")["inputs"]
        clock=load(root/inputs["timeline"]["file"])
        require(doc["project_id"]==row["作品ID"] and doc["series"]=="book","交接项目或系列不符")
        require(validate(doc,True,clock)==spec["handoff_sha256"],"冻结交接版本不符")
    elif row.get("书籍") and scope in ("样片","整片","C01","开幕"):
        require(note(spec.get("旧稿依据","")), "需已确认交接件或原工程锁稿依据")
    actor = check_art(root, row, m, mode, note)
    if spec["动作"] != "送审" and actor:
        require(spec["美术方向"]["有人物"] is True, "方向板与出镜不符")
    for k in ["逐帧", "正常速度", "声轨", "重渲", "接缝", "小屏"]:
        require(note(row["复核"][k]), "缺少复核 " + k)
    if scope == "整片":
        required = spec["约定交付物"]
        require(
            isinstance(required, list)
            and "影片" in required
            and all(isinstance(k, str) and k.strip() for k in required),
            "缺少交付范围",
        )
        require(
            len(set(required)) == len(required) == len(row["交付物"])
            and set(required) == {x["类型"] for x in row["交付物"]},
            "交付清单不完整",
        )
        require(
            all(p.stat().st_size > 0 for p in checklist(base, row["交付物"])),
            "交付物为空",
        )
        require(
            mode == "完整"
            and any(d["类型"] == "影片" and d["sha256"] == h for d in row["交付物"]),
            "交付物缺少本版整片",
        )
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
    require(spec.get("schema_version") == 2, "旧配置仅可回读，按 V2 重新取证")
    mode = spec.get("档位")
    require(mode in ["快速", "标准", "完整"], "缺少有效档位")
    action = spec["动作"]
    require(mode != "快速" or action == "送审", "快速档只限内部诊断")
    require(action not in ("合片", "交付") or mode == "完整", "合片交付须完整档")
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
        total = inspect(rows[0], base, False, mode, spec)
        if mode == "快速":
            return "仅快速诊断完成，美术及未测项不作通过，不得进入正式制作"
        return f"仅本版内审合格 {total}/60，送审前核对进度，不代表批准或获准推进"
    require(action in ["制样", "首章", "下一章", "合片", "交付"], "未知动作")
    draft = spec["创意"]
    require(
        draft["作品ID"].strip()
        and all(
            r["作品ID"] == draft["作品ID"] and r["书籍"] is rows[0]["书籍"]
            for r in rows
        ),
        "记录跨作品或题材不一致",
    )
    decision(draft, "创意", digest(base / draft["文件"]))
    direction(base, spec)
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
        decision(auth, "正式制作", rows[1]["sha256"])
    for row in rows:
        inspect(row, base, row["范围"] != "最难镜", mode, spec)
    return "已核验登记顺序和版本 " + action + "，仍须对照真实消息与锁定分镜"


if __name__ == "__main__":
    try:
        f = Path(sys.argv[1])
        print(check(json.loads(f.read_text(encoding="utf-8")), f.parent))
    except (IndexError, KeyError, TypeError, ValueError, OSError, AttributeError) as e:
        sys.exit("BLOCKED " + str(e))
