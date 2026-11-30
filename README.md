# 涂地大作战 · Paint Battle

A two-player local web game, made for a zemi demo.
Each player paints the floor in their own colour; whoever owns more of the floor when the 60 seconds run out wins.

**Play online: https://blanchexxxxx.github.io/paint-battle/**

**Play locally: double-click `index.html`.** It is a single file with no external libraries and no network access. It works in Chrome or Edge.

| | Player | Movement |
|---|---|---|
| 🐷 | P1 pink | `W` `A` `S` `D` |
| 🐳 | P2 blue | `↑` `←` `↓` `→` |

- `Space` starts a game, and starts a rematch after one ends. `M` mutes. `Esc` returns to the title screen.
- The map is 40×30 cells. Any cell you walk over turns your colour, and you can paint over the other player's cells.
- An item appears every 8 seconds:
  - **加速 (speed):** you move faster for 3 seconds.
  - **炸弹 (bomb):** fills the 5×5 area around you with your colour.
  - **冰冻 (freeze):** the other player can't move for 2 seconds.
- When the two players collide, they bounce apart.
- Sound effects are generated with the Web Audio API.

## Project layout

```
index.html        ← playable build (the art is embedded as base64, so this one file is all you need)
src/game.html     ← source code (without the art embedded)
build.py          ← python build.py embeds assets_final/ into src/game.html to produce index.html
assets_final/     ← open-source art used in the game, see CREDITS.md
```

## Art credits

The characters (pig and narwhal) and the background/clouds come from Kenney's
[Animal Pack Redux](https://opengameart.org/content/animal-pack-redux) and
[Background Elements Redux](https://opengameart.org/content/background-elements-redux),
both released under **CC0 1.0** (public domain).
We resized them and lowered the saturation to suit the soft, gentle style. Details are in [assets_final/CREDITS.md](assets_final/CREDITS.md).
