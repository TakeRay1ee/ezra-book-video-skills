# Ezra 代码影片 · 取证与交付

仅适用 Ezra 联动。普通 Garden 项目保持原用法。先看 [导演的画面与分镜标准](../../ezra-cinematic-director/references/24-文案分镜与画面实审.md)。书籍用导演的题名时间轴。神话微恐怖使用自己的节奏，opening 留空，不设固定秒数。先锁原稿与 UI，按需读 craft.md 和对应画派。无口播，不使用生图，别让通用问答覆盖已有项目决定。

美术先读导演 24 的现代艺术方向，按需用 [frontend-design](https://github.com/anthropics/skills/tree/main/skills/frontend-design) 评估字体、色块和空间。不要把工具栏、网页按钮、设计文档编号或通用片头模板放进影片。纯环境和主体缺席是允许的叙事手法。

## 接口

页面提供确定性的 window.render(t)、window.DUR、window.READY，字体和素材就绪才允许截图。时间取全局秒，禁止依赖随机帧顺序、真实时钟或播放过的状态。render=1 时只保留作品画面，控件、遮罩和时间尺不入片。文字用离散帧时间。以真实接口为准，缺少接口可用原生工程导出后走视频检测。导演的分层取证仍使用支持 inspectFrame 的渲染器，不能把 Garden 的截图当作分层证明。

## 实操

以下从作品工程目录运行。G 指向正本 scripts，R 指向本版已完成基础技术审查的目录，V 为实际视频。输出使用新目录，不覆盖旧证据。

```sh
G="$HOME/.cc-switch/skills/motion-showreel/scripts"
R=review-v1
V=final.mp4
node "$G/render.mjs" preview.html --size 1920x1080 --text-check --every 0.1 --out "$R/text"
python3 -B "$G/cinema_review.py" "$V" timeline.json "$R/garden" --audio required --web preview.html
```

无声测试传 --audio none。实际分辨率不同传 --size 宽x高。取段传 --start 全局起帧 --frames 帧数，默认整片。主轴含整数 fps、frames、shots（id、start、end，左闭右开），每镜可加 keys 数组填入实际动作转折帧。网页必须使用同一全局时间。非网页项目省略 --web，另附源工程相同帧的对照并说明路径。书籍用 opening 对象，神话用 null。原工程时间轴不同则从真实主轴派生同帧号的审片清单，不得反向改变字序或时长。

工具运行 Garden inspect qa，解码核帧，出原幅、320 宽、切点附近与题名关键帧。有网页时另做确定性检查及同秒并排图，左网页，右成片。报告 garden.log，按 manifest.json 的 index 顺序定位图。WebGL 纹理、图内文字、被遮挡文字均需实看。--text-check 不保证题名时序、画风、动作或授权正确。

逐镜看片后填写 garden/review.json。reviewer 写实际评阅者，normal_speed 写正常速度观察，small_screen 写缩图结论，preview_export 写预览对照与差异。每镜按帧号写 story（何时看懂）、art（主形、光材质、文字）、motion_cut（接触、切点和延续）及 PASS 或 NEEDS_FIX。留下待审项会阻止放行。报告仅供内部判断，不能代替用户确认。

```sh
python3 -B "$G/cinema_review.py" "$V" timeline.json "$R/garden" --check --web preview.html
shasum -a 256 "$R/garden/review.json"
```

开幕、样片、整片的验收记录填 Garden复核sha256。神话还填 主轴（相对决策文件的 timeline.json 路径）。导演从视觉报告读取同版主轴。正文中间章节留用原分层审片与切点检查。改片新建目录重测，不复制通过状态。若技术检查失败先看日志，不得改分绕过。

实践来源为 [HyperFrames 的动态检查和快照](https://github.com/heygen-com/hyperframes/blob/main/skills/hyperframes-cli/references/lint-validate-inspect.md) 与 [Remotion 官方技能](https://github.com/remotion-dev/skills/blob/main/skills/remotion-best-practices/SKILL.md)。借用按场景及切点取证、预览对照的工作方法，运行仍用本机 Garden 和 FFmpeg。
