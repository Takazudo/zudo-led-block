# A7: continue here

## R5D の再開点（2026-12-02）

初回2台は左・右・制御各2枚、独立電源アダプタ0枚です。R5Dの[次の作業](../../../../doc/src/content/docs/project/next-actions.mdx)、[基板正本](../../electronics/r5d/)、[試作準備 #97](https://github.com/Takazudo/zudo-led-block/issues/97) を参照してください。以下は11月22日までの別版に対する記録です。

## デジタル実装の統合状態（2026-11-22 JST、PR #88）

0.8 mm FR-4 のデジタル設計を PR #88 で統合しました。製造release・発注承認・物理評価ではありません。

- 制御基板 `d83691d6590e013b2a66957b61d76ba2f68bedaaec04789326e1215b2d1bdb2b`（0.8 mm、JLC04081H-3313 の4層、広いGND面なし、局所銅は buck 下の B.Cu /GND 1箇所）。KiCad 10.0.8 で ERC / DRC / 未接続 / parity 0、seed 0 の配線再現一致。リーフ `bcf2e35d767221f5a9db0cd16769a2e503a672f522fd4f32f78012cdeb494cf9`（0.8 mm 2層）。
- CV 基準誤差（85 °C・銅/幅 ×0.8 の角、計算）: LED依存 0.0375 LSB（配分 0.5）、合計 0.369 LSB（配分 1.0）。グラウンド共有源をパッチした場合の基板内上限 0.254 LSB（配分 0.5、ケーブル等は ASSUMED）。基板外の降下は別に実測（#10）。
- 幅は 3HP を採用、2HP は不採用（所見は CAD テストで固定）。A5 と同じ上下エンドキャップは owner 判断（2026-11-22）で維持し、端 LED の遮光推定 20–25 % を CAD テストで固定。
- 治具の段付き先端ピン案は 0.7–0.9 mm で計算上の全制限を満たす（EXPERIMENTAL_CALCULATED_NOT_VALIDATED、ピン改造は未調達）。
- 基準: harness-depth（55 ± 3 mm）と cv-noise は旧受入を引き継がず未決。試作ルート（owner_prototype_route）は新しい identity で BLOCKED。
- 証跡: `engineering/a7/verification/electrical_review.md`、`mechanical/README.md`、`fixture/condition-matrix.json`、`qualification/readiness.json`。

## 現在の次作業（2026-11-22、試作発注レビューパッケージ: #89–#92）

親 #15 の子 T1 #89（注文手順と段階の訂正）、T2 #90（治具候補のデジタル CAD）、T3 #91（調達・工場レビュー入力）、T4 #92（レビューパッケージの固定）で進めます。

- **現行の日付付きセット**は `engineering/a7/jlc-package/package-sets.json` の `current` が指す `jlc-package/review/2026-11-22/`（REVIEW_ONLY_NOT_FOR_ORDER）です。`order/2026-11-13/` は旧基板（controller 1.6 mm、leaf 0.6 mm）の履歴で、アップロードしません。生成器は旧セットを現行にすること、ルート承認なしの PROTOTYPE_UPLOAD_APPROVED、記録済みセットのバイト変更を拒否します。
- **PCB_ORDER の段階で残るもの**: 現在の識別セットと 2 台分に対するオーナーの試作ルート承認（`owner_prototype_route`）、注文画面の確認（`jlc-package/order-form-checklist.md`: 中心・回転、数量、JLC04081H-3313 の明示選択、ENIG・露出銅・mask・tented via、自前パネルの受入）、D3 BAS70-04-7-F（C134375）の在庫不足（2026-11-22 の掲載在庫 1 / 必要 2）への対応、power adapter の表面処理・色・材料（`power-adapter-a5-settings-unspecified`）。
- **BENCH の段階**: 治具の準備と接触（criterion 5）、ハーネス基準（電源ケーブル 55 ± 3 mm、52–58 mm）、CV ノイズ基準、ラック金具、LED タイミング（#13）、実効容量、物理手順。
- **RELEASE の段階**: 物理評価の後の別の製造リリース判断。readiness の 44 ゲートは発注前の作業数ではありません。
- **治具候補（#90）**: 段付き先端ピン案の CAD を保持形状の横に作成（0.7/0.8/0.9 mm で干渉 0）。独立レビューで押さえ板の位置決めが M3 と Ø3.4 の逃げ穴だけで最大 0.4 mm ずれうることが分かり、端の余裕が負になるため `all_digital_checks_met` は false。ダウエル・肩付きねじ等の設計か手順の判断が必要です（BENCH 前の治具作業。PCB 発注は止めない）。
- **調達（#91）**: 2026-11-22 の掲載観測で D3 BAS70-04-7-F（C134375）が在庫 1 / 必要 2。代替は自動選定していません。

## 現行方針: 0.8 mm rigid FR-4 への設計変更（2026-11-17 JST）

親 [#15](https://github.com/Takazudo/zudo-led-block/issues/15) の新しい変更を [#87](https://github.com/Takazudo/zudo-led-block/issues/87) で追跡します。透明PCBをrigid FR-4の代替と考えていましたが、実際は薄いflex PCBだったため、透明PET/FPC案は撤回しました。普通のrigid FR-4基材のくすんだ半透明性を試します。透過率、拡散、実物の見え方は未測定です。

- LED leafとcontrollerは公称 **0.8 mm**。完成板厚の評価範囲は **0.7–0.9 mm**。両面maskは必要箇所以外を開口し、内層も含め広いGND面を撤去します。必要な配線、pad、via、局所銅とmaskの位置・理由を記録し、全銅層と表裏maskのGerberを確認します。
- **2HP（9.8 mm）を優先**して公差・配線・組立条件を評価し、成立根拠を確保できなければ **3HP（14.9 mm）**へ進みます。3HPでも0.8 mm、最小mask、広いGND面なしを維持します。旧「最も厚い成立板」の規則は適用しません。
- 8 RGB LED、左右各4個の独立2stream、共通電流制限VLED、passive CV IN→THRU、MCUのpin/伝達関数/既存mode、前面128.5 mm・cast PMMA 2 mm・奥行30 mm目標、工場実装と完成ケーブルを維持します。
- 新leafの正本はA5外に設けます。旧leaf 0.6 mm、新leaf 0.8 mm、旧controller 1.6 mmを混同しません。leaf積層は0.8×2＋bond 0.1＝**1.70 mm nominal**で、公差・支持・治具・機構・製造入力・プレビューを再検証します。
- この指示は設計方針の承認です。旧PCBのnative PASS、治具PASS、試作ルート承認、`order/2026-11-13/`は旧identityに限る履歴で、新設計に付け替えません。新設計の統合検証と製造releaseは未完了です。

PET供給元への質問は履歴として保管し、現行FR-4案の前提条件・次作業から外します。実機の透過性・熱・電気動作・組立・治具接触・収まりは別の物理作業です。A5は不変、A6 #7 / draft PR #14は保留。発注、supplier連絡、書込み・通電、別deploy、hosting/security設定変更は行いません。

## #87 で実施した順序（完了・履歴。繰り返さない）

PR #88 で 1–5 のデジタル範囲は完了しました。以下は当時の手順の記録です。

1. #87 のbranchでPCB、実stackup、全層GND接続、mask保護領域を確定し、2HP/3HPの選定根拠を記録する。
2. 新leafをnative gate/interfaceに追加し、ERC/parity/DRC/未接続/refill/再生成保護とrouting再現を検証する。旧In1 GND面を前提にした電気レビューは引き継がない。
3. 新PCBから機構・治具を再生成し、荷重・たわみ・接触・支持・干渉を再評価する。電源adapterの変更要否を光路と収まりで判断する。
4. BOM/CPL、panel、Gerber/drill、procurement/readiness、プレビューの全層銅形状とhashを同じ最終版へ揃える。過去の承認の対象を明示する。
5. 独立レビューとcurrent-head CIを完了し、repository policyを満たしたPRをmainへmergeする。発注・物理評価・製造releaseは未実施として残す。

現在の機構入力の根拠は[機構判断記録](../../mechanical/optical-redesign-review.md)を参照してください。0.8 mmの3HPを選定し、adapterはA5原点Z17.4 mmに−4 mmを適用したZ13.4–15.0 mm、spacer4 mm・M2x20・電源cable55±3 mmへ更新しています。最終CAD/製造入力との照合と物理確認は別に残します。

以下は**変更前の旧設計の履歴**です。記述中の「current」「complete」「次作業」「承認」は当時の版に限ります。新設計の状態は上の方針と#87のrevision付き証跡で判断します。

## 旧設計の継続記録（2026-11-13〜16）


Durable hand-off for the A7 structural redesign ([#15](https://github.com/Takazudo/zudo-led-block/issues/15)).
Read this first, then [`evidence-index.md`](evidence-index.md). The Japanese status pages on the docs site
(`doc/src/content/docs/project/a7.mdx`, `next-actions.mdx`) say the same thing for readers.

**A7 is not released for manufacture.** The integrated digital result is on `main`: the reviewed controller schematic,
the routed controller board at revision 2 with SW1 = HX MSK13C02 / C5149819 (board `89310d53…e727`, native gate PASS,
independent layout/electrical re-review with no blocking findings), and a provisional digital mechanical model and front
artwork checked against that board. The first build is two modules (2 controllers, 4 FR-4 LED leaves, 2 power adapters)
on the 3HP working candidate. There is no prototype and no physical measurement. Nothing in A7 is a measured fit, part
approval, fit approval, electrical result or manufacturing approval, and a green CI is none of those either.

## Current pre-order state (2026-11-13)

Each stage below is taken from an existing record; this list does not add a gate or change `--gate`.

1. **Digital implementation: complete.** Schematic, routed board `89310d53…e727` (board-gate step PASS in CI run 43294571723; that run failed in a later export step), mechanical model,
   and the fixture's digital criteria 1–4 with fresh native verification (`fixture/manifest.json`). #16–#19 are closed.
2. **Test-prototype route: approved by the owner and bound to the current identities.** Approved 2026-11-12, re-approved for the
   HX version on 2026-11-13 (PR #79, `qualification/approvals/2026-11-13-owner-prototype-route-hx-switch.md`), and
   re-approved again on 2026-11-13 after #80 (`qualification/approvals/2026-11-13-owner-prototype-route-sourcing-manifest.md`). The approval
   binds the SHA-256 of board, population, schematic, firmware, configuration, mechanical layout, fixture manifest and
   assembly manifest (`qualification/records.json` → `owner_prototype_route.identities`). The sourcing reconciliation (#80)
   changed `procurement/assembly-manifest.json` from `c12c964a…e865` to `557d5e48…502c` (sourcing fields only:
   order_plan line fields and attrition text, population sourcing pointers, the supply-blocker text and three added input hashes; no part, quantity, board or placement change), which unbound the earlier approval. The owner
   re-approved the new identity set (reply "approve", 2026-11-13T19:44:23Z); `records.json` now binds `557d5e48…502c` and
   readiness no longer shows the `owner_prototype_route` gate. The two earlier approval records stay as history.
3. **Panel exports: prepared and verified.** Own repo panels (owner decision `panel-route`). Dated set
   `jlc-package/order/2026-11-13/` exported from `db0ca95` with KiCad 10.0.8: one Gerber zip, BOM and CPL per board type and
   `SHA256SUMS`; `a7_panel.py build` and the single-board export check PASS (`panel-build-summary.json`,
   `single-board-export-summary.json`). Its BOM/CPL equal `jlc-package/panels/` byte for byte.
4. **Order-form review: not done.** From the dated README and `jlc-package/package.json`: placement-preview centroids and
   rotations of controller J1/J2/J5/SW1 and power_adapter J1/J2 (KiCad angles, never checked against JLC's library);
   whether the PCBA quantity counts sheets (2); whether JLC assembles the customer panels (the owner's acceptance in
   `jlc-questions` is not a JLC confirmation); power_adapter base material (FR-4 assumed, not recorded); surface finish;
   and the actual assembly terms (quote, attrition, lead time).
5. **Order: not submitted.** Upload, payment and order are the owner's; the repository has no order record
   (`readiness.json` → `order_submitted: NOT_ESTABLISHED`).
6. **First article and release: open.** PJ-324M terminal 4/5 (pre-order continuity test waived by the owner 2026-11-12,
   `jack-tip-test-waiver`; the waiver does not confirm the pin map), HX MSK13C02 truth table and land fit, fixture
   criterion 5, and the #8/#10/#13 qualification come after the boards exist. A manufacturing release is a separate owner
   approval. `readiness.json` stays BLOCKED because it counts every condition up to that release; it does not mean the
   first prototype boards need all release tests first.

Upload lifecycle: files directly under `jlc-package/` and in `jlc-package/panels/` are generator reference sets and are not
uploaded. The dated `order/<date>/` copy is what the owner uploads for the approved prototype route. Neither is a release.

Sourcing: all 30 fitted identities have dated 2026-11-12 JLC listing observations (`procurement/sourcing-projection.json`):
rendered part pages (10:35–19:56Z) and the parts-API audit (19:09:52Z; the C5149819 row 19:35:14Z), separate reads that disagree on stock for 25
lines. Field meanings, currency and buy quantities are our inference. Lead time, confirmed quote, stock reservation and
assembly acceptance are not obtained for any line. PCM13SMTR (C221842) is retired evidence only.

Optional 2HP, transparent PET, hosting (#11) and the agent-page publication decision (#12) do not block the FR-4 prototype order.

History: the 2026-11-09 preparation package (E1 board/export binding, E2 exact-part sources, E3 fixture study, at that
date carrier-only, E4 procurement ledger, E5 BLOCKED readiness and blank procedures) is integrated into main through PR #44 (2026-11-11).
Its working record is [`order-preparation-checkpoint.md`](order-preparation-checkpoint.md); integration does not
complete the fixture, any physical gate, order eligibility or a manufacturing release.

2026-11-11 (W3): the 19 physical procedures in `qualification/plan.json` now carry inputs, tools, preconditions,
steps, a per-kind record template and acceptance values that `scripts/a7_readiness.py` checks against their source
(fact, design record or quoted text; assumed and inferred values stay labelled). `readiness.json` splits the
blockers into gates classed CLOUD_DIGITAL / OWNER_DECISION / ACCESS_EVIDENCE_HOLD / PHYSICAL_ONLY, and the generated
site page `/docs/project/order-checklist/` lists what only the owner can do and which gate each item clears. Every
procedure is still NOT_MEASURED and the order gate still fails.

## What A7 is

Accepted direction from the owner (2026-11-08):

- Front: the existing illuminated artwork on clear 2 mm cast PMMA (128.5 mm high), plus two front-facing
  3.5 mm CV jacks, IN and THRU. The front switch aperture, MODE label and ON / PGM / CV legends go away;
  the rear-frosted / front-smooth look and the illuminated lettering stay.
- Mode selection moves to a small PCB-side setting switch, used before installation or with the module out.
- Right-angle threaded jack SOFNG PJ-324M (LCSC C22355739), mono CV only, with the controller PCB
  perpendicular to the front so enclosure depth becomes routing area.
- Width: 2HP (9.8 mm) preferred, 3HP (14.9 mm) accepted fallback. Coordinator working decision: 3HP is the
  working candidate, and R2 made it the default of the generated artwork, supports and CAD; the 2HP 0.6 mm-offset
  arrangement stays parameterised and open (worst corner −0.33 / −0.15 mm, reopens on Q1 or Q6 evidence).
- Kept from A5: 30 mm installed depth from the PMMA rear, two independent four-pixel RGB streams, shared
  current-limited LED power, passive CV IN-to-THRU, MCU pin assignments, CV transfer, power/startup
  behaviour, factory assembly with finished plug-in cables.
- Transparent PET FPC is evaluated for the LED leaves only. Controller, power and all jack/switch loads stay
  on rigid FR-4. The A5 FR-4 leaf stays the reference and fallback while PET suitability is open.

## Where each revision stands

| Revision | Location | Status | Use it for |
|---|---|---|---|
| A5 | `engineering/a5/` | Immutable byte-for-byte checkpoint (2026-11-06 JST). Controller placed, unrouted. All ERC/DRC/test results are historical records | the reference netlist, pin assignments, firmware, BOM and evidence A7 builds on |
| A6 | branch `claude/project-thread-391rx3` @ `7e96380`, draft PR [#14](https://github.com/Takazudo/zudo-led-block/pull/14), issue [#7](https://github.com/Takazudo/zudo-led-block/issues/7) | **Held, not merged.** Fixed 8.8 mm controller, placed but unrouted (125 unconnected); automated routing never reached zero | routing-attempt records only. A7 does not complete A6, and A6 work is not counted as A7 progress |
| A7 | `engineering/a7/` | Study, verification foundation, reviewed schematic, routed and reviewed controller board, and provisional digital mechanical model merged; no physical qualification | everything new |

## Task map (epic #15)

| Task | Issue | State on `main` | Where |
|---|---|---|---|
| R1 parts and dimension study | [#16](https://github.com/Takazudo/zudo-led-block/issues/16) | merged in PR #23 (`54bda11`), issue closed | `study/`, `evidence/`, `pet-fpc.md`, `open-questions.md`, `.claude/skills/component-a7-*` |
| R2 mechanical model and artwork | [#17](https://github.com/Takazudo/zudo-led-block/issues/17) | merged in PR [#25](https://github.com/Takazudo/zudo-led-block/pull/25) (`64bd3b7`), the harness follow-up PR [#27](https://github.com/Takazudo/zudo-led-block/pull/27) (`d27f578`), PR #29, and the placement checks against R4's board PRs #31–#33 (`dd45ed5`) and #38 (`2a76cae`, revision 2), and the PET versus FR-4 leaf comparison PR [#35](https://github.com/Takazudo/zudo-led-block/pull/35) (`1b9d02d`); provisional digital study; issue closed after the digital scope (2HP stays an optional separate decision) | `mechanical/`, `front_panel/`, `scripts/a7_mechanical_layout.py` |
| R3 native verification foundation | [#18](https://github.com/Takazudo/zudo-led-block/issues/18) | merged in PR #22 (`02992fa`), issue closed | `verification/`, `scripts/native_gate/` |
| R4 schematic, placement, routing | [#19](https://github.com/Takazudo/zudo-led-block/issues/19) | schematic merged in PR [#24](https://github.com/Takazudo/zudo-led-block/pull/24) (`5f6865b`); routed board merged in PR [#30](https://github.com/Takazudo/zudo-led-block/pull/30) (`eb8adeb`, revision 1, board `ec810aec…74f2`), revision 2 in PR [#37](https://github.com/Takazudo/zudo-led-block/pull/37) (`edf98c2`, board `4453f818…628e`, gate PASS, re-review with no blocking findings); SW1 part fields in #77 (board `89310d53…e727`); issue closed after the digital scope, physical gates continue in #8/#10/#13 | `electronics/`, `verification/`, `scripts/a7_electronics.py`, `scripts/a7_board.py`, `scripts/a7_route.py` |
| R5 docs, status, continuation | [#20](https://github.com/Takazudo/zudo-led-block/issues/20) | this document; reflects the integrated digital result and the 2026-11-13 pre-order state | `docs/continuation/`, Japanese site pages |
| Sourcing projection | [#80](https://github.com/Takazudo/zudo-led-block/issues/80) | dated observations for all 30 fitted identities | `procurement/sourcing-projection.json`, `scripts/a7_procurement.py` |

The A5 component catalog (30 identities) merged in PR #21 (`20b2f8f`); issue
[#9](https://github.com/Takazudo/zudo-led-block/issues/9) stays open for manufacturer sources that could not be
retrieved.

## Done (digital)

### Board revision history

| Revision | Board SHA-256 | Merged | What changed | Review |
|---|---|---|---|---|
| 1 | `ec810aecd9e67e2806f8886e43f3944bf35c1051dcc4a52f23332216025e74f2` | PR #30, `eb8adeb` | first placement and routing | requested changes on `493155e`, approved on `e2a2219`; four non-blocking polish items left |
| 2 | `4453f818ede1e6d6c56e45ef43aa6faecb90990f3755f82c6d752258cd4d628e` | PR #37, `edf98c2` (head `ae5aa3c`) | the four polish items, PTH-to-track 0.35 mm rule and control, 1 nm courtyard comparison | requested changes on `eb5d833` (no gate run on that head), no blocking findings on `ae5aa3c` |
| 2, SW1 part fields (current) | `89310d539b3c28096775cee821e46c14fdba42a87809c82f1fd7f0751704e727` | #77 | SW1 MPN / LCSC properties changed to HX MSK13C02 / C5149819; footprint, copper and placement unchanged | board gate PASS in CI run 43294571723 on `8e71317`; independent review on the #77 PR |

- **Current board (revision 2 + SW1 part fields).** `electronics/controller/controller.kicad_pcb` (`89310d53…e727`),
  16.2 × 62.9 mm, 4 layers, 1.6 mm, In1 solid GND. Fresh KiCad 10.0.8 board-gate step PASS on it in CI run 43294571723 (`8e71317`; the run itself failed later in the JLC export step).
  Historical: revision 2 as merged (`4453f818…628e`) passed in run 42503602665 on `ae5aa3c` (main runs 42503992506 on
  `edf98c2` and 42504705390 on `8bd064b`): ERC 0, parity 0, DRC 0, unconnected 0, zone refill identical, regeneration
  preserves the board, every negative control detected.
- **Polish items applied:** C11 1.53 mm from U6.5 (was 5.8); GND vias at U7.2 / C17.2 0.52 / 0.66 mm (was 1.5–2);
  C15 1.8 mm from U4.1 (nearest +5 V cap was C2 at 4.1); CV_FILTER all on F.Cu, nearest same-layer VLED 3.65 mm
  (was about 0.9). Dispositions in `verification/interface_review.md`.
- **Minor couplings from the `eb5d833` re-review (non-blocking, carried over on `ae5aa3c`):** CV_ADC beside SWCLK for 1.0 mm on one layer; CV_THRU on In2 beside
  DATA_L_3V3 and SWDIO. Watch DATA_L coupling in bench CV-noise tests (#10).
- **Rule delta:** vias 0.6/0.3 → 0.5/0.2 mm and the board-wide minimum through-hole diameter 0.3 → 0.2 mm (U1 QFN28 and
  U5 VSSOP-8 fan-out), recorded as `native_gate.json` → `design_rule_delta`, backed by
  `verification/fab/jlcpcb_capabilities.json` (URL, retrieval SHA-256, quoted rows: multilayer min 0.15 hole / 0.25 via,
  preferred min hole 0.2). Since revision 2 also the stricter-only custom rule `a7_pth_to_track` (0.35 mm PTH drill to
  another net's track, JLCPCB recommended; `controller.kicad_dru`), proved each run by `control_pth_to_track`; the
  board's closest is 0.386 mm. Track width, clearances, annular ring 0.15 mm and layer count are A5's.
- **Router reproducibility in CI (PR #39):** every native CI job runs `scripts/a7_route_check.py`. It rebuilds the
  staging board from the committed placement, re-runs `a7_route.py --seed 0` (numpy pinned with hashes in
  `scripts/requirements-router.txt`), requires a byte-identical `verification/routing/route_proposal_seed0.json`,
  and requires the authoritative board's tracks and vias to equal the proposal at 1 nm. The same PR makes the
  `rule_squeeze` control require its rule name and pad in the native report. The `--review-aid` Gerber / drill /
  position artifact is **not a release output** and must not be ordered from. First passed on main in run 42504705390 (`8bd064b`). PR #40 (`4b00448`) hardens it: a proposal with failed nets,
  or a board or proposal with no tracks or vias, now fails (no empty-equals-empty pass); the summary is kept in the
  `native-infrastructure-evidence` artifact; the review aid drops the Gerber job file so it cannot be bulk-uploaded.
- **R2 fit checks:** `mechanical/r4-placement-check.json` compares R4's routed export with the envelopes (revision 1
  in PR #33, revision 2 in PR #38): outline matches, fixed parts (J1 / J2 axis and all pins, J3, J5, SW1) in
  position, no origin or pad centre in a foreign keep-out, solder face only resistors and test pads (≤ 0.6 mm).
  Courtyards, pad extents, heights and copper are outside that check (they are R4's DRC). The board is 1.6 mm, i.e.
  the 3HP working candidate; 2HP would need a 0.8 mm board and new routing.
- **LED leaf comparison (PR #35, `1b9d02d`):** FR-4 stays the default and fallback. A clear PET leaf is feasible on
  paper only as two 0.14 mm films on OCA either side of a clear 0.8 mm PC carrier (1.28 mm, FR-4 1.30; positions move
  0.01 mm). It is 8–37× less stiff (worst-case buckling about 8 N under the SH push, FR-4 about 300 N); the film alone
  buckles at about 0.07 N. New open items Q11a (carrier lamination supplier), Q11b (unmating pull and peel), Q11c
  (2HP with PET). `mechanical/README.md`, `layout.md`, `layout.json` → `leaf_comparison`, `exports/3hp_pet/`.
- **PET leaf electrical profile and check (PR #42, `355999a`):** `verification/pet_leaf/` (`profile.json`, README) and
  `scripts/a7_pet_leaf_check.py`, run in every native CI job against a copy of the A5 leaf board (`6244280c…`).
  PASS: interface (J3 and both SH4 harnesses reach both four-pixel chains), mechanical (R2's PET export), all pads
  SMD on F.Cu, and on 2-layer film rules the tracks, clearances, 0.6/0.3 vias and 0.3 mm copper-to-edge. NOT_MET:
  1-layer copper (all five data nets use B.Cu and 11 vias, Q11d) and coverlay bridges (0.2 mm against JLC's 0.5 mm
  minimum, Q11f). Whether JLC plates vias on 2-layer clear PET is not stated (Q11e); a 2-layer stack is 1.48 mm with
  about 0.06 mm per side in the cap slot (R2 to re-check). The VLED + GND drop is an upper bound only (about 335 /
  224 / 115 mV at 12 / 18 / 35 µm copper with the TPS2552 worst-case 0.435 A in series through every segment).
  Q11d–Q11f block the PET variant only. `CHECKED` is not a PET approval; FR-4 stays the default.
- **R2 mechanical (PR #25, #27, #29):** 3HP FEASIBLE ON PAPER and the default; 2HP open (worst corner −0.33 / −0.15 mm).
  Jacks at Y 84.3 / 99.3 in 0.5 mm rear pockets; A5 adapter 2.0 mm forward with an M2x18 top-cap screw; power cable
  requirement from `mechanical/layout.json` → `power_cable_requirement` (currently 57 ± 3 mm, ±3 ASSUMED).
- **R4 schematic (PR #24):** J1, J2 and SW1 replaced; every other part and net unchanged from A5.

## Next actions, in order

The stage list at the top is the current state. `qualification/readiness.json` reports BLOCKED. Any later board change
re-runs the gate, independent review and R2 fit check.

1. **Owner actions before ordering:** review the
   JLC order form (stage 4), then order. Choose the fabricator for the four fixture FR-4 plates (the proposed fixture
   hardware is already accepted).
2. **First-article and physical gates:** PJ-324M pin functions by TS / TRS continuity (Q2, waived before ordering, done on
   the assembled boards), slot sizes (Q3, the board still uses ASSUMED 1.6 × 0.8 mm slots), axis height (Q1, INFERRED),
   HX MSK13C02 truth table and land fit (Q10, switch-fit), fixture criterion 5. The optional 2HP and PET decisions do not
   block FR-4 preparation.
3. **External evidence** listed in `../../open-questions.md` (Q0–Q11 and Q11a–Q11f; Q12 is decided). The JLC PET questions 1–9 remain
   drafted (`../../pet-fpc.md`; 8 and 9 are Q11e and Q11f). Other questions are now drafted in
   `../../qualification/supplier-questions.md`; all are **not sent**. Sending supplier messages is
   outside the current authorisation.
4. **Physical qualification** with [#8](https://github.com/Takazudo/zudo-led-block/issues/8) (harness, power cable,
   fit, PETG), [#10](https://github.com/Takazudo/zudo-led-block/issues/10) (power / CV / firmware / optical / thermal /
   load, manufacturing files, CV noise with DATA_L coupling, and if PET is pursued the SH mating / unmating force
   and lit appearance) and [#13](https://github.com/Takazudo/zudo-led-block/issues/13) (WS2812B T1L timing).
5. **Manufacturing release** is a separate owner decision after qualification and outside the current authorisation.

## Blockers

| Blocker | Blocks | Needs | Tracked in |
|---|---|---|---|
| Order-form checks not done (centroids / rotations, PCBA sheet unit, customer-panel acceptance, base material, finish, assembly terms) | ordering | owner review on the JLC form | `jlc-package/order/2026-11-13/README.md` |
| No manufacturing release package or approval | manufacturing | qualification, then an owner release decision (out of scope) | #10 |
| Board is 1.6 mm (3HP only) | an optional 2HP build | owner 2HP decision, then a 0.8 mm board and new routing | optional |
| 2HP unresolved at the worst corner | optional width choice | Q1 axis height or Q6 trim evidence (break-even values in `mechanical/layout.md`) | optional |
| A7 power cable 57 ± 3 mm (±3 ASSUMED), not routed or measured | power harness | cable sourcing and measurement | #8 |
| Adapter boss and M2x18 clamp load not analysed | adapter retention | analysis and printed part | #8 |
| PJ-324M axis height only inferred (≈3.0, band 2.6–3.4) | 2HP lead-side margin | dimensioned drawing, 3D model or measured part | Q1 |
| PJ-324M pin functions inferred | CV_THRU vs GND mapping | first-article continuity test with TS and TRS plugs (pre-order test waived 2026-11-12; the waiver is not a confirmation) | Q2, #10 |
| PJ-324M hole sizes not on the drawing | footprint (routed board uses ASSUMED slots) | supplier CAD inspected; maker slot/lead tolerances or measured part still needed | Q3 |
| Nut supply and fit unknown | front retention | supplier answer or part | Q4 |
| HX MSK13C02 truth table and land / peg fit unconfirmed (dated JLC stock 4561 on 2026-11-12, not reserved) | side switch fit | first-article switch-fit check | Q10 |
| SOFNG primary drawing unavailable; PCM primary recovered | unsupported jack drawing facts | exact SOFNG document or measured evidence | Q0 |
| PET FPC process answers missing | optional transparent LED leaf | JLC written answers (questions not sent) | Q11 |
| No supplier for laminating the PC carrier with OCA after reflow | building a PET leaf at all | supplier and process | Q11a |
| SH unmating pull and pad / OCA peel strength unsourced | PET leaf connector retention | force data and a physical test | Q11b, #10 |
| 1-layer PET film cannot carry the A5 leaf copper | PET variant only | a new single-layer leaf layout or the 2-layer film | Q11d |
| 2-layer clear PET plated vias not stated by JLC; PTH ring 0.18 mm may apply to vias (A5 vias have 0.15 mm) | PET variant only | JLC answer (not sent) | Q11e |
| Coverlay bridges 0.2 mm, JLC minimum 0.5 mm | PET variant only (SMT bridging risk) | JLC answer on bridge-less openings or a clear solder mask | Q11f |
| PET leaf built for 3HP only | 2HP with PET | 2HP decision first (X stack differs by 0.02 mm, so 3HP carries over) | Q11c |
| No physical prototype | every fit, electrical, optical, thermal result | the ordered prototype boards | #8, #10 |
| Agent-instruction pages on the site | publication scope | owner decision | #12 |

## Rules that do not change

- Never edit, regenerate or reformat `engineering/a5/`. Run
  `python3 scripts/verify_seed.py --manifest provenance/seed-manifest.json --repo .` before and after.
- Never hand-edit generated files: `doc/src/content/docs/components/`, the `scripts/a5_site.py` outputs,
  `engineering/a7/study/results.json` / `report.md`, and electronics paths explicitly classed derived in
  `verification/source_authority.json`. The routed controller PCB is authoritative; normal generation never writes it.
  Electronics README and reviewed records are authored, not generator output.
- A7 catalog lines use `line-a7-` IDs and `component-a7-` owner bundles; they never count toward the A5
  30 / 71 / 81 reconciliation.
- Keep facts that were not verified at their real state (`UNVERIFIED`, `UNSOURCED`, `NEEDS BENCH`, `INFERRED`,
  `ASSUMED`). Missing evidence is not proof of infeasibility; record it as open.
- Production hosting stays off (`CLOUDFLARE_DEPLOY_ENABLED` is not set). Manufacturing release, purchasing,
  supplier messages, printing and flashing are outside the current authorisation.

## Checks to run

```sh
python3 scripts/verify_seed.py --manifest provenance/seed-manifest.json --repo .
pnpm circuit:check && pnpm a5:check
python3 scripts/a7_dimension_study.py --check
python3 scripts/a7_electronics.py generate --check
python3 -m unittest scripts/tests/test_a7_r1_study.py
python3 scripts/a7_schematic_check.py --out <empty dir outside the repo>   # needs Docker
python3 -m unittest discover -s scripts/tests -p 'test_native_*.py'
pnpm build && pnpm check && pnpm check:site && pnpm test:browser
```

**Browser smoke startup (PR #67).** The docs job's "Framework check-browser" step used to fail about 0.4 s in with
`Error: Chrome page target was not available`, because `@takazudo/zudo-circuit-doc@0.3.0` `lib/browser-smoke/chrome.js`
read Chrome's page target once. PR #67 installed a pnpm patch (`patches/@takazudo__zudo-circuit-doc@0.3.0.patch`,
registered in `pnpm-workspace.yaml` → `patchedDependencies`) that polls `/json/list` for up to 10 s and fails at once if
Chrome exits. It is not a retry wrapper or `continue-on-error`. Maintenance: the patch is pinned to 0.3.0; when the
dependency is bumped, check that the patch still applies and drop it once an upstream release carries the fix
(`ZUDO_DEPS_PINS.md`).

ローカルKiCadへ進む際は [固定入力と実行手順](local-kicad-handoff.md) を使用してください。Cloudの成果と未取得native/物理証跡を分離しています。
