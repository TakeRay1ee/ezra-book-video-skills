"""Evidence verification for gate.py. No inferred approval or perceptual scoring."""

import subprocess
from pathlib import Path

from review import digest
from timeline import derive, need, text_digest
from visual_plan import VISUAL, load
from visual_review import measure, verify


def checklist(root, items):
    need(type(items) is list and items, "证据清单为空")
    return [verify(root, it) for it in items]


def image_file(path):
    # Require actual decodable pixels, not just plausible extensions.
    result = subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-i",
            str(path),
            "-frames:v",
            "1",
            "-vf",
            "scale=1:1",
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
            "-",
        ],
        check=False,
        capture_output=True,
    )
    need(
        path.suffix.lower() in {".png", ".webp", ".jpg", ".jpeg"}
        and not result.returncode
        and len(result.stdout) == 3,
        "图像证据无法解码 " + path.name,
    )


def direction(base, spec):
    a = spec["美术方向"]
    need(
        a["状态"] == "PASS" and a["创意sha256"] == spec["创意"]["sha256"],
        "A 方向未复核或未绑定本版创意",
    )
    files = checklist(base, a["环境"])
    need(
        len({digest(p) for p in files}) == len(files)
        and all(p.suffix.lower() in {".jpg", ".png", ".webp", ".jpeg"} for p in files),
        "无字环境证据重复或格式无效",
    )
    need(len(files) >= 3 or len(a["不足三场依据"].strip()) >= 6, "缺少不同环境的无字板")
    for file in files:
        image_file(file)
    need(verify(base, a["方向单"]).stat().st_size > 0, "空方向单")
    if a["有人物"] is True:
        image_file(verify(base, a["身份板"]))
        need(verify(base, a["衣装矩阵"]).stat().st_size > 0, "空衣装矩阵")
    else:
        need(a["有人物"] is False and len(a["无人依据"].strip()) >= 6, "缺少人物依据")


def check_art(root, row, m, mode, note):
    scope = row["范围"]
    report = root / "visual-review.json"
    need(digest(report) == row["视觉报告sha256"], "视觉报告已变化")
    v = load(report)
    need(
        v["schema_version"] == 2
        and v["scope"] == scope
        and v["sha256"] == m["sha256"]
        and v["media_sha256"] == row["报告sha256"],
        "视觉报告与技术版本或范围不一致",
    )
    t, start, rows, flags, warnings, boards = measure(v["inputs"], root, m)
    need(
        load(verify(root, v["inputs"]["plan"]))["project_id"] == row["作品ID"],
        "作品 ID 与视觉计划不一致",
    )
    need(all(isinstance(r.get("visibility"), dict) for r in rows), "图层可见性未测")
    need(
        rows == v["coverage"]
        and v["flags"] == flags == []
        and v["measurements"] == "PASS",
        "视觉硬缺陷、漏镜或未测",
    )
    need(boards == v["boards"], "分层证据变化")
    need(v["warnings"][: len(warnings)] == warnings, "计划预警缺失")
    for r in rows:
        for l in ["clean", "far", "mid", "near"] + (["people"] if r["people"] else []):
            need(f"{l}-{r['mid']}.png" in boards, "缺少真实分层证据 " + l)
    ids = sorted({k for r in rows for k in r["frames"]})
    ev = v["evidence"]
    need(
        [(x["frame"], x["file"]) for x in v["samples"]]
        == [(f, f"sample-{i:06d}.jpg") for i, f in enumerate(ids)],
        "采样遗漏或错位",
    )
    required = {x["file"] for x in v["samples"]} | {
        "visual-contact.jpg",
        "mobile-320.jpg",
        "gray.jpg",
        "clean.jpg",
    }
    need(required <= ev.keys(), "缺少视觉证据")
    for k, h in ev.items():
        need(
            Path(k).name == k and digest(root / "visual" / k) == h,
            "视觉证据不匹配 " + k,
        )
    need(
        row["档位"] in (["标准", "完整"] if scope != "整片" else ["完整"]),
        "快速记录不能升级或整片未用完整档",
    )
    need(mode == "完整" or row["档位"] == "标准", "档位不一致")
    need(
        verify(root, row["冻结字幕"]).read_bytes() == derive(t),
        "冻结字幕与时间轴不一致",
    )
    need(row["冻结文字sha256"] == text_digest(t), "冻结文字、署名或阅读时序不一致")
    if scope == "开幕" or (row["书籍"] and scope in ("样片", "整片", "C01")):
        need(
            t.get("opening") and start == 0 and m["frames"] > 11 * m["fps"],
            "书籍开幕缺失",
        )
        if scope != "开幕" or t["frames"] > 11 * t["fps"] + 1:
            need(
                any(x["frames"][0] == 11 * m["fps"] for x in t["lines"]),
                "第11秒缺正文首句",
            )
    if scope == "整片":
        need(start == 0 and m["frames"] == t["frames"], "整片未覆盖完整时间轴")
    if scope == "最难镜":
        need(
            3 * m["fps"] <= m["frames"] <= 5 * m["fps"] and len(ids) >= 3,
            "最难镜需 3–5 秒动作与三姿态",
        )
    if scope == "样片":
        need(
            15 * m["fps"] <= m["frames"] <= 30 * m["fps"]
            or (m["frames"] < 15 * m["fps"] and note(row.get("短片依据"))),
            "样片时长或短片依据不符",
        )
    art = root / "art-review.json"
    need(digest(art) == row["美术实评sha256"], "美术实评已变化")
    a = load(art)
    need(
        a["schema_version"] == 2
        and a["review_sha256"] == row["视觉报告sha256"]
        and a["sha256"] == m["sha256"]
        and a["scope"] == scope,
        "实评版本或范围不符",
    )
    need(
        a["red_flags"] == []
        and isinstance(a["reviewer"], str)
        and a["reviewer"].strip()
        and a["reviewer"] not in ("未测", "待填", "NOT_TESTED")
        and a["playback"] == "PASS",
        "红线、评阅人或正常速度实看缺失",
    )
    need(a["audio"] == ("SILENT_VERIFIED" if m["silent"] else "PASS"), "声轨未经验证")
    need(
        type(a["warnings"]) is list
        and len(a["warnings"]) == len(v["warnings"])
        and all(note(w) for w in a["warnings"]),
        "视觉预警未复核",
    )
    need([s["id"] for s in a["shots"]] == [r["id"] for r in rows], "实评漏镜")
    for shot, r in zip(a["shots"], rows):
        need(
            shot["status"] == "PASS"
            and shot["frame"] in r["frames"]
            and note(shot["observation"]),
            "镜头未通过 " + r["id"],
        )
    need(set(a["scores"]) == set(VISUAL), "视觉专项缺失")
    scores = []
    actor = any(r["people"] for r in rows)
    if actor:
        need(row.get("有人物", True) is True, "有人物镜头不可免身份测试")
    for k, sc in a["scores"].items():
        need(note(sc["reason"]), k + " 缺少实评依据")
        if sc["status"] == "NOT_APPLICABLE":
            need(
                sc["score"] is None
                and (
                    (not actor and k in VISUAL[:2])
                    or (k == VISUAL[-1] and not t["lines"] and not t.get("opening"))
                ),
                k + " 不得豁免",
            )
            continue
        need(
            sc["status"] == "PASS"
            and type(sc["score"]) is int
            and 8 <= sc["score"] <= 10,
            k + " 低分、待修或未测",
        )
        f = sc["frame"]
        need(
            type(f) is int
            and f in ids
            and sc["evidence"] == f"sample-{ids.index(f):06d}.jpg",
            k + " 证据帧不匹配",
        )
        if sc["score"] >= 9:
            need(note(sc.get("comparison")), k + " 缺参考和小屏对照")
        if sc["score"] == 10:
            need(
                note(sc.get("independent")) and sc["independent"] != a["reviewer"],
                k + " 缺独立复核",
            )
        scores.append(sc["score"])
    need(scores and sum(scores) * 2 >= 17 * len(scores), "视觉均分低于 8.5")
    return actor
