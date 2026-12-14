<p align="center">
  <a href="README.md"><img alt="简体中文" src="https://img.shields.io/badge/%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-a9cbe9?style=for-the-badge"></a>
  <a href="README.ja.md"><img alt="日本語" src="https://img.shields.io/badge/%E6%97%A5%E6%9C%AC%E8%AA%9E-a9cbe9?style=for-the-badge"></a>
  <a href="README.en.md"><img alt="English" src="https://img.shields.io/badge/English-e893aa?style=for-the-badge"></a>
</p>

<h1 align="center">🎨 Paint Battle</h1>

<p align="center">2–4 players (humans or CPUs), one keyboard, 60 seconds. Paint the floor your colour; whoever covers the most of it wins!</p>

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
  <img src="docs/gameplay.png" alt="A 4-player match" width="720">
</p>

<table align="center">
  <tr>
    <td align="center"><img src="docs/menu.png" alt="Main menu" width="240"><br><sub>Main menu</sub></td>
    <td align="center"><img src="docs/select.png" alt="Character select" width="240"><br><sub>Character select (4 players)</sub></td>
    <td align="center"><img src="docs/skills.png" alt="Skill shapes" width="240"><br><sub>Each character's skill shape</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/stages.png" alt="A stage with hedges and rocks" width="240"><br><sub>A stage with hedges and rocks</sub></td>
    <td align="center"><img src="docs/last10.png" alt="Last 10 seconds" width="240"><br><sub>Last 10 seconds</sub></td>
    <td align="center"><img src="docs/result.png" alt="Result ranking" width="240"><br><sub>Result ranking</sub></td>
  </tr>
</table>

> A local multiplayer browser game made for a university zemi (seminar) demo.

## ✨ Features

- 👥 **2–4 players on one screen**: two people share one keyboard and CPUs fill any empty seats. Or pick **🤖 vs CPU** and take on Easy, Normal or Hard computer opponents
- 🧊 **A 2.5D look with a fixed camera**: the board is a thick slab floating on water, paint has thickness and highlights, hedges, brick walls and rocks stand on the floor, and items hover and cast shadows. Every size is based on the characters: one floor tile holds one character, a hedge (low wall) is about half a character tall and a brick wall (high wall) is taller than a character
- 🐾 **8 animal characters**, each with its **own colour** and **own skill** (a dash, an egg bomb, Tetris pieces, diagonal half-cell cuts…)
- 🗺️ **7 stages**, from the classic Meadow to a Random stage that's different every match; some have a lake, others hedges, brick walls and rocks
- 🧩 **Special tiles**: lock tiles, wooden floor (hard tiles), bonus lines, and grey ink that randomly wipes out colour
- ⭕ **Go-style enclosure**: close a loop with your colour and everything inside becomes yours
- 🎁 **5 items** (Speed, Bomb, Freeze, Slow, Brush); a new one spawns every 8 seconds
- ⏰ **Last 10 seconds**: the music speeds up and a red alarm kicks in, then a giant countdown pulses to a heartbeat for the last 5 seconds
- 🎵 **Music and sound effects are synthesised live** with the Web Audio API, so the game ships no audio files
- 🌐 **中文 / 日本語 / English** interface, with settings saved automatically
- 📦 **One HTML file**: images are embedded as base64, so it runs offline with a double-click

## 🎮 How to play

Every cell you walk over turns your colour, and you can paint over your rivals' cells too. Rounds last **60 seconds**, and whoever owns the largest share of the floor when time runs out wins. The result screen shows the full ranking (🥇🥈🥉).

- **Enclosure**: close a loop with your own colour and every cell inside, rivals' cells included, becomes yours. An "Enclosed +N" popup and a sound effect confirm the capture. Only regions sealed off by your **newly painted** cells are captured, so if a rival is inside an area you captured earlier, whatever they paint there stays theirs.
- **Water and walls**: you can't walk on water, low walls (hedges), high walls (bricks) or rocks, and all of them count as "outside" when checking enclosures. A hedge is about half a character tall and the Bunny can hop over it; a brick wall is taller than a character, and brick walls and rocks stop the hop. A character standing behind a wall or a rock shows through it faintly.
- **Skills**: every character has a skill with a 6–10 second cooldown, shown as a ring around the player and in the HUD. CPUs use their skills automatically.
- **Last 10 seconds**: a "Last 10 seconds!" banner and alarm appear, the music switches to a faster track, the timer turns red and pulses, and a red vignette pulses at the screen edges. In the last 5 seconds a huge countdown number pulses on the board with a heartbeat sound, and the timer shakes.
- The top HUD shows the countdown plus every player's name, percentage and skill cooldown. When players collide, they bounce off each other.

### 👥 Modes & players

- **2 Players**: P1 (`WASD`) and P2 (arrow keys) are humans; with 3 or 4 players, the extra seats are CPUs.
- **vs CPU**: only P1 is human; everyone else is a CPU.
- Each character can be picked by only one player, and the CPU difficulty applies to all CPUs.

### Controls

| | P1 | P2 |
|---|---|---|
| Move | `W` `A` `S` `D` | `↑` `←` `↓` `→` |
| Skill | `E` | `Enter` (or Right `Shift` or `/`) |
| Change character (select screen) | `A` / `D` | `←` / `→` |
| Ready (press again to cancel) | `W` | `↑` |

| Screen | Keys |
|---|---|
| Main menu | `↑` `↓` / `W` `S` to choose, `Space` or `Enter` to confirm. Switch language at the top right |
| Character select | `Tab` for 2 / 3 / 4 players, `1` / `2` / `3` for CPU difficulty, `R` to cycle stages. Type a name (up to 8 characters) |
| vs CPU | P1 can move with `WASD` or the arrow keys, and use the skill with `E` or `Enter` |
| In game | `M` to mute, `Esc` to return to the menu |
| Result screen | `Space` for a rematch with the same characters, `Esc` to return to the menu |

**Character select screen**: laid out like a party-game character select, with pictures instead of sentences. The top bar has Back, the player count (👥), the CPU difficulty (🤖 ★ to ★★★) and stage cards with small maps; little keycaps show the key for each control. In the middle there is one card per player: the full-body character on a small round stage, the skill icon + skill name + a diagram of the shape the skill paints, and (for humans) a name box and a Ready button. Below that is a strip with all 8 characters: click a player's card, then click a portrait to give them that character (the ‹ › arrows on the card also work). The bottom row is a legend of items, special tiles, low wall, high wall and enclosure, each shown as one icon and one word. Once every human is ready, a 3-2-1 countdown showing the stage name begins.

### 🤖 CPU difficulty

| Level | Behaviour |
|---|---|
| Easy | Wanders around slowly |
| Normal | Sometimes draws loops to enclose cells |
| Hard | A bit faster than you, plans the most valuable loops and goes for items |

## 🐷 Characters, colours & skills

| Character | Colour | Skill | Effect |
|---|---|---|---|
| Pig | 🌸 Pink | Roll | Paints a round blob around you (~21 cells) |
| Elephant | 🩵 Sky | Charge | Dashes 7 cells in the direction you're moving, leaving a 3-wide stripe |
| Bunny | 💜 Lavender | Hop | Hops 5 cells (no painting or collisions in the air) and lands a giant random Tetris piece (I/O/T/L/J/S/Z, each block 2×2 cells) |
| Chick | 🍋 Lemon | Egg | Drops an egg that bursts after 1.2 s into a big plus-shaped flower (17 cells) |
| Penguin | 🧊 Aqua | Skate | Skates faster for 2 s, leaving a 3-wide trail |
| Panda | 🎋 Lime | Bamboo | Paints a 3×3 area and permanently locks a plus of 5 cells in it (rivals can't repaint them) |
| Cat | 🍑 Peach | Scratch | Cuts a 13-long, 2-wide diagonal band whose edges are half-cell triangles, so a cell can be split diagonally between two owners ("½ cells") |
| Polar Bear | 🍫 Cocoa | Paw | Slams down a 4×4 block and slows rivals within 5 cells for 2 s |

## 🗺️ Stages

| Stage | Description |
|---|---|
| Random | Random size from about 24×16 up to 46×34, with randomly placed ponds, straight hedges, brick walls and rocks (always at least 2 cells apart); different every match |
| Meadow | The classic 40×30 field |
| Lake | 40×30 with a lake in the middle |
| Cross | 36×30, plus-shaped |
| Rocks | 44×32, mirrored on both axes: an L-shaped hedge in each corner and 12 rocks around the middle, plus extra wooden floor |
| Islet | A small 26×19 field with big cells |
| Corridor | 48×22, split into a winding corridor by high walls |

### 🧩 Special tiles (on every stage)

| Tile | Rule |
|---|---|
| 🔒 Lock tile | The first player to paint it owns it forever |
| Wooden floor (hard tile, planks in 2×2-cell tiles) | You have to pass over it twice before it takes your colour; the first pass only leaves a thin wash of colour |
| ⭐ Bonus line (golden dashed line with a ⭐ at each end) | Paint every cell of it in your colour and the line locks to you, and a band around it gets painted too. A new line appears 4 s later |
| Grey ink (the random "third colour") | Every 11 s a grey splat lands somewhere and erases everyone's colour there (locked cells are safe) |

## 🎁 Items (one spawns every 8 seconds)

| Item | Effect |
|---|---|
| ⚡ Speed | Move faster for 3 seconds |
| 💣 Bomb | Paint a 5×5 area centred on you |
| ❄️ Freeze | All rivals can't move for 2 seconds |
| 🐌 Slow (new) | All rivals move at 55% speed for 3 seconds |
| 🖌️ Brush (new) | For 4 seconds, you paint a 3×3 area as you move |

## ⚙️ Settings

<p align="center"><img src="docs/settings.png" alt="Settings" width="360"></p>

| Option | Range |
|---|---|
| Master / Music / Sound-effects volume | 0–100% |
| Language | 中文 / 日本語 / English |

Settings are saved in your browser (localStorage) and are still there next time you open the game.

## 📝 Zemi feedback → implemented

- **More items** → 🐌 Slow and 🖌️ Brush added, 5 in total
- **A random third colour** → grey ink
- **3–4 players, with CPUs filling in** → 2–4 players, empty seats played by CPUs
- **An item that changes speed** → 🐌 Slow
- **Random / different field sizes** → the Random stage plus 6 fixed stages
- **Bonus lines** → paint one fully to lock it and paint around it
- **Cells that can't be overwritten** → lock tiles, the Panda's Bamboo, bonus lines
- **Character-specific skills** (including Tetris shapes and half-cell painting) → 8 skills
- **Cells that need painting twice** → hard tiles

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

> 📋 Taking over development? Start with [HANDOFF.md](HANDOFF.md) (handoff notes in Chinese: code layout, tests, how to regenerate the art, open questions).

## 🙏 Credits

**Characters, background, clouds**: by [Kenney](https://www.kenney.nl), from [Cube Pets](https://kenney.nl/assets/cube-pets) (3D animal models, rendered to images with three.js), [Platformer Kit](https://kenney.nl/assets/platformer-kit) (floor tiles, wooden floor, brick walls, hedges, rocks, lock and star, also rendered from the 3D models), [Map Pack](https://kenney.nl/assets/map-pack) (water) and [Background Elements Redux](https://opengameart.org/content/background-elements-redux), released under **CC0 1.0** (public domain). For this project the art was resized, desaturated and lightened to give it a soft pastel look.

**Item and skill icons**: [Twemoji](https://github.com/jdecked/twemoji), © Twitter, Inc and other contributors, licensed under [**CC BY 4.0**](https://creativecommons.org/licenses/by/4.0/) (**not** CC0). Modified for this project. The game also shows this credit at the bottom right of the page.

See [assets_final/CREDITS.md](assets_final/CREDITS.md) for details. Many thanks to Kenney and the Twemoji contributors!
