# R5D 3HP 回路図・配線基板候補

左LED、右LED、コントローラを個別のKiCadプロジェクトとして扱う。親ディレクトリの現行A7ソースと過去の検証記録は元のリビジョンに属する。

| プロジェクト | 電源・信号の変更 |
|---|---|
| [左LED](left/) | 外部5Pから専用ランドへ生の±12 VとGNDを配線。従来のSH4 LED信号を保持 |
| [右LED](right/) | 従来外形とLED信号。外部電源端子なし |
| [コントローラ](controller/) | 延長部分の新J5から既存の電源入力回路へ接続。ジャックと設定スイッチは既存位置 |

[基板3枚の配線投影図](../../../../preview/a7/r5d-boards.svg) · [5Pと3Pの端子契約](../leaf-power-r5.json) · [嵌合・支持と配線経路](../../mechanical/leaf-power-r5.md) · [部品の増減](../../procurement/leaf-power-r5.md)

## ソースを検証する

リポジトリ直下で実行する。投影図はKiCadの基板ソースから作る閲覧用の図で、銅層の重なりを色で示す。外観確認にはKiCadで各プロジェクトを開く。

```bash
python3 scripts/r5d_board_review.py --check
```

回路図からのネットリスト抽出は既存の `scripts/a7_schematic_check.py` の netlist 操作、基板は `scripts/native_gate/inner.py` の読み取り専用 `board_facts`、相互照合は `scripts/native_gate/evaluate.py` の `independent_parity` を使う。入力を読み取り専用でマウントし、回路図の部品ID・フットプリント、全ピンとパッド、KiCadの接続グラフを照合する。

```bash
docker run --rm --network none --cap-drop ALL --security-opt no-new-privileges \
  -v "$PWD:/repo:ro" -w /repo -e HOME=/tmp -e PYTHONDONTWRITEBYTECODE=1 \
  kicad/kicad:10.0.8@sha256:3f4a01786dfbe803a65f345c3342b765db9add913f5e9448f8356793714ddc34 \
  python3 scripts/r5d_connectivity.py
```

導通結果の適用範囲は保存された回路図と銅配線。絶縁間隔、公差、電流容量、実機への適合・保持、発熱は別途検証を要する。製造・発注は保留。

### Cloud VFS環境の実行記録

この環境のDocker VFSはレイヤーごとにファイルを複製し、上記イメージでコンテナを起動する前に作業ディスクを使い切った。以下は同一のプラットフォームとダイジェストからファイルシステムを展開し直す場合の手順。ダイジェストを指定して取得し、実行時にはネットワークを切る。ローカルタグに対しては、上と同じ読み取り専用マウント・同じPythonコマンドを用い、KiCadのバージョンもスクリプト内で照合する。

```bash
crane export --platform linux/amd64 \
  kicad/kicad@sha256:3f4a01786dfbe803a65f345c3342b765db9add913f5e9448f8356793714ddc34 \
  /tmp/r5-rootfs.tar
docker import /tmp/r5-rootfs.tar r5d-local/verified-kicad-rootfs:10.0.8
```

### 信号と座標

| 左の外部J3 | 左基板ランド | メス線の行先 | 生電源ネット |
|---|---|---|---|
| 5 | TP1 / L+ | 制御基板 J5.1 | +12V_RAW |
| 2・3・4 | TP2 / L0 | J5.2 | GND |
| 1（白線・赤ストライプ側） | TP3 / L− | J5.3 | −12V_RAW |

KiCad平面から組立座標への変換は、左が Z=28.4−x、Y=22.5+y、右が Z=28.4−x、Y=105−y。コントローラは (x,y)=(組立Z−0.2, 組立Y−48.5)。左のF面は組立−X、右のF面は組立+X、制御基板の新J5はB面。3芯ケーブルは生電源専用。SH4の制御後VLEDと左右のデータは既存回路に残る。

CloudのDockerデーモンとホストで作業ディレクトリを共有しない構成では、リポジトリの対象ソース・参照ライブラリ・上記スクリプトのみをコンテナの一時領域へ転送し、書き込み権を外して同じコマンドを実行する。ERCはリポジトリの既存手順と同じ全重大度で実行する。左基板の−12 V専用ビアを外した一時コピーについては、同じ読み取り専用接続抽出が断線を検出することも要求する。


コントローラの編集正本は `controller/controller.kicad_pcb`。J5は1=+12V_RAW、2=GND、3=−12V_RAW。保護ダイオードD1/D2を延長部分のF面に移した。D1/D2のボディ中心はともに組立Y43.5で、Zはそれぞれ12.2と3.2。比較プレビューは実フットプリントのコートヤードを読み、高さ1.5 mmを仮定した占有空間を他の部品・配線と照合する。旧基板の銅配線・接続グラフ・検証結果は旧版に保存している。
