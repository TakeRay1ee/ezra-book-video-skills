# Ezra 书籍解释视频 Skills

两个自制 skill，配合制作无口播的文学/书籍解释视频（屏幕文字即解说，程序化绘制，禁用 AI 生图，成片直接交付 MP4）。

## 两个 skill

- **ezra-content-research**（研究）：选题研究、原著事实核对、证据卡（两证一反/替代解释/责任边界）、读者样本（豆瓣双层采样）、视觉证据交接（建筑/服饰发型/物件/光源色温，标注原著明文/同期实物/合理推断）。
- **ezra-cinematic-director**（导演）：审题（短题/简介/封面/三种拍法）、无五官人物设计、钢笔水彩与电影光影、逐场服装和分层构图、画面丰富度与动作密度、字幕与动态排版（禁黑底框、重点变色）、质量验收量化闸门、逐章制作与 MP4 交付。

## 人物与画风定稿

![窗前来信定稿](ezra-cinematic-director/assets/ink-wash/reference.jpg)

后续书籍解说沿用《窗前来信》比例修订版。人物不画五官，动作依靠头颈、肩线、手势与物件交代。钢笔线条取自 06，水彩肌理取自 01，电影光影取自 10。详见[人物视觉圣经](ezra-cinematic-director/references/19-人物视觉圣经.md)及[原尺寸定稿](ezra-cinematic-director/assets/ink-wash/approved.png)。

### 复现定稿

用 Node.js 和 npm 在示例目录安装锁定的依赖。测试会比较重绘帧和定稿，检查动作变化与重复渲染的一致性。静帧生成在 preview.png。最后一行可选，需要 FFmpeg，输出 5 秒无字静音预览。

```sh
cd ezra-cinematic-director/assets/ink-wash
npm ci
npm test
npm run preview
node render.mjs --film | ffmpeg -f rawvideo -pix_fmt rgba -s 1920x1080 -r 30 -i - -an -c:v libx264 -pix_fmt yuv420p -movflags faststart preview.mp4
```

## 流程（0–10）

0 用户原话（只给书名/选题即可）→ 1 研究单 → 2 证据卡 → 3 读者样本 → 4 审题单（用户选拍法）→ 5 审题复核 → 6 选题卡与时长决策 → 7 屏幕文案（先确认全文，不先排时间码）→ 8 人话改稿（输出 diff）→ 9 形式+语义双检查冻结 → 10 分镜、样片确认、逐章制作、导出 MP4。

硬规则：开幕十秒绝对（0–5 秒动作交代关系，约 5 秒中心短句，6.8–7.3 秒大书名，10 秒正文首句）；总时长 3–7 分钟，默认 4–5 分钟；简洁的是造型语言，不是画面内容。

链路与冲突仲裁见 `ezra-cinematic-director/references/18-书籍解释视频工作流.md`。
