# Zudo LED Block ブランド資産

サイトの OGP とファビコンの正本です。通常の docs ビルドはコミット済みファイルだけを使い、ここにある描画ツールは不要です。

## ファイル

| パス | 内容 |
| --- | --- |
| `source/social-card.svg` | 承認済み 1200×630 の path-only OGP ソース (`09-prism-chevrons`) |
| `source/render-social-card.cjs` | SVG から不透明 PNG を書き出す描画スクリプト |
| `source/render-favicons.cjs` | 同じマークから raster favicon を書き出すスクリプト |
| `../public/img/social-card.png` | 1200×630 の不透明 OGP PNG (`og:image` / `twitter:image`) |
| `../public/favicon.svg` | ライト `#111111` / ダーク `#ffffff` の適応 SVG |
| `../public/favicon.ico` | 白地に黒マーク、16/32/48 |
| `../public/favicon-16x16.png`, `favicon-32x32.png` | 白地に黒マーク |

SVG ファビコンは背景を持ちません。白地は raster favicon だけです。

## 再生成

リポジトリの Node 24 を使い、リポジトリルートから任意の描画ツールを一時ディレクトリへ入れます。

```sh
brand_tools="$(mktemp -d)"
npm install --prefix "$brand_tools" --no-save --package-lock=false \
  @resvg/resvg-js@2.6.2 sharp@0.35.6
NODE_PATH="$brand_tools/node_modules" node doc/brand/source/render-social-card.cjs
NODE_PATH="$brand_tools/node_modules" node doc/brand/source/render-favicons.cjs
```

ソーシャルカード描画は SVG を resvg で幅 3600 px にラスタライズし、sharp でアルファを除いて幅 1200 px に縮小し、圧縮レベル 9 の不透明 PNG にします。書き出すのは `doc/public/img/social-card.png` だけです。
