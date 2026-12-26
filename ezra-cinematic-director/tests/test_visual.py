"""Original synthetic fixtures only. No sample approvals are written to user projects."""

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

D = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(D / "scripts"))
import gate
from review import digest
from timeline import derive, text_digest
from visual_plan import VISUAL, analyze, load, validate
from visual_review import file_ref, save

START = D / "assets/starter"


def run(*args):
    subprocess.run([str(x) for x in args], check=True, capture_output=True)


class Contract(unittest.TestCase):
    def setUp(self):
        self.v = load(START / "figurative-plan.json")
        self.t = load(START / "timeline.json")

    def test_old_srt_opening_and_layout(self):
        t = self.t
        old = derive(t)
        self.assertIn(b"00:00:05,000 --> 00:00:09,000", old)
        for r in t["lines"]:
            r.pop("layout")
        del t["opening"]["center"], t["opening"]["badge"]
        self.assertEqual(derive(t), old)
        self.assertEqual(derive(load(START / "debug/timeline.json")), b"")
        t["frames"] = 299
        t["shots"] = [{"id": "S", "start": 0, "end": 299}]
        self.assertRaises(ValueError, derive, t)

    def test_title_and_full_reading_interval(self):
        h = text_digest(self.t)
        self.t["opening"]["center"] = 1280
        self.assertEqual(h, text_digest(self.t))
        self.t["opening"]["author"] = "其他署名"
        self.assertNotEqual(h, text_digest(self.t))
        h = text_digest(self.t)
        self.t["lines"][0]["frames"][1] += 1
        self.assertNotEqual(h, text_digest(self.t))

    def test_bad_style(self):
        for bad in [
            {"size": True},
            {"x": -12},
            {"theme": "unknown"},
            {"align": "auto"},
            {"safe": [2, 2, 8, 1]},
            {"typo": 1},
            {"size": float("nan")},
        ]:
            self.t["lines"][0]["layout"] = bad
            self.assertRaises(ValueError, derive, self.t)

    def test_wrong_shot_asset_or_costume(self):
        for group, k, v in [
            ("shots", "id", "missing"),
            ("shots", "costumes", ["W3"]),
            ("shots", "keys", [150]),
            ("assets", "sha256", "0" * 64),
            ("characters", "asset", "ghost"),
        ]:
            art = copy.deepcopy(self.v)
            art[group][0][k] = v
            self.assertRaises(ValueError, validate, art, self.t, START)

    def test_art_transition_config_and_legacy(self):
        validate(self.v, self.t, START)
        for k,v in [("from","SH1"),("to","SH2"),("kind","zoom"),("frames",0),("palette",["#000000"]),("origin",[1.1,0])]:
            p = copy.deepcopy(self.v)
            p["transitions"][0][k] = v
            self.assertRaises(ValueError, validate, p, self.t, START)
        p = copy.deepcopy(self.v)
        p["transitions"][0].update({"from":"SH1","to":"SH2"})
        self.assertRaises(ValueError, validate, p, self.t, START)
        p = copy.deepcopy(self.v)
        p["visualStyle"]["negative"]=[]
        self.assertRaises(ValueError, validate, p, self.t, START)
        self.v.pop("transitions")
        self.v.pop("visualStyle")
        validate(self.v, self.t, START)

    def test_repetition_is_warning(self):
        for i in (1, 2):
            for k in ("main", "cut", "material"):
                self.v["costumes"][i][k] = self.v["costumes"][0][k]
            for k in ("palette", "layers"):
                self.v["scenes"][i][k] = self.v["scenes"][0][k]
        rows, flags, warns = analyze(self.t, self.v, START, 0, 600)
        self.assertEqual(len(warns), 3)
        self.assertFalse(flags)
        self.assertEqual(rows[0]["frames"], [0, 35, 74, 75, 137, 149])
        for i in (1, 2):
            self.v["scenes"][i]["continuity"] = "同一动作的接续机位"
        self.assertFalse(analyze(self.t, self.v, START, 0, 600)[2])

    def test_close_and_empty(self):
        self.v["scenes"][0].update(details=["信件折痕"], exception="特写只见信与手")
        self.v["scenes"][1].update(details=[], exception="空座交代离去")
        self.assertFalse(analyze(self.t, self.v, START, 0, 600)[1])

    def test_collision_and_missing_renderer(self):
        actual = {
            "frame": 0,
            "shot": "SH1",
            "scene": "S1",
            "costumes": ["W1"],
            "people": ["C1"],
            "layers": self.v["scenes"][0]["layers"],
            "regions": {
                "hands": [100, 850, 240, 994],
                "letter": [302, 515, 362, 577],
                "face": [1610, 40, 1800, 130],
            },
            "boxes": [],
        }
        trace = {"schema_version": 2, "start": 0, "frames": [actual]}

        def issues():
            return analyze(self.t, self.v, START, 0, 1, trace)[1]

        self.assertFalse(issues())
        for k in ("face", "hands"):
            actual["boxes"] = [
                {
                    "id": "title",
                    "text": "字",
                    "box": actual["regions"][k],
                    "safe": [0, 0, 1920, 1080],
                }
            ]
            self.assertTrue(any("遮挡 " + k in w["reason"] for w in issues()))
        del actual["regions"]["letter"]
        self.assertTrue(any("缺测" in w["reason"] for w in issues()))

    def test_legacy_cannot_advance(self):
        self.assertRaisesRegex(ValueError, "旧配置", gate.check, {"动作": "送审"}, D)

    def test_approval_bound(self):
        d = {
            "范围": "C01",
            "通过": True,
            "sha256": "a",
            "原话": "确认通过",
            "消息来源": "测试记录一",
        }
        for scope, h in [("C01", "b"), ("C02", "a")]:
            self.assertRaises(ValueError, gate.decision, d, scope, h)
        d["原话"] = "暂不确认"
        self.assertRaises(ValueError, gate.decision, d, "C01", "a")

    def test_denial_and_question(self):
        d = {"范围": "正式制作", "通过": True, "sha256": "a", "消息来源": "测试记录一"}
        for words in [
            "不批准正式制作",
            "样片通过，别开工",
            "可以开工吗？",
            "拒绝授权",
            "确认样片，暂不授权正式制作",
        ]:
            d["原话"] = words
            self.assertRaises(ValueError, gate.decision, d, "正式制作", "a")
        d.update(范围="样片", 原话="确认样片，暂不授权正式制作")
        gate.decision(d, "样片", "a")
        d.update(范围="正式制作", 原话="同意正式制作")
        gate.decision(d, "正式制作", "a")

    def test_bad_zone_without_text(self):
        actual = {
            "frame": 0,
            "shot": "SH1",
            "scene": "S1",
            "costumes": ["W1"],
            "people": ["C1"],
            "layers": self.v["scenes"][0]["layers"],
            "regions": {"face": None},
            "boxes": [],
        }
        trace = {"schema_version": 2, "start": 0, "frames": [actual]}
        self.assertRaisesRegex(
            ValueError, "矩形", analyze, self.t, self.v, START, 0, 1, trace
        )

    def test_semantic_second_line(self):
        t = self.t
        line = t["lines"][0]
        line["second"] = {"start": 21, "full": 36, "text": "后来却停住了"}
        old = derive(t)
        line["second"]["layout"] = {"x": 1700, "y": 1010, "align": "right", "size": 50}
        self.assertEqual(old, derive(t))
        self.assertIn("后来却停住了".encode(), old)


class Gate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        base = cls.base = Path(cls.tmp.name)
        root = cls.root = base / "review"
        t = load(START / "concept-timeline.json")
        t["lines"] = []
        save(base / "timeline.json", t)
        (base / "source.txt").write_text("synthetic-only")
        p = load(START / "concept-plan.json")
        p["assets"] = [
            {
                "id": "concept",
                "file": "source.txt",
                "sha256": digest(base / "source.txt"),
            }
        ]
        save(base / "plan.json", p)
        (base / "frozen.srt").write_bytes(derive(t))
        video = base / "fixture.mp4"
        run(
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "testsrc2=size=320x180:rate=30:duration=4",
            "-c:v",
            "libx264",
            video,
        )
        run(
            sys.executable,
            D / "scripts/review.py",
            video,
            root,
            "--frames",
            120,
            "--size",
            "320x180",
            "--silent",
            "--at",
            1.9,
        )
        m = load(root / "media.json")
        boards = {}
        for i, l in enumerate(["far", "mid", "near", "clean"]):
            file = base / (l + "-59.png")
            run(
                "ffmpeg",
                "-v",
                "error",
                "-i",
                video,
                "-vf",
                f"select=eq(n\\,{i * 19})",
                "-frames:v",
                "1",
                file,
            )
            boards[file.name] = digest(file)
        trace = {
            "schema_version": 2,
            "start": 0,
            "sha256": m["sha256"],
            "sources": {
                "plan": digest(base / "plan.json"),
                "timeline": digest(base / "timeline.json"),
            },
            "boards": boards,
            "frames": [
                {
                    "frame": i,
                    "layerPixels": {"far": 10, "mid": 11, "near": 12},
                    "shot": "Q1",
                    "scene": "S0",
                    "layers": ["grid", "track", "center"],
                    "regions": {},
                    "boxes": [],
                    "costumes": [],
                    "people": [],
                }
                for i in range(120)
            ],
        }
        save(base / "renderer.json", trace)
        run(
            sys.executable,
            D / "scripts/visual_review.py",
            root,
            base / "timeline.json",
            base / "plan.json",
            "--scope",
            "试镜",
            "--trace",
            base / "renderer.json",
        )
        spec = cls.spec = load(D / "assets/decision.json")
        r = spec["记录"][0]
        r.update(
            作品ID="orbit-demo",
            冻结文字sha256=text_digest(t),
            字幕检查="PASS",
            范围="试镜",
            书籍=False,
            声轨约定="静音",
            review="review",
            sha256=m["sha256"],
            报告sha256=digest(root / "media.json"),
            视觉报告sha256=digest(root / "visual-review.json"),
            冻结字幕=file_ref(base / "frozen.srt", root),
            红线=[],
            警告复核=["测试逐项复核"] * len(m["warnings"]),
        )
        for k in r["复核"]:
            r["复核"][k] = "合成测试记录"
        for group in ("评分", "专项"):
            for k in r[group]:
                r[group][k] = [9, "测试证据一号"]
        a = cls.form = load(root / "art-review.json")
        a.update(reviewer="合成评阅测试", audio="SILENT_VERIFIED", playback="PASS")
        a["shots"][0].update(status="PASS", observation="测试图形旋转")
        for k, sc in a["scores"].items():
            sc.update(
                status="PASS",
                score=9,
                frame=0,
                evidence="sample-000000.jpg",
                reason="合成图形可见",
                comparison="合成小图对照",
            )

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        self.d = copy.deepcopy(self.spec)
        self.r = self.d["记录"][0]
        self.a = copy.deepcopy(self.form)

    def check(self):
        path = self.root / "art-review.json"
        path.write_text(json.dumps(self.a))
        self.r["美术实评sha256"] = digest(path)
        return gate.check(self.d, self.base)

    def test_positive(self):
        self.assertIn("内审", self.check())

    def test_quick_unscored(self):
        self.d["档位"] = self.r["档位"] = "快速"
        del self.r["专项"], self.r["评分"]
        self.assertIn("快速", self.check())
        self.d["动作"] = "首章"
        self.assertRaisesRegex(ValueError, "快速", self.check)

    def test_neck_and_empty_scene_rejected(self):
        for k in [VISUAL[0], VISUAL[2]]:
            self.a = copy.deepcopy(self.form)
            self.a["scores"][k].update(status="NEEDS_FIX", reason="接缝可见或空间空薄")
            self.assertRaisesRegex(ValueError, k, self.check)

    def test_no_evidence_and_no_pass(self):
        for k, val in [
            ("playback", "NOT_TESTED"),
            ("red_flags", ["遮挡"]),
            ("shots", []),
            ("audio", "NOT_TESTED"),
            ("scope", "整片"),
            ("sha256", "stale"),
        ]:
            self.a = copy.deepcopy(self.form)
            self.a[k] = val
            self.assertRaises(ValueError, self.check)

    def test_low_mean(self):
        for s in self.a["scores"].values():
            s["score"] = 8
        self.assertRaisesRegex(ValueError, "视觉均分", self.check)

    def test_missing_evidence(self):
        path = self.root / "visual/gray.jpg"
        data = path.read_bytes()
        try:
            path.write_bytes(b"wrong")
            self.assertRaisesRegex(ValueError, "证据", self.check)
        finally:
            path.write_bytes(data)

    def test_swapped_video(self):
        path = self.base / "fixture.mp4"
        data = path.read_bytes()
        try:
            path.write_bytes(data + b"x")
            self.assertRaisesRegex(ValueError, "视频版本", self.check)
        finally:
            path.write_bytes(data)

    def test_reviewer_short_name(self):
        self.a["reviewer"] = "林青"
        self.assertIn("内审", self.check())

    def test_quick_still_blocks_known_issues(self):
        self.d["档位"] = self.r["档位"] = "快速"
        self.a["audio"] = "NEEDS_FIX"
        self.assertRaisesRegex(ValueError, "失败", self.check)

    def test_project_mismatch(self):
        self.r["作品ID"] = "unrelated"
        self.assertRaisesRegex(ValueError, "作品 ID", self.check)

    def test_undecodable_board(self):
        from art_gate import image_file

        f = self.base / "fake.png"
        f.write_bytes(b"not an image")
        self.assertRaisesRegex(ValueError, "解码", image_file, f)

    def test_old_measurements(self):
        from visual_review import measure

        v = load(self.root / "visual-review.json")
        p = self.base / "renderer.json"
        data = load(p)
        for f in data["frames"]:
            del f["layerPixels"]
        old = self.base / "old-trace.json"
        save(old, data)
        v["inputs"]["trace"] = file_ref(old, self.root)
        result = measure(v["inputs"], self.root, load(self.root / "media.json"))
        self.assertEqual(result[2][0]["visibility"], "NOT_TESTED")

    def test_full_sequence_and_real_scope_binding(self):
        # Scope transitions on a synthetic four-second short, never used as a real approval.
        import shutil

        d = self.d
        draft = self.base / "source.txt"

        def decision(scope, h):
            return {
                "范围": scope,
                "通过": True,
                "sha256": h,
                "消息来源": "合成流程测试",
                "原话": "同意正式制作" if scope == "正式制作" else "确认通过",
            }

        d["创意"] = {
            **decision("创意", digest(draft)),
            "作品ID": "orbit-demo",
            "文件": draft.name,
        }
        d["美术方向"].update(
            状态="PASS",
            创意sha256=digest(draft),
            环境=[
                file_ref(self.base / f"{l}-59.png", self.base)
                for l in ("far", "mid", "near")
            ],
            方向单=file_ref(draft, self.base),
            有人物=False,
            无人依据="无角色的测试图形",
        )
        d["约定交付物"] = ["影片", "说明"]
        d["记录"] = []
        for scope, action in [
            ("最难镜", "制样"),
            ("样片", "首章"),
            ("C01", "合片"),
            ("整片", "交付"),
        ]:
            root = self.base / scope
            shutil.copytree(self.root, root)
            v = load(root / "visual-review.json")
            v["scope"] = scope
            (root / "visual-review.json").write_text(json.dumps(v))
            a = copy.deepcopy(self.a)
            a.update(scope=scope, review_sha256=digest(root / "visual-review.json"))
            (root / "art-review.json").write_text(json.dumps(a))
            r = copy.deepcopy(self.r)
            r.update(
                范围=scope,
                review=scope,
                视觉报告sha256=a["review_sha256"],
                美术实评sha256=digest(root / "art-review.json"),
                短片依据="四秒合成短片",
                用户确认=decision(scope, r["sha256"]),
            )
            if scope in ("样片","整片"):
                folder=root/"garden"
                run(sys.executable,D.parent/"motion-showreel/scripts/cinema_review.py",self.base/"fixture.mp4",
                    self.base/"timeline.json",folder,"--audio","none","--size","320x180")
                review=load(folder/"review.json")
                review.update(reviewer="fixture",normal_speed="合成测试记录",small_screen="小屏测试记录",preview_export="版本测试记录")
                for item in review["shots"]:
                    item.update(story="合成测试信息",art="合成测试画面",motion_cut="合成测试接缝",status="PASS")
                (folder/"review.json").write_text(json.dumps(review))
                r["Garden复核sha256"]=digest(folder/"review.json")
            d["记录"].append(r)
            if scope == "样片":
                d["正式制作授权"] = decision("正式制作", r["sha256"])
            if action in ("合片", "交付"):
                d["档位"] = "完整"
            if scope == "整片":
                r["档位"] = "完整"
                r["交付物"] = [
                    {"类型": "影片", **file_ref(self.base / "fixture.mp4", self.base)},
                    {"类型": "说明", **file_ref(draft, self.base)},
                ]
            d["动作"] = action
            self.assertIn(action, gate.check(d, self.base))
        r["交付物"].pop()
        self.assertRaisesRegex(ValueError, "交付清单", gate.check, d, self.base)
        d["记录"][2]["用户确认"]["通过"] = False
        self.assertRaisesRegex(ValueError, "未确认", gate.check, d, self.base)
        del d["记录"][2]
        self.assertRaisesRegex(ValueError, "顺序错误", gate.check, d, self.base)

    def test_changed_source(self):
        path = self.base / "source.txt"
        old = path.read_bytes()
        try:
            path.write_bytes(b"new")
            self.assertRaisesRegex(ValueError, "源资产", self.check)
        finally:
            path.write_bytes(old)


if __name__ == "__main__":
    unittest.main()
