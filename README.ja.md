<p align="center">
  <a href="README.md"><img alt="简体中文" src="https://img.shields.io/badge/%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-a9cbe9?style=for-the-badge"></a>
  <a href="README.ja.md"><img alt="日本語" src="https://img.shields.io/badge/%E6%97%A5%E6%9C%AC%E8%AA%9E-e893aa?style=for-the-badge"></a>
  <a href="README.en.md"><img alt="English" src="https://img.shields.io/badge/English-a9cbe9?style=for-the-badge"></a>
</p>

<h1 align="center">🎨 ぬりぬり大作戦</h1>

<p align="center">ふたりで（または CPU と）、ひとつのキーボードで、60 秒。床を自分の色にぬって、多くぬったほうの勝ち！</p>

<p align="center">
  <img alt="HTML 1ファイル" src="https://img.shields.io/badge/HTML-1%E3%83%95%E3%82%A1%E3%82%A4%E3%83%AB-f3b3c3?style=flat-square&logo=html5&logoColor=white">
  <img alt="依存なし" src="https://img.shields.io/badge/%E4%BE%9D%E5%AD%98-%E3%81%AA%E3%81%97-a9cbe9?style=flat-square">
  <img alt="素材 Kenney CC0" src="https://img.shields.io/badge/%E7%B4%A0%E6%9D%90-Kenney%20CC0-b5dcc0?style=flat-square">
  <img alt="アイコン Twemoji CC BY 4.0" src="https://img.shields.io/badge/%E3%82%A2%E3%82%A4%E3%82%B3%E3%83%B3-Twemoji%20CC%20BY%204.0-f7d8a8?style=flat-square">
</p>

<p align="center">
  <a href="https://blanchexxxxx.github.io/paint-battle/"><b>▶ オンラインでプレイ</b></a>
  &nbsp;·&nbsp;
  またはダウンロードして <code>index.html</code> をダブルクリック
</p>

<p align="center">
  <img src="docs/gameplay.png" alt="プレイ画面" width="720">
</p>

<table align="center">
  <tr>
    <td align="center"><img src="docs/menu.png" alt="メインメニュー" width="240"><br><sub>メインメニュー</sub></td>
    <td align="center"><img src="docs/select.png" alt="キャラクター選択" width="240"><br><sub>キャラ・カラー選択</sub></td>
    <td align="center"><img src="docs/cpu.png" alt="CPUと対戦" width="240"><br><sub>CPUと対戦</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/last10.png" alt="のこり 10 秒" width="240"><br><sub>のこり 10 秒</sub></td>
    <td align="center"><img src="docs/result.png" alt="リザルト画面" width="240"><br><sub>リザルト画面</sub></td>
    <td align="center"><img src="docs/settings.png" alt="設定" width="240"><br><sub>設定</sub></td>
  </tr>
</table>

> 大学のゼミ発表用に作った、ローカル対戦のブラウザゲームです。

## ✨ 特徴

- 👫 **ふたりで対戦**：1 つのキーボードを共有して同じ画面で対戦。**🤖 CPUと対戦**なら、かんたん・ふつう・むずかしいの 3 段階から選べます
- 🐾 **8 種類の動物キャラ + やさしい 6 色のペンキ**。名前も付けられます
- ⭕ **囲い込みルール**：囲碁のように自分の色でぐるっと囲むと、中のマスがまるごと自分のものに
- 🎁 **3 種類のアイテム**：スピード・ボム・フリーズが 8 秒ごとにランダム出現
- ⏰ **のこり 10 秒**：BGM がテンポアップ、赤い警報。残り 5 秒は巨大カウントダウンと心音で盛り上がります
- 🎵 **BGM も効果音もすべて Web Audio API でリアルタイム生成**。音声ファイルは一切なし
- 🌐 **中文 / 日本語 / English** の 3 言語に対応、設定は自動保存
- 📦 **HTML ファイル 1 つだけ**。画像は base64 で埋め込み済みなので、オフラインでもダブルクリックで遊べます

## 🎮 遊び方

マップは 40×30 マスのグリッド。歩いたマスが自分の色になり、相手がぬったマスもぬり返せます。1 ラウンドは **60 秒**。時間切れの時点で、ぬった割合が多いほうが勝ちです。

- **囲い込み**：自分の色で閉じた輪を作ると、内側のマスは相手の色も含めてすべて自分の色に。「囲んだ！ +N」の表示と効果音が出ます。
- **のこり 10 秒**：「のこり 10 秒！」のバナーと警報が鳴り、BGM が速い曲に切り替わります。タイマーは赤く点滅し、画面のふちも赤く脈打ちます。残り 5 秒になると盤面に大きなカウントダウン数字が現れ、心音とともにタイマーが揺れます。
- 画面上部にはカウントダウン、両者の名前とパーセンテージ（2 色のバー付き）を表示。プレイヤー同士がぶつかると、お互いに弾き飛ばされます。

### 操作方法

| | P1 | P2 |
|---|---|---|
| 移動 | `W` `A` `S` `D` | `↑` `←` `↓` `→` |
| キャラ切り替え | `A` / `D` | `←` / `→` |
| カラー切り替え | `S` | `↓` |
| 準備 OK（もう一度押すと取り消し） | `W` | `↑` |

| 画面 | キー |
|---|---|
| メインメニュー | `↑` `↓` / `W` `S` で選択、`Space` か `Enter` で決定。右上で言語を切り替え |
| キャラクター選択 | 名前欄に名前を入力（8 文字まで）。2 人とも準備 OK で 3・2・1・GO |
| CPUと対戦 | `1` / `2` / `3` でかんたん / ふつう / むずかしい。P1 は `WASD` でも矢印キーでも移動可 |
| プレイ中 | `M` でミュート、`Esc` でメニューに戻る |
| リザルト画面 | `Space` で同じキャラのまま再戦、`Esc` でメニューに戻る |

ボタン・矢印・カラー・難易度はすべてマウスでもクリックできます。2 人が同じ色を選ぶことはできず、相手が選んだ色には×が付きます。名前が空欄のときは P1 / P2（CPU 戦では CPU と難易度）と表示されます。

### 🤖 CPU の強さ

| 難易度 | 動き |
|---|---|
| かんたん | のんびりウロウロ歩き回る |
| ふつう | ときどき輪を描いて囲い込む |
| むずかしい | あなたより少し速く、いちばんおいしい囲い方を狙い、アイテムも取りにくる |

### アイテム

| アイテム | 効果 |
|---|---|
| ⚡ スピード | 3 秒間、移動が速くなる |
| 💣 ボム | 自分を中心に 5×5 マスを一気にぬる |
| ❄️ フリーズ | 相手が 2 秒間動けなくなる |

## 🐷 キャラクターとカラー

**キャラクター**：ブタ · イッカク · ウサギ · ヒヨコ · ペンギン · パンダ · フクロウ · クマ

**カラー**：🌸 さくら · 🩵 そら · 🌿 ミント · 💜 ラベンダー · 🍑 ピーチ · 🍋 レモン

## ⚙️ 設定

| 項目 | 内容 |
|---|---|
| 全体音量 / BGM 音量 / 効果音音量 | 0–100% |
| 言語 | 中文 / 日本語 / English |

設定はブラウザ（localStorage）に自動で保存され、次に開いたときもそのまま引き継がれます。

## 🛠️ ファイル構成とビルド

```
index.html       そのまま遊べるビルド版（画像埋め込み済み・この 1 ファイルで動作）
src/game.html    ソースコード（画像は未埋め込み）
build.py         ビルドスクリプト
assets_final/    加工済みの素材 + CREDITS.md
docs/            スクリーンショット
```

`src/game.html` や素材を変更したら、次のコマンドで `assets_final/` をソースに埋め込み、新しい `index.html` を生成します。

```bash
python build.py
```

使っているのは Canvas と素の JavaScript だけで、外部ライブラリは使っていません。

## 🙏 素材クレジット

**キャラクター・背景・雲**：[Kenney](https://www.kenney.nl) さんの [Animal Pack Redux](https://opengameart.org/content/animal-pack-redux) と [Background Elements Redux](https://opengameart.org/content/background-elements-redux)。ライセンスは **CC0 1.0**（パブリックドメイン）です。やわらかいパステル調に合わせて、リサイズ・彩度ダウン・明るさアップの加工をしています。

**アイテムアイコン（⚡ 💣 ❄️）**：[Twemoji](https://github.com/jdecked/twemoji)、© Twitter, Inc and other contributors。ライセンスは [**CC BY 4.0**](https://creativecommons.org/licenses/by/4.0/) です（CC0 では**ありません**）。リサイズ・軽い彩度ダウン・白フチ追加の加工をしています。このクレジットはゲーム画面の右下にも表示しています。

詳しくは [assets_final/CREDITS.md](assets_final/CREDITS.md) をご覧ください。Kenney さんと Twemoji のコントリビューターの皆さんに感謝します！
