# Ezra 导演 · 程序化影像制作

本仓只负责把确认稿拍出来。立项、选题、研究、屏幕文案、分场剧本、文字分镜和改稿已迁到 [Ezra 编剧 · Muse](https://github.com/TakeRay1ee/ezra-screenwriting)。原仓库地址保留，旧版本可从 Git 历史取回。

## 原来的用法

只给书名或选题，入口识别为文案任务，转到编剧技能。已给 Muse 确认稿或旧项目时，直接做镜头、画面和验工。两个环境分开时传一份 [Markdown 或 JSON 交接件](ezra-cinematic-director/references/交接协议.md)。路径解析器不会控制 Muse 或发送资料。确认不等于发布授权。

## 安装与使用

保持三个目录同级。已安装完整 Garden 时，保留其原功能和依赖，仅合入这里的 cinema_review.py 及 references/ezra-cinema.md，并让 Ezra 任务按导演入口路由。没有完整 Garden 时使用所附运行子集。

- [导演](ezra-cinematic-director/SKILL.md)负责技术镜头、美术、摄影、排字、动作、样片、逐章渲染、验收和交付。书籍第 9 和 10 秒全屏题名，11 秒归至右上。允许无人物、现代艺术、纯环境等[画风](ezra-cinematic-director/references/25-画风选用与动态试色.md)。
- [神话导演](ezra-mythology-horror/SKILL.md)负责神话微恐怖的制作，自由开场。文案与标题批准由上游记录，风格帧由导演送审。
- [Garden 工具](motion-showreel/references/ezra-cinema.md)提供网页渲染、技术核验和逐镜取证。技术通过不能代替实际看片，默认待审。程序化绘制、无口播、禁用 AI 生图。

## 快速验证

需要 Python 3.11+、Node.js 20+、npm、FFmpeg 和 FFprobe。安装依赖和 Chromium 仅在本机需要时执行。

```sh
(cd motion-showreel/scripts && npm ci && npx playwright install chromium)
python3 -B -m unittest discover -s ezra-cinematic-director/tests
python3 -B ezra-cinematic-director/scripts/handoff.py ezra-cinematic-director/assets/handoff.example.json
(cd ezra-cinematic-director/assets/starter && npm ci && node build.mjs)
node motion-showreel/scripts/render.mjs ezra-cinematic-director/assets/starter/preview.html --size 1920x1080 --determinism
```

要单独运行视觉核心测试，先在 ezra-cinematic-director/assets/ink-wash 运行 npm ci，再从仓库根执行 node ezra-cinematic-director/tests/test_visual_core.mjs。完整步骤见[工程说明](ezra-cinematic-director/references/17-工程与校验.md)。

## 来源

附带 [Garden motion-showreel](https://github.com/ConardLi/garden-skills/tree/main/skills/motion-showreel) 的渲染、技术检查和相关参考子集，保留 [MIT 许可](motion-showreel/LICENSE)。本项目增加逐镜审查、样片与成片版本核对以及内容交接检查。未包含用户工程、私人研究库、素材库或真实批准记录。
