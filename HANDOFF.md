# 交接文档 · 涂地大作战（paint-battle）

> 最后更新：2026-12-14（加白板要求测试 `tests/whiteboard_test.py`） · 当前版本：v5（commit `76f33e2` 之后） · 状态：维护中
> 给接手这个项目的人或 AI 助手：先读完这一页，再改代码。
> **怎么干活**（worktree、派 subagent、方案评审台、PR 流程、验收）以 [CLAUDE.md](CLAUDE.md) 为准，自 prompt #22 起严格执行。

- 仓库：https://github.com/blanchexxxxx/paint-battle （公开，main 分支）
- 在线版：https://blanchexxxxx.github.io/paint-battle/ （GitHub Pages，从 main 根目录发布，推送后约 1 分钟更新）
- 用途：大学 zemi（ゼミ）展示用的本地对战网页小游戏，2～4 人同屏，可加电脑对手

---

## 1. 必须遵守的要求（来自项目主人，一直有效）

1. **所有美术素材都必须是开源的，不能自己画**：角色、背景、地板、墙、道具图标都要找开源素材。用代码画纯色方块、线条当贴图会被否决（第 15 条 prompt 明确说“贴图丑，不允许自己画”）。风格要**清新治愈、饱和度低**。阴影、高光、进度条这类界面效果可以用代码画。
2. **署名**：Kenney 的素材是 CC0；Twemoji 图标是 **CC BY 4.0，必须署名**。游戏页面右下角有署名（`build.py` 里的 `CREDIT`），`assets_final/CREDITS.md` 列出每个文件的来源。加新素材时两处都要更新。
3. **Prompt 记录**：项目主人发的**每一条** prompt 都要追加到本机的 `文档\zemi_prompts\prompt记录.txt`，写上编号和发出时间。这个文件**只存本地，绝对不能提交到仓库**（`.gitignore` 已忽略 `*.txt`）。目前记到 #17。换电脑或换平台时请让项目主人把这个文件带过去，然后从 #18 继续记。
4. **交付前自己测试**：每次改完都要跑测试（见第 4 节）。要做到全部通过并截图确认画面，才能交给项目主人。
5. **界面少用文字**：能用图标或一个词表达的，就不要写句子（第 15 条 prompt）。
6. **尺寸以角色为基准**：地砖、道具、墙的大小都按角色模型换算（见第 3 节“尺寸”）。
7. 和项目主人交流用**简体中文**。游戏和 README 都是中、日、英三语，改文字时三种语言要一起改。

## 2. 目录结构

```
index.html            ← 构建产物：单文件游戏（所有图片已内嵌），双击即可玩。不要手改
src/game.html         ← 唯一的源代码（HTML + JS，约 2300 行，不依赖任何库）
build.py              ← 把 assets_final/ 里的图片转成 base64，替换 src/game.html 里的 @@ASSETS 标记，输出 index.html
assets_final/         ← 游戏实际使用的图片（已处理好）＋ CREDITS.md（每个文件的来源和许可）
assets_src/           ← 早期下载的原始素材包（已被 .gitignore 忽略，不在仓库里）
tools/                ← 素材生成脚本（把 3D 模型渲染成图片）和 README 截图脚本
tests/                ← 自动测试（Playwright）
docs/                 ← README 用的截图
README.md / README.ja.md / README.en.md   ← 三语说明，顶部有切换按钮
```

**工作流程**：改 `src/game.html`（或改 `assets_final/` 里的图片）→ `python build.py` → 跑测试 → 提交 `src/game.html` 和 `index.html`（两个都要提交，线上版用的是 `index.html`）。

## 3. 代码要点（src/game.html）

文件里按 `// ------ 名称` 分段，顺序是：素材内嵌区 → 常量与调色板 → i18n（三语文本表 `T`）→ 设置（localStorage）→ canvas → 图片 → 音频（Web Audio 程序生成的音效和音乐）→ 棋盘/关卡 → 状态 → 键盘 → 鼠标 → 涂色规则 → 特效 → 道具 → 角色技能 → update → 电脑 AI → 绘制辅助 → 各个画面 → 棋盘绘制 → 主循环 → 测试接口 `window.PB`。

- **画布**：逻辑尺寸 832×700，棋盘区域 `AREA` 为 800×600。每个关卡的格子大小 `CELL` 都按这个区域自动适配。
- **半格模型**：每个格子沿“\”对角线分成两半，`half[2i]` 是右上三角，`half[2i+1]` 是左下三角。`counts[]` 以半格为单位计数。`VOID = 255` 表示不能走的格子（水或墙），`INK = 9` 是灰色墨渍。
- **圈地**：从棋盘边缘和 VOID 格出发做 flood fill；只有和本人**新涂的格子**（`newCells`）相邻、且被封闭的区域才会归他。这样可以避免反复吞掉对手在旧圈里涂的颜色（第 6 条 prompt 修过的 bug）。
- **特殊格子**：
  - `lockTile` / `locked`：锁定格，第一个涂到的人永久拥有。
  - `hard` / `hardBy` / `hardHits`：木地板，要涂两遍；以 2×2 格的整块出现。
  - `lines`：奖励线。
  - `spawnInk`：每 11 秒在随机位置泼一片灰色墨渍。
- **墙**：`wall[]` 取值 0 表示无墙，1 是矮墙，2 是高墙。墙格同时也是 VOID，所以移动和圈地的逻辑把它和水一样处理。墙的类型在 `buildStage` 末尾按连通块分配：石阵是矮墙和高墙交替，长廊全是高墙，随机关卡三种都可能出现。高墙会挡住兔兔的跳跃。
- **关卡**：`STAGE_KEYS` 共 7 个：random（内部叫 wild）、meadow、lake、cross、stones、mini、corridor。生成后会先填掉 1 格宽的缝，再只保留最大的连通区域。
- **角色**：
  - `CHARS` 共 8 个：pig、elephant、rabbit、chick、penguin、panda、cat、bear。
  - `CHAR_COLOR` 记录每个角色的专属颜色，`ABIL_CD` 记录技能冷却（6～10 秒）。
  - 技能在 `useSkill(p)` 里实现，形状常量是 `CIRCLE21`、`FLOWER`、`TETRO`。
  - 选角界面的技能示意图在 `SHAPES` 里，改技能形状时要同步修改。
- **电脑 AI**：`aiPlan` / `aiInput`，三档难度见 `AI_LV`。转向是渐变的，路线是不规则的圈，故意做得不像机器人（第 7 条 prompt）。
- **绘制（2.5D，视角固定）**：
  - 静态地板先画到一张离屏画布上缓存（`floorLayer`），已涂的格子从小图集里贴（`tileAtlas`）。
  - 墙、道具、星星、蛋和角色按 y 坐标从后往前排序后绘制（`drawEntities`）。被墙挡住的角色会半透明地再画一次。
  - 地板完全涂满、4 名玩家时，一帧约 5 ms。
- **尺寸**：`PR` 是角色半径（约 0.75 × CELL）。
  - 角色图高 `PR*3.9`；一块地砖 = 2×2 格。
  - 矮墙抬高 `PR*0.95`（1 层砖），高墙抬高 `PR*2.7`（3 层砖）。
  - 道具 `PR*1.6`，锁和星星约 `PR*1.2～1.5`。
- **测试接口**：`window.PB` 可以读写几乎所有状态。
  - `PB.step(n)`：快进 n 帧，并且不依赖真实帧率。
  - `PB.ui(name)`：返回某个界面按钮的中心坐标，例如 `count:4`、`stage:lake`、`pick:panda`、`card:1`、`ready:0`、`arrow:0:1`。测试靠它点按钮，所以改界面布局时不用改测试里的坐标。

## 4. 测试

环境：Python 3.12，`pip install playwright pillow`，本机装有 Chrome（或 Edge）。

```
python build.py
python tests/e2e_test.py out - chrome                 # 75 项功能测试，约 2 分钟（换成 msedge 就测 Edge）
python tests/e2e_test.py out https://blanchexxxxx.github.io/paint-battle/ chrome   # 测线上版
python tests/whiteboard_test.py out - chrome          # 白板 11 条要求 + counts 不变量，163 项 + 4 项 KNOWN-FAIL，约 2 分钟
python tests/matchup_test.py out                     # 8 个角色两两对战 + 4 人局，344 项，约 10 分钟
python tests/perf_test.py                            # 每帧耗时，会打开一个浏览器窗口
python tools/docs_screenshots.py                     # 重新生成 README 截图（之后用 PIL 量化到 256 色压缩体积）
```

v5 最后一次测试结果：功能测试 75/75（Chrome、Edge、线上版）；对战测试 344/344。

**白板测试 `whiteboard_test.py`**（2026-12-14 加入）：每条白板要求（道具、灰色墨渍、第 3/4 个电脑、速度道具、随机尺寸、关卡、奖励线、锁定格、角色技能、木地板、半格）各有若干行为断言，外加全局不变量：`counts` 各项之和 = 半格总数、且与 `half` 数组实际统计一致、锁定格的颜色永远等于锁定者。不变量在每节之后查一次，并在两局 4 个 CPU 打满 60 秒的对局里**每一帧**都查。
- 输出：每项 `PASS` / `FAIL` / `KNOWN-FAIL`，最后一行 `N/M passed, K KNOWN-FAIL`；有 FAIL 时退出码为 1。`KNOWN-FAIL` 是已确认、还没修的 bug（编号 B1～B4，见第 7 节），修好后该项会打印 `PASS ... [Bx no longer reproduces]`，届时把 `bug="Bx"` 标记删掉。
- 当前结果：163/163 passed，4 KNOWN-FAIL（Chrome）。
- 不断言墙、岩石、水面的外观和石阵/随机关卡的墙布局（那部分在重做），只断言尺寸、连通性和出生点。
- **踩坑**：
  - 测试一加载页面就把 `window.requestAnimationFrame` 换成空函数，真实时间的主循环停掉，游戏只随 `PB.step()` 前进。否则两次 `evaluate` 之间主循环会自己跑，墨渍、道具在随机时刻出现，测试会偶发失败。
  - 游戏里已经有全局 `const T`（三语文本表），测试往页面里注入的辅助对象如果叫 `window.T` 会被它遮住，所以叫 `window.WB`。
  - 倒计时要逐帧 `PB.step(1)` 走到 `state === "play"` 那一帧为止，用固定帧数会多走几帧，墨渍（开局第 3 秒）和道具（第 8 秒）的时间点就对不上。
  - 让 CPU 自由跑一段之后再测道具效果，要先把所有人的 `frozenT` / `slowT` 清零：CPU 途中可能捡到冰冻或减速道具，把人类玩家也冻住（曾因此偶发失败）。
  - 往木地板格上 `paintCell` 不带 `hit` 会被拒绝。测试里“把某格锁给某人”的辅助函数要先清掉该格的 `hard`，否则随机木地板落在那里时会静默失败。

## 5. 美术素材与再生成方法

| 用途 | 来源 | 许可 |
|---|---|---|
| 角色（`hero_*` 全身像，`sp_*_f/_b` 棋盘上的小人） | Kenney **Cube Pets**：https://kenney.nl/assets/cube-pets | CC0 |
| 地板、棋盘侧面、木地板、砖墙、锁、星星（`floor_*`、`wall_*`、`tile_*`） | Kenney **Platformer Kit**：https://kenney.nl/assets/platformer-kit | CC0 |
| 背景、云、树 | Kenney **Background Elements Redux**（OpenGameArt） | CC0 |
| 道具图标 `icon_*`、技能图标 `ab_*` | **Twemoji**：https://github.com/jdecked/twemoji | CC BY 4.0（需署名） |

3D 模型是用 three.js 在无头 Chrome 里渲染成 PNG 的（运行时需要联网，从 jsdelivr 加载 three.js）：

```
python tools/render_models.py "<Cube Pets>/Models/GLB format" renders pig elephant bunny chick penguin panda cat polar
python tools/make_character_art.py renders assets_final
python tools/render_props.py "<Platformer Kit>/Models/GLB format" props
python tools/make_props.py props assets_final
python build.py
```

素材包要先到上面的 Kenney 页面点 Download 下载并解压（免费，下载时会询问是否捐赠，可以跳过）。处理步骤：降低饱和度（约 ×0.5～0.84）、提亮、加描边、缩放。CREDITS.md 里有每个文件的详细说明。

## 6. 工作记录（prompt → 版本）

| 时间 | Prompt | 做了什么 | Commit |
|---|---|---|---|
| 11-30 12:22 | #1 | 第一版：双人涂地、道具、碰撞、音效、开源素材，建仓库 | `04b8c14`～`ac0d392` |
| 11-30 12:35 | #2 | 开启 GitHub Pages | `96695a2` |
| 11-30 12:40～12:50 | #3、#4 | 主菜单、设置（三个音量 + 三语）、三语 README；角色/颜色/名字选择、圈地规则、最后 10 秒的紧张感、人机对战（三档难度）、换成开源道具图标 | `b20ae13`、`83625e0` |
| 11-30 15:02 | #5 | 问音乐是不是自己做的：是 Web Audio 程序生成的，主人说先不管 | — |
| 11-30 15:07～15:08 | #6、#7 | 修复“在别人新圈好的区域里涂不了色”；电脑走位改得像真人 | `27cdad8` |
| 12-03 10:00～10:37 | #8～#11 | 白板反馈全部实现：8 个角色各有专属颜色和技能（俄罗斯方块、半格斜切等）、2～4 人、7 个关卡、锁定格/硬地块/奖励线/墨渍、新道具；测试所有角色组合 | `32209c8` |
| 12-03 10:41～10:43 | #12、#13 | 问能否把仓库挂到 GitHub 组织 Hanakawalab-AIdev 下面；主人不想转移仓库，问有没有别的办法（只回答了问题，没改代码） | — |
| 12-04 23:44 | #14 | 2.5D 立体画面、3D 渲染的全身角色（独角鲸、猫头鹰、小熊换成小象、小猫、白熊，因为 Cube Pets 里没有这三种） | `0ce313f` |
| 12-05 00:29 | #15 | 选角界面按派对游戏重做、去掉大段文字；地板、木地板、砖墙改用开源贴图；矮墙和高墙；尺寸以角色为基准 | `76f33e2` |
| 12-07 15:08～15:10 | #16、#17 | 问仓库地址；写这份交接文档，把测试脚本移进仓库 | `5295e48` |
| 12-07 15:25～15:31 | #18、#19 | 换平台后读交接文档；自查墙体：砖贴图是开源的，但墙的形状是代码随机画的圆、墙顶贴图几乎没细节、水面是代码画的（只汇报，没改） | — |
| 12-14 12:19～12:26 | #20～#22 | 批准按开源模型重做墙和水；追加白板全部要求并自测；引入 [CLAUDE.md](CLAUDE.md) 工作流 | 进行中 |

## 7. 未决事项和已知问题

- **还没得到主人确认的决定**：
  - 角色换成小象、小猫、白熊；
  - “高墙挡住兔兔跳跃”这条规则；
  - 道具图标仍然是 Twemoji 的平面图标（主人在 #15 只要求换地板和墙的贴图）。
- **高墙会挡住后面 2～3 排格子**：站在墙后的角色会半透明透出来，道具和锁定格也不会刷在被挡住的位置；但被挡住的颜料看不到。
- **背景音乐**：目前是程序生成的。主人在 #5 说先不管；如果以后要换，必须用开源音乐并署名。
- **平衡**（v5 对战测试，每个角色打 14 局的胜场）：猪 7、象 6、兔 7、鸡 7、企鹅 7、熊猫 8、猫 7、白熊 7，基本均衡。数据来自电脑对电脑，带随机性。
- **测试波动**：`e2e_test.py` 偶尔会因为随机墨渍落在测试区域而失败一项，已改成更稳的写法；如果仍偶发，重跑一次即可判断。
- **木地板（要涂两遍）的已知 bug**，`whiteboard_test.py` 里标成 KNOWN-FAIL，修法在评审中、等主人拍板：
  - B1：熊猫技能的十字 5 格用 `force: true` 再涂一次，放一次技能就能涂上木地板并锁定（`useSkill` 的 panda 分支）。
  - B2：木地板被圈地、奖励带、熊猫技能这些 `force` 涂法换了主人后，对手之前涂的那一遍没清零，对手再进一次就能抢到（`paintCell` 只在 hit 分支里清 `hardHits`）。
  - B3：盖章类效果（炸弹、小猪、白熊、熊猫等）中间的木地板被章的颜色四面围住，同一帧的圈地用 `force` 直接占下，等于一次涂满。
  - B4：刷子道具每进一格就盖一次 3x3，相邻两次盖章重叠，走过一遍时旁边的木地板会被算 2～3 遍。
- **README 的 `docs/` 截图**要在每次改画面后重新生成。
- **本机的 Claude Code 记忆**（如“用中文回复”“自动批准工具调用”）不会跟着仓库走，换平台后要重新告诉新的助手。
