# 送信側運用実態監査・実装記録

更新日: 2026-12-31
対象ブランチ: `work/v2-design-implementation`

## 判定原則

`docs/v2-design.md` §4.5 を適用する。標準化状態と実運用は別軸であり、未標準化だけを理由に送信候補から除外しない。連続送信形は角括弧付きトークンで明示し、裸の文字列は通常の文字間隔を維持する。受信候補の存在だけで送信対応済みとは扱わない。

## 送信入力契約と今回の実装

| 入力 | 物理符号 | 送信形 | 判定・契約 |
|---|---|---|---|
| `[KN]` | `-.--.` | K・N連続 | IARU第4版脚注55は多くの運用者が連続KNをプロサインとして扱うと記載し、A1 CLUB資料もKNを運用略号として掲載。明示トークンを追加。 |
| `KN` | `-.-` + `-.` | K/N文字間隔あり | 通常文字列のまま。連続KNへ暗黙変換しない。 |
| `[CL]` | `-.-..-..` | C・L連続 | IARU第3版とKB6NUは連続CLをプロサインとして記載。一方、IARU Region 1勧告等には文字間隔ありの運用形もある。連続形を明示選択可能にし、裸のCLは通常文字列のまま残す。 |
| `CL` | `-.-.` + `.-..` | C/L文字間隔あり | 既存の通常文字列契約を維持。 |
| `[SN]` / `[VE]` | `...-.` | 同一連続信号 | Understoodの別表記。両方を同じ物理信号へ対応させる。受信カタログのUnderstood候補と[ラタ]の意味衝突は維持。 |
| `[VA]` | `...-.-` | SKの別表記 | 既存のSK aliasを送信入力にも適用。 |
| `[KA]` | `-.-.-` | CTの別表記 | 既存のCT aliasを送信入力にも適用。 |
| `+` | `.-.-.` | ARの別表記 | `[AR]` と同じ信号として符号化。独立候補を作らない。 |
| `[INT]` | `..-.-` | 連続信号 | US Army radiotelegraph procedure等の運用資料にあるInterrogatory。和文ミとの同符号候補は受信側で保持。 |
| `[SOS]` | `...---...` | 連続遭難信号 | ProsignではなくDISTRESS_SIGNALとして扱う。裸の `SOS` は通常のS・O・S文字列。 |
| `[AA_ALL_AFTER]` | `.-.-` | All After | `[AA]` のアプリケーション行末制御と意味を分け、別の明示入力として送信する。 |
| `(` | `-.--.` | 単一文字 | ITU-R M.1677-1の左括弧割当て。和文ル・連続KNと同符号であるためInternational送信モードでのみ文字として符号化。 |
| `)` | `-.--.-` | 単一文字 | ITU-R M.1677-1の右括弧割当て。和文始め括弧と同符号であるためInternational送信モードでのみ文字として符号化。 |

## 送信経路上の是正

- 共通Internationalエンコーダーに `[KN]`、`[CL]`、`[SN]`、`[VE]`、`[INT]`、`[VA]`、`[KA]` を登録し、`+` をARの別表記入力として追加した。遭難信号 `[SOS]` はプロサインとは別のDISTRESS_SIGNAL入力として登録した。
- `[SN]` と `[VE]` は同じUnderstood符号へ送る別表記であり、裸の `SN` / `VE` は通常文字列のまま。
- International送信エンコーダーに括弧の明示的な拡張マッピングを追加した。共通A–Z文字表へ括弧を混在させず、和文符号表にも変更を加えない。
- 旧CLI・GUIの参照用テーブルで誤っていた左括弧 `(` を `-.--.` に修正した。右括弧は `-.--.-` を維持した。
- 受信カタログの候補・出典・意味は変更していない。異なる意味の同符号候補を削除・統合していない。

## 根拠資料と適用範囲

- ITU-R M.1677-1 Annex 1 Part I §1.1.3: 左括弧 `-.--.`、右括弧 `-.--.-`。
- IARU Ethics and Operating Procedures for the Radio Amateur, 4th Edition §13.2.4 footnote 55: 多くの運用者が連続KNをプロサインとして扱うこと、規制当局による標準化とは別であること。
- A1 CLUB「CW略符号」: KNを含む運用略号の掲載。下線表示はHTML抽出時に保持されない点に留意。
- A1 CLUB「和文符号（イロハ）と欧文(ABC)との対応表」: `ル` と `[KN]` の同符号、および和文括弧2種の物理符号を確認。
- A1 CLUB / ICWC / KCJ, CW HANDBOOK 2024, pp.53–55, 94–95, 102: 実例の `[KN]` 入力表記と和文符号表を確認。
- IARU Ethics and Operating Procedures, Third Edition §II.9.3 および KB6NU Prosigns: CLの連続プロサイン形。
- IARU Region 1 General Conference 2014, paper VA14_C3_40 (IRA, “Conflicting CW Procedure”): CLを文字間隔ありで送る別運用形。
- US Army SSTS 56004A, Appendix I / II: AA (All after)・INTの運用信号。INTは本実装で明示トークン化したが、使用頻度や地域横断の普及を断定するものではない。
- ITU / IARU / 運用資料の役割は異なる。資料掲載だけで普及率を推定しない。

## テスト範囲

`tests/test_morse_characterization.py` に、括弧のITU値整合、括弧送信符号、KN/CLの連続形と裸の文字列の区別、SN/VEの同一物理符号、INTの符号値を検証する回帰ケースを追加した。

この変更はコード・テストを更新した記録であり、テスト実行済みを意味しない。Windows 7 / Python 3.8.10 のローカル環境での実行確認は別途必要。


## 2026-12-31 International句読点の送信範囲

ITU-R M.1677-1 §1.1.3に掲載される括弧、コロン、アポストロフィ、引用符、Commercial at等は、受信候補の有無だけで送信可否を決めず、International送信拡張として符号化できるようにした。ASCII apostropheとUnicode right single quotation mark、ASCII double quoteと左右のcurly quotation markは、それぞれ同じITU符号へ正規化する。

旧CLI/GUIテーブルが保持していたセミコロン `;` とアンダースコア `_` も送信拡張として維持する。ただし、これらはITU-R M.1677-1 §1.1.3の掲載項目ではない。Morse Code Worldの拡張表等に見られる非ITU punctuation extensionとして区別し、標準化済みの国際句読点と同列に説明しない。`!`、`&`、`$` は今回の根拠範囲では採用せず、未対応文字として拒否する。


## 和文切替信号の別表記入力

`[DO]` と `[NJ]` は、和文切替信号 `[ホレ]` の出典依存別表記としてWabun送信入力でも受け付け、内部正規形・送信カタログは `[ホレ]` に統一する。裸の `DO` / `NJ` はこの入力別名ではなく、Internationalモードでは通常のD/O、N/J文字列として扱う。別名を追加しても受信候補や意味候補は増やさず、既存のDO/NJ provenanceを維持する。


## AAのAll Afterと行末制御の分離

`[AA]` はアプリケーションの行末制御としてLINE_END_MARKERへ変換する。一方、All Afterは同じ物理符号 `.-.-` を持つ別の運用意味であるため、`[AA_ALL_AFTER]` を独立したPROCEDURAL_SIGNAL入力として追加した。受信側の `AA` / `AA_ALL_AFTER` 候補の意味衝突は保持し、送信入力で意味を混同しない。
