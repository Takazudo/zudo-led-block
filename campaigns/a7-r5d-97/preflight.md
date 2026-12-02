# R5D 初回試作2台の検証開始点

2026-12-02 UTC。親 [#15](https://github.com/Takazudo/zudo-led-block/issues/15)、設計 [#96](https://github.com/Takazudo/zudo-led-block/issues/96)、製造ファイル・発注前照合 [#97](https://github.com/Takazudo/zudo-led-block/issues/97)。統合担当が GitHub への書き込みと CI を管理し、設計・製造・機構・依存更新の作業木を分離した。レビュー担当は読み取り専用。

| 対象 | 開始時点 |
|---|---|
| main | 7ae1990efa284b71005ac457ac4089582846d94c |
| R5D | 57e5d62aee2bcdf2a9896747f6e3428ef5b79ba3、main より14コミット先、42ファイル差分 |
| ローカル | 対象の既存チェックアウトを検出せず、新規取得した作業木に未コミット変更なし |
| GitHub | open Issue #7、#8、#9、#10、#12、#13、#15、#96。open PR 0件 |
| A5 | seed 786ファイル、83,093,114バイト一致。a5:check 合格 |
| 回路資料 | circuit:check 合格、manual inventory 33行。配置74件は未照合、CAD無効による pin-asset は SKIP |
| KiCad | ホスト9.0.2。基板検査はリポジトリ指定の Linux/amd64 10.0.8 イメージを使用 |
| Cloud | 4 CPU 相当の cgroup quota、16 GiB cgroup上限、開始時の作業ディスク空き約30 GiB。Actions は当該リポジトリの通常 PR CI を利用 |

試作の内訳は左・右・制御を各2枚、独立アダプタ0枚。既存の回路・物理評価・承認記録は元の版に属する。発注・決済・サプライヤーへの送信は対象外。
