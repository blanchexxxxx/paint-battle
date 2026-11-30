<p align="center">
  <a href="README.md"><img alt="简体中文" src="https://img.shields.io/badge/%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-a9cbe9?style=for-the-badge"></a>
  <a href="README.ja.md"><img alt="日本語" src="https://img.shields.io/badge/%E6%97%A5%E6%9C%AC%E8%AA%9E-a9cbe9?style=for-the-badge"></a>
  <a href="README.en.md"><img alt="English" src="https://img.shields.io/badge/English-e893aa?style=for-the-badge"></a>
</p>

<h1 align="center">🎨 Paint Battle</h1>

<p align="center">Two players (or you vs the computer), one keyboard, 60 seconds. Paint the floor your colour; whoever covers more of it wins!</p>

<p align="center">
  <img alt="single HTML file" src="https://img.shields.io/badge/HTML-single%20file-f3b3c3?style=flat-square&logo=html5&logoColor=white">
  <img alt="no dependencies" src="https://img.shields.io/badge/dependencies-none-a9cbe9?style=flat-square">
  <img alt="art Kenney CC0" src="https://img.shields.io/badge/art-Kenney%20CC0-b5dcc0?style=flat-square">
  <img alt="icons Twemoji CC BY 4.0" src="https://img.shields.io/badge/icons-Twemoji%20CC%20BY%204.0-f7d8a8?style=flat-square">
</p>

<p align="center">
  <a href="https://blanchexxxxx.github.io/paint-battle/"><b>▶ Play online</b></a>
  &nbsp;·&nbsp;
  or download and double-click <code>index.html</code>
</p>

<p align="center">
  <img src="docs/gameplay.png" alt="Gameplay" width="720">
</p>

<table align="center">
  <tr>
    <td align="center"><img src="docs/menu.png" alt="Main menu" width="240"><br><sub>Main menu</sub></td>
    <td align="center"><img src="docs/select.png" alt="Character select" width="240"><br><sub>Character &amp; colour select</sub></td>
    <td align="center"><img src="docs/cpu.png" alt="vs CPU" width="240"><br><sub>vs CPU</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/last10.png" alt="Last 10 seconds" width="240"><br><sub>Last 10 seconds</sub></td>
    <td align="center"><img src="docs/result.png" alt="Result screen" width="240"><br><sub>Result screen</sub></td>
    <td align="center"><img src="docs/settings.png" alt="Settings" width="240"><br><sub>Settings</sub></td>
  </tr>
</table>

> A local multiplayer browser game made for a university zemi (seminar) demo.

## ✨ Features

- 👫 **2 Players**: two people share one keyboard on the same screen. Or pick **🤖 vs CPU** and take on an Easy, Normal or Hard computer opponent
- 🐾 **8 animal characters + 6 soft paint colours**, and you can name your player
- ⭕ **Go-style enclosure**: close a loop with your colour and everything inside becomes yours
- 🎁 **3 items** (Speed, Bomb, Freeze); a new one spawns every 8 seconds
- ⏰ **Last 10 seconds**: the music speeds up and a red alarm kicks in, then a giant countdown pulses to a heartbeat for the last 5 seconds
- 🎵 **Music and sound effects are synthesised live** with the Web Audio API, so the game ships no audio files
- 🌐 **中文 / 日本語 / English** interface, with settings saved automatically
- 📦 **One HTML file**: images are embedded as base64, so it runs offline with a double-click

## 🎮 How to play

The arena is a 40×30 grid. Every cell you walk over turns your colour, and you can paint over your opponent's cells too. Rounds last **60 seconds**, and whoever owns the larger share of the floor when time runs out wins.

- **Enclosure**: close a loop with your own colour and every cell inside, your opponent's included, becomes yours. An "Enclosed +N" popup and a sound effect confirm the capture.
- **Last 10 seconds**: a "Last 10 seconds!" banner and alarm appear, the music switches to a faster track, the timer turns red and pulses, and a red vignette pulses at the screen edges. In the last 5 seconds a huge countdown number pulses on the board with a heartbeat sound, and the timer shakes.
- The top HUD shows the countdown plus both players' names and percentages on a two-colour bar. When the players collide, they bounce off each other.

### Controls

| | P1 | P2 |
|---|---|---|
| Move | `W` `A` `S` `D` | `↑` `←` `↓` `→` |
| Change character | `A` / `D` | `←` / `→` |
| Change colour | `S` | `↓` |
| Ready (press again to cancel) | `W` | `↑` |

| Screen | Keys |
|---|---|
| Main menu | `↑` `↓` / `W` `S` to choose, `Space` or `Enter` to confirm. Switch language at the top right |
| Character select | Type a name (up to 8 characters). Once both players are ready, 3-2-1-GO! |
| vs CPU | `1` / `2` / `3` for Easy / Normal / Hard. P1 can move with `WASD` or the arrow keys |
| In game | `M` to mute, `Esc` to return to the menu |
| Result screen | `Space` for a rematch with the same characters, `Esc` to return to the menu |

All buttons, arrows, colours and difficulties can be clicked with the mouse too. The two players can't pick the same colour: the one your opponent has taken is crossed out. An empty name shows as P1 / P2 (or CPU plus the difficulty in vs CPU mode).

### 🤖 CPU difficulty

| Level | Behaviour |
|---|---|
| Easy | Wanders around slowly |
| Normal | Sometimes draws loops to enclose cells |
| Hard | A bit faster than you, plans the most valuable loops and goes for items |

### Items

| Item | Effect |
|---|---|
| ⚡ Speed | Move faster for 3 seconds |
| 💣 Bomb | Paint a 5×5 area centred on you |
| ❄️ Freeze | Your opponent can't move for 2 seconds |

## 🐷 Characters & colours

**Characters**: Pig · Narwhal · Rabbit · Chick · Penguin · Panda · Owl · Bear

**Colours**: 🌸 Pink · 🩵 Sky · 🌿 Mint · 💜 Lavender · 🍑 Peach · 🍋 Lemon

## ⚙️ Settings

| Option | Range |
|---|---|
| Master / Music / Sound-effects volume | 0–100% |
| Language | 中文 / 日本語 / English |

Settings are saved in your browser (localStorage) and are still there next time you open the game.

## 🛠️ Project structure & build

```
index.html       playable build (images embedded; this one file is all you need)
src/game.html    source code (without the embedded images)
build.py         build script
assets_final/    processed art + CREDITS.md
docs/            screenshots
```

After editing `src/game.html` or the art, run this to embed `assets_final/` into the source and regenerate `index.html`:

```bash
python build.py
```

The game is plain Canvas and vanilla JavaScript, with no third-party libraries.

## 🙏 Credits

**Characters, background, clouds**: by [Kenney](https://www.kenney.nl), from [Animal Pack Redux](https://opengameart.org/content/animal-pack-redux) and [Background Elements Redux](https://opengameart.org/content/background-elements-redux), released under **CC0 1.0** (public domain). For this project the art was resized, desaturated and lightened to give it a soft pastel look.

**Item icons (⚡ 💣 ❄️)**: [Twemoji](https://github.com/jdecked/twemoji), © Twitter, Inc and other contributors, licensed under [**CC BY 4.0**](https://creativecommons.org/licenses/by/4.0/) (**not** CC0). Modified: resized, slightly desaturated, with a white outline added. The game also shows this credit at the bottom right of the page.

See [assets_final/CREDITS.md](assets_final/CREDITS.md) for details. Many thanks to Kenney and the Twemoji contributors!
