# A7-3HP-R5D 試作2台の注文前レビュー

**発注保留。** 対象版は [基板・回路図のハッシュと生成元コミット](identities.json)。旧版の承認は引き継がない。オーナーがこの版の試作を承認し、注文画面で下記を確認する。

## 使用ファイルと数量

各行を別ジョブとする。「Panel by JLCPCB」は No。Gerber ZIP には drill を含む。1シート1枚、PCBA は各2シート。ベア基板の製造最少数・実装数の単位と余りの扱いは画面で確認。独立電源基板0枚。

| 基板 | 発注前レビュー対象の組合せ | 面付け図 | シート（mm） | PCBA |
|---|---|---|---|---|
| 左LED R5D-L | [ZIP](left/left-panel.zip)・[BOM](left/left-panel-BOM.csv)・[CPL](left/left-panel-CPL.csv) | [左](left/panel.svg) | 70 × 96.5 | Standard・上面・2枚 |
| 右LED R5D-R | [ZIP](right/right-panel.zip)・[BOM](right/right-panel-BOM.csv)・[CPL](right/right-panel-CPL.csv) | [右](right/panel.svg) | 70 × 96.5 | Standard・上面・2枚 |
| 制御 | [ZIP](controller/controller-panel.zip)・[BOM](controller/controller-panel-BOM.csv)・[CPL](controller/controller-panel-CPL.csv) | [制御](controller/panel.svg) | 70 × 101.4 | Standard・両面・2枚 |

各ディレクトリの `*-single.zip`・`*-single-BOM.csv`・`*-single-CPL.csv` は単板の照合用。面付け CPL は各シート左上を基準に X 右、Y 上、mm、上面視で表現する。下面も同じ原点で、回転は KiCad の角度。基板間や単板・面付け間でファイルを混ぜない。

## 基板・実装指示

全基板を硬質 FR-4、0.8 mm（±0.1 mm）、ENIG、緑マスク、ビアはテントとする。表裏マスクの開口は Gerber 通り（Do not modify original solder mask size）。左・右は2層、制御は4層で JLC04081H-3313 を明示選択。左の絶縁キー穴は直径1.40 mmの丸い非めっき穴。各単板と面付けの穴・スロットの結果は[読戻し記録](readback.json)にある。

左・右各10点、制御58点を1枚に工場実装し、2台で計156点。全品の必要実装数は[集計](quantities.json)。部品型番、Ref、JLCコードは各 BOM、面と座標は対応する CPL で照合する。部品購入数は在庫・最少購入数・予備で実装数と異なるため、注文画面で別途確認する。

- 部品向きは LED D1–D4 の pin 1 と信号方向、制御 D1/D2 のカソード、D3 の pin 1、U1–U7 の pin 1、J1/J2・SW1 の向きとパッド中心の偏り、裏面部品の回転を配置プレビューで照合。CPL の角度は JLC のライブラリ向きを保証しない。
- 秋月112986（PH-1X10RG(2)）は10極を2本用意し、1本から5極と3極を各1個切り出す。左 J3 は5極を F 面、制御 J5 は3極を B 面から挿入し手はんだ。余りは合計4極。両部品は工場 BOM/CPL から除外した。
- 左 TP1–TP3 は部品非搭載の手はんだランド。制御 TP1–TP5 と左 H1 にも購入部品はない。メス線6本を用意し1台3本とする。[ハーネス図](harness.svg)のランド位置は F 面を正面から見た単板座標。J5 は B 面から確認する。
- 1台につき16→10 IDCケーブル1本と SH4 ストレートケーブル2本。制御 J3 → 左 J1、左 J2 → 右 J1。右 J2 は開放。IDC 赤ストライプを左 J3.1 の −12 V に合わせる。組立支持と挿抜手順は[機構資料](../../../mechanical/leaf-power-r5.md)、購入と手加工は[調達資料](../../../procurement/leaf-power-r5.md)を参照。

## 残る確認

**発注前に必要。** 本版への試作承認、PCBA 各2枚、工場側部品照合・回転プレビュー、C134375 を含む数量・調達経路、3313 の選択可否、左右の2層構成、マスク寸法・最小ウェブ、0.8 mm シートの支持、タブと切離し、制御の両面実装・THT ジャックの受入、合計金額を確認する。認証済み注文画面と工場回答は未確認。承認と確認がそろうまで発注不可。

**初号機の実測。** 組立前に電源の導通・短絡、IDC 逆挿しと1ピッチずれ、絶縁キー・支持部・タブ残りの適合と挿抜荷重、ケーブルを含む実装奥行きを確認。ジャック接点・スイッチ・ファーム波形・熱・光学・CV は #8・#10・#13 の試験条件で記録する。

**量産リリース。** 初号機の結果、変更後の再照合、受入基準に対する資格確認、対象版への別途のリリース判断が必要。

全ファイルの [SHA256SUMS](SHA256SUMS) を確認する。リポジトリ直下の `python3 scripts/r5d_package_verify.py verify` は版と全バイト、`regenerate` は固定 KiCad と Gerbonara で再生成・照合する。
