<p align="center">
  <a href="README.md"><img alt="简体中文" src="https://img.shields.io/badge/%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-e893aa?style=for-the-badge"></a>
  <a href="README.ja.md"><img alt="日本語" src="https://img.shields.io/badge/%E6%97%A5%E6%9C%AC%E8%AA%9E-a9cbe9?style=for-the-badge"></a>
  <a href="README.en.md"><img alt="English" src="https://img.shields.io/badge/English-a9cbe9?style=for-the-badge"></a>
</p>

<h1 align="center">🎨 涂地大作战</h1>

<p align="center">两个人（或者你和电脑）、一块键盘、60 秒：把地面涂成你的颜色，占地多的一方获胜！</p>

<p align="center">
  <img alt="单文件 HTML" src="https://img.shields.io/badge/HTML-%E5%8D%95%E6%96%87%E4%BB%B6-f3b3c3?style=flat-square&logo=html5&logoColor=white">
  <img alt="零依赖" src="https://img.shields.io/badge/%E4%BE%9D%E8%B5%96-%E9%9B%B6-a9cbe9?style=flat-square">
  <img alt="美术 Kenney CC0" src="https://img.shields.io/badge/%E7%BE%8E%E6%9C%AF-Kenney%20CC0-b5dcc0?style=flat-square">
  <img alt="图标 Twemoji CC BY 4.0" src="https://img.shields.io/badge/%E5%9B%BE%E6%A0%87-Twemoji%20CC%20BY%204.0-f7d8a8?style=flat-square">
</p>

<p align="center">
  <a href="https://blanchexxxxx.github.io/paint-battle/"><b>▶ 在线游玩</b></a>
  &nbsp;·&nbsp;
  或者下载后直接双击 <code>index.html</code>
</p>

<p align="center">
  <img src="docs/gameplay.png" alt="游戏画面" width="720">
</p>

<table align="center">
  <tr>
    <td align="center"><img src="docs/menu.png" alt="主菜单" width="240"><br><sub>主菜单</sub></td>
    <td align="center"><img src="docs/select.png" alt="角色选择" width="240"><br><sub>角色与颜色选择</sub></td>
    <td align="center"><img src="docs/cpu.png" alt="人机对战" width="240"><br><sub>人机对战</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/last10.png" alt="最后 10 秒" width="240"><br><sub>最后 10 秒</sub></td>
    <td align="center"><img src="docs/result.png" alt="结算画面" width="240"><br><sub>结算画面</sub></td>
    <td align="center"><img src="docs/settings.png" alt="设置" width="240"><br><sub>设置</sub></td>
  </tr>
</table>

> 为大学研讨课（ゼミ）展示制作的本地对战网页小游戏。

## ✨ 特色

- 👫 **双人对战**：两人共用一块键盘同屏对战；也可以选 **🤖 人机对战**，挑战简单 / 普通 / 困难三档电脑
- 🐾 **8 种动物角色 + 6 种柔和涂色**，还可以给自己起名字
- ⭕ **圈地规则**：像围棋一样用自己的颜色围成一圈，圈内格子全部归你
- 🎁 **三种道具**：加速、炸弹、冰冻，每 8 秒随机刷新一个
- ⏰ **最后 10 秒**：音乐加速、红色警报，最后 5 秒巨大倒数伴随心跳声
- 🎵 **音乐与音效全部由 Web Audio API 实时合成**，没有任何音频文件
- 🌐 **中文 / 日本語 / English** 三语界面，设置自动保存
- 📦 **只有一个 HTML 文件**，图片以 base64 内嵌，离线双击即可运行

## 🎮 玩法

地图是 40×30 的格子。走过的格子会变成你的颜色，对手的格子也能被你重新涂掉。每局 **60 秒**，时间到时占地比例高的一方获胜。

- **圈地**：用自己的颜色围成一个闭合的圈，圈内所有格子（包括对手的）立刻变成你的，并弹出“圈地 +N”提示和音效。
- **最后 10 秒**：出现“最后 10 秒！”横幅和警报，音乐换成更快的版本，计时器变红闪动，屏幕边缘泛起红光；最后 5 秒，场地中央出现巨大的倒数数字和心跳声，计时器也会抖动。
- 顶部显示倒计时和双方的名字、占地百分比（附双色对比条）。两名玩家相撞时会互相弹开。

### 操作

| | P1 | P2 |
|---|---|---|
| 移动 | `W` `A` `S` `D` | `↑` `←` `↓` `→` |
| 切换角色 | `A` / `D` | `←` / `→` |
| 切换颜色 | `S` | `↓` |
| 准备（再按一次取消） | `W` | `↑` |

| 场景 | 按键 |
|---|---|
| 主菜单 | `↑` `↓` / `W` `S` 选择，`Space` 或 `Enter` 确认；右上角可切换语言 |
| 角色选择 | 在名字框输入名字（最多 8 个字）；双方都准备好后进入 3-2-1-GO 倒计时 |
| 人机对战 | `1` / `2` / `3` 选择简单 / 普通 / 困难；P1 用 `WASD` 或方向键都能移动 |
| 游戏中 | `M` 静音，`Esc` 返回主菜单 |
| 结算画面 | `Space` 用相同角色再来一局，`Esc` 返回主菜单 |

所有按钮、箭头、颜色和难度也都可以用鼠标点击。两人不能选同一种颜色，对方已选的颜色会被划掉。名字留空时显示为 P1 / P2（人机对战中显示为 CPU 和难度）。

### 🤖 电脑难度

| 难度 | 行为 |
|---|---|
| 简单 | 慢悠悠地到处闲逛 |
| 普通 | 偶尔会画圈圈地 |
| 困难 | 比你稍快，会规划收益最高的圈，还会抢道具 |

### 道具

| 道具 | 效果 |
|---|---|
| ⚡ 加速 | 3 秒内移动速度提升 |
| 💣 炸弹 | 以自己为中心，把 5×5 范围涂成自己的颜色 |
| ❄️ 冰冻 | 对手 2 秒内无法移动 |

## 🐷 角色与颜色

**角色**：小猪 · 独角鲸 · 兔子 · 小鸡 · 企鹅 · 熊猫 · 猫头鹰 · 小熊

**颜色**：🌸 樱花粉 · 🩵 天空蓝 · 🌿 薄荷绿 · 💜 薰衣草 · 🍑 蜜桃橙 · 🍋 柠檬黄

## ⚙️ 设置

| 项目 | 内容 |
|---|---|
| 主音量 / 音乐音量 / 音效音量 | 0–100% |
| 语言 | 中文 / 日本語 / English |

设置会自动保存在浏览器中（localStorage），下次打开依然有效。

## 🛠️ 项目结构与构建

```
index.html       可直接游玩的版本（图片已内嵌，单文件即可运行）
src/game.html    源代码（未内嵌图片）
build.py         构建脚本
assets_final/    处理后的美术素材 + CREDITS.md
docs/            截图
```

修改 `src/game.html` 或素材后，运行以下命令把 `assets_final/` 内嵌进源码，生成新的 `index.html`：

```bash
python build.py
```

整个游戏只用到 Canvas 和原生 JavaScript，没有任何第三方库。

## 🙏 素材署名

**角色、背景、云朵**：[Kenney](https://www.kenney.nl) 的 [Animal Pack Redux](https://opengameart.org/content/animal-pack-redux) 与 [Background Elements Redux](https://opengameart.org/content/background-elements-redux)，采用 **CC0 1.0**（公共领域）协议。本项目做了缩放、降低饱和度和提亮处理，以配合柔和的粉彩画风。

**道具图标（⚡ 💣 ❄️）**：[Twemoji](https://github.com/jdecked/twemoji)，© Twitter, Inc and other contributors，采用 [**CC BY 4.0**](https://creativecommons.org/licenses/by/4.0/) 协议（**不是** CC0）。本项目做了缩放、轻微降低饱和度并加了白色描边。游戏页面右下角也标注了这条署名。

详情见 [assets_final/CREDITS.md](assets_final/CREDITS.md)。感谢 Kenney 与 Twemoji 的贡献者们！
