# 送信側運用実態監査・実装記録

調査日: 2026-12-31
対象ブランチ: work/v2-design-implementation
調査時点のコード・テスト基準: cd0acbc（歴史的スナップショット）
調査時点のローカル全テスト実行証拠: 92b255d（357件成功。CL出典追加、コロン・アポストロフィ・セミコロン・アンダースコア受信登録とnamespace更新後のテストは未実行）
後続実装の検証証拠: ユーザー提供ログでは、2027-01-01に `abcbcf4` のWindows 7 SP1 / Python 3.8.10 / pytest 8.3.5で394件すべて成功（200.96秒）。後続の作業ブランチ変更は文書と旧式サンプル `morse_sound_generator/sample.py` のコメントのみで、実行ロジック・テストファイルは変更されていない。GitHub Actions・実機音声送受信は未実施。

## 判定原則

docs/v2-design.md §4.5を適用する。標準化状態と実運用は別軸であり、未標準化だけを理由に送信候補から除外しない。連続送信形は角括弧付きトークンで明示し、裸の文字列は通常の文字間隔を維持する。受信候補の存在だけで送信対応済みとは扱わない。

## 送信入力契約

| 入力 | 物理符号 | 送信形 | 判定・契約 |
|---|---|---|---|
| [KN] | -.--. | K・N連続 | IARU第4版は多くの運用者が連続KNをプロサインとして扱うと記載。規制当局による標準化とは別属性。 |
| KN | -.- + -. | K/N文字間隔あり | 通常文字列のまま。連続KNへ暗黙変換しない。 |
| [CL] | -.-..-.. | C・L連続 | 第3版・KB6NUに連続CLの根拠。IRA 2014資料・IARU第4版には通常略号CLの運用形。明示トークンで連続形を選べる。 |
| CL | -.-. + .-.. | C/L文字間隔あり | 通常文字列のまま。連続CLへ暗黙変換しない。 |
| [SN] / [VE] | ...-. | 同一連続信号 | Understoodの別表記。和文[ラタ]と同符号だが別意味。裸のSN/VEは通常文字列。 |
| [VA] | ...-.- | 連続信号 | SKの別表記。独立候補にしない。 |
| [KA] | -.-.- | 連続信号 | CTの別表記。独立候補にしない。 |
| + | .-.-. | 単一文字表記 | ARと同じ物理信号。独立候補にしない。 |
| [INT] | ..-.- | 連続信号 | US Army radiotelegraph procedure等にあるInterrogatory。和文ミとの同符号候補を受信側で保持。 |
| [SOS] | ...---... | 連続遭難信号 | PROSIGNではなくDISTRESS_SIGNALとして扱う。裸のSOSは通常のS・O・S文字列。 |
| [AA] | アプリ制御 | 行末制御 | LINE_END_MARKERへ変換する。国際信号の意味と混同しない。 |
| [AA_ALL_AFTER] | .-.- | 連続信号 | All After。行末制御とは別の意味・入力。 |
| [ホレ] / [DO] / [NJ] | -..--- | 連続和文制御 | [ホレ]を正規形とし、DO/NJをWabun送信入力aliasとして受け付ける。 |
| [ラタ] | ...-. | 連続和文制御 | 和文訂正・和文通報終了・欧文復帰の用途。Understoodとは別候補。 |
| × | -..- | Xへ正規化 | ITU-R M.1677-1 §3.2.1に従いXの符号を送る。独立符号を作らない。 |

## 送信経路の実装

- 共通Internationalエンコーダーは [KN]、[CL]、[SN]、[VE]、[INT]、[VA]、[KA]、[SOS]、[AA_ALL_AFTER] を明示トークンとして扱う。
- [SN]と[VE]は同じUnderstood符号へ送る別表記。裸のSN/VEは通常文字列のまま。
- [KN]と[CL]は明示入力時だけ連続送信。裸のKN/CLは文字間隔を保つ。
- [AR]と+、[BT]と=、[SK]と[VA]、[CT]と[KA]は同じ信号の別表記として扱い、意味候補を重複させない。
- International括弧・コロン・アポストロフィ・引用符・@等はINTERNATIONAL_SENDER_EXTENSION_CODESで明示的に符号化し、受信側もINTERNATIONAL_EXTENSION namespaceで候補化する。通常A–Z文字表へ混在させない。
- 旧CLI/GUIの参照用テーブルで誤っていた左括弧(をITU値 -.--. に修正した。右括弧)は -.--.- を維持した。
- 和文[ホレ]・[ラタ]は連続制御信号として送信する。[DO]/[NJ]は[ホレ]のaliasであり、受信候補行を増やさない。
- 受信カタログは同じ物理符号を持つ異なる意味候補を保持する。送信側の明示トークンを理由に受信候補を統合しない。

## 根拠資料と適用範囲

- ITU-R M.1677-1 Annex 1 Part I §1.1.3: International punctuation, brackets, quotation marks, colon, apostrophe, @, plus等の符号値。
- ITU-R M.1677-1 Annex 1 Part I §3.2.1: 乗算記号×はXの符号を送る。
- IARU Ethics and Operating Procedures for the Radio Amateur, 4th Edition §13.2.4 footnote 55: 多くの運用者が連続KNをプロサインとして扱うこと、規制当局による標準化とは別であること。
- IARU Ethics and Operating Procedures for the Radio Amateur, 4th Edition §10.3 / §13.7: CLを局閉鎖の通常略号として掲載し、<SK> CL E E の例で使用する。
- IRA, IARU Region 1 General Conference 2014, paper VA14_C3_40: CLを通常の2文字で送る慣行を提案。IARU公式採択済み勧告ではなく、IRA提出資料として扱う。
- IARU Ethics and Operating Procedures, Third Edition §II.9.3 / §II.9.6、およびKB6NU Prosigns: CLの連続プロサイン形。
- A1 CLUB「CW略符号」: KNを含む運用略号の掲載。HTML抽出では下線表示が保持されない点に留意。
- A1 CLUB「和文符号（イロハ）と欧文(ABC)との対応表」: ルと[KN]の同符号、および和文括弧2種の物理符号。
- A1 CLUB / ICWC / KCJ, CW HANDBOOK 2024, pp.53–55, 94–95, 102: QSO例で[KN]を使用。和文表でルと[KN]、和文括弧の符号を確認。p.102に[DO]の使用例と「本来はホレ」という説明。
- US Army SSTS 56004A, Appendix I / II: AA (All after)・INTの運用信号。INTは明示トークン化したが、使用頻度や地域横断の普及を断定しない。
- HARCMT, Morse Code Chart Rev.4: !、;、&を国際標準外の拡張として記載。
- K3WWP, Morse Code Punctuation: !に複数の符号表記があること、&とAS、$のSX由来符号、;と_の拡張符号を記載する。個別オペレーターのCW punctuation参照資料であり規格資料ではない。
- K3WWP, CW Procedure Signals: ASをWait信号として説明。&の .-... とASの物理符号衝突の確認に使用。
- ITU / IARU / 運用資料の役割は異なる。資料掲載だけで普及率を推定しない。

## International句読点と未採用記号

ITU標準表にある句読点・記号と、ITU標準外の慣用拡張を分離する。

- International送受信経路はITU標準の括弧、コロン、アポストロフィ、引用符、Commercial at等に対応する。これらは通常文字表ではなく、送信側の明示拡張マッピングと受信側のINTERNATIONAL_EXTENSION候補で扱う。ASCII apostropheとright single quotation mark、ASCII double quoteと左右のcurly quotation markはそれぞれ同じITU符号へ正規化する。
- セミコロン ; = -.-.-. とアンダースコア _ = ..--.- はITU標準表にはない慣用拡張。旧CLI/GUIテーブルとの互換性を保つため送受信カタログに登録し、標準化状態は UNSPECIFIED として保持する。標準符号とは区別する。
- 感嘆符 ! はITU標準外。HARCMTは -.-.-- を掲載する一方、K3WWPは -.-.--（Heathkit KW）と旧来の ---.（MN）を記録する。地域・資料による揺れがあるため、現行は未対応。
- アンパサンド & は慣用表で .-... とされるが、ITUのWait信号ASと同一物理符号。通常文のandはES等の通常文字列で表す運用があるため、&をASへ暗黙変換せず、現行は未対応。
- ドル記号 $ はITU標準外。一部の表に ...-..- が載るが、SX由来の非標準表記である。USD等の通貨コードを通常文字列で送る方が明確なため、現行は未対応。
- 未対応記号を無断で別の文字へ正規化せず、UnsupportedMorseCharacterとして拒否する。

## テスト範囲と実行証拠

tests/test_morse_characterization.py等に、括弧のITU値整合、KN/CLの連続形と裸の文字列の区別、SN/VEの同一物理符号、INT、AA All After、和文制御alias等の回帰ケースを追加した。

ユーザー提供ログではWindows 7 / Python 3.8.10 / pytest 8.3.5、コード・テスト基準HEAD 92b255dで357件すべて成功（7.53秒）。この結果はユーザー環境での実行であり、GitHub Actions・GUI手動試験・実機音声試験の成功を意味しない。現行HEAD e9d547cではCLの出典情報とそのテストを追加しているため、追加変更後の全テストは未実行。
