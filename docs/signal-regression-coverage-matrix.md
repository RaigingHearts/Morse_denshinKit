# 信号・送受信回帰テストカバレッジ表

- 文書区分: 2.x 仕様改善台帳・作業6の設計資料
- 対象リポジトリ: RaigingHearts/Morse_denshinKit
- 対象ブランチ: work/v2-design-implementation
- 対象HEAD: 899402cf48d5a8f8bb4b8d42fe12810c57b76745（本表の作成基準）
- 調査日: 2026-12-31
- 状態: **既存テストの静的対応付け。テスト追加・実行は未実施。**

## 1. この表の読み方

「既存テストあり」は、該当するテスト関数がソース上に存在することを示す。テストを今回実行したという意味ではない。また、テスト名・テスト内容が一部の具体例を扱うことと、登録信号全件を網羅することは別である。

- **データ・字句解析**: 登録符号、別名、通常文字列、角括弧トークンの識別。
- **符号化・時間**: 送信符号列、文字境界、プロサイン内部の連続性、文字間・語間隔。
- **受信候補**: 同一符号の候補を消さずに保持し、namespace/profileを適用する処理。
- **GUI**: CLI/Tk GUI/受信GUIの実際の入口とユーザーによる候補選択。
- **PCM**: 送信タイミングから受信検出・候補表示までの合成信号結合。

## 2. 既存テストの対応

| 対象 | 既存テスト | 確認できる契約 | 残る不足 |
|---|---|---|---|
| 欧文A〜Z・通常数字0〜9 | tests/test_sender_receiver_pcm_integration.py: test_sender_timing_round_trips_full_alphabet_and_digits | 送信タイミングから受信までの全アルファベット・数字の合成PCM往復 | すべての記号・制御トークン・全GUIプリセットを同じテストで検証するものではない |
| 通常句読点 | tests/test_sender_receiver_pcm_integration.py: test_sender_timing_round_trips_supported_punctuation | サポート対象句読点の合成PCM往復 | 受信専用記号、未登録記号、和文との全衝突を網羅しない |
| [AR]・[BT]・[K]・[HH]・[AA]等の明示トークン | tests/test_morse_characterization.py: test_explicit_control_tokens_encode_with_their_boundaries、test_unknown_bracketed_control_token_is_rejected | 登録済み明示トークンの符号化境界、未知トークン拒否 | 各信号の個別のタイミング波形・送受信PCM往復をすべて検証する契約にはなっていない |
| [BT]と= | tests/test_morse_characterization.py: test_equals_and_bt_token_share_one_physical_code; tests/test_morse_decoder_catalog.py: test_bt_is_received_as_equals_not_as_a_second_bt_candidate | 同じ物理符号と受信表示の=正規化 | GUIプリセットの裸のBTが連続信号になることは保証しない |
| [BK]と裸のBK | tests/test_bk_prosign_contract.pyの3テスト | 連続BKトークンと通常B/K二文字の区別、受信BK候補 | 送信タイミングから受信PCMまでの専用往復テストは確認できない |
| [K]と通常K | tests/test_morse_decoder_catalog.py: test_k_signal_remains_ambiguous_with_letter_k | 受信候補として通常Kと手順信号Kを保持 | 送信入力が裸のKか[K]かを波形だけで識別できないことを含む全経路契約はない |
| [AR]と+ | tests/test_morse_decoder_catalog.py: test_ar_signal_remains_ambiguous_with_plus | 同符号の候補保持 | 受信候補の専用GUI選択まで含む信号別PCM往復はない |
| [HH] | tests/test_morse_decoder_catalog.py: test_hh_is_an_eight_dit_receiver_control_candidate | 8短点の受信候補 | 送信トークンからPCM・GUIまでの一連の専用テストは確認できない |
| [AA]・実改行 | tests/test_morse_characterization.py、tests/test_morse_timing.py、tests/test_sender_timing_integration.py、tests/test_sender_receiver_pcm_integration.py | 改行の不可分AA化、内部に文字間隔を入れないタイミング、CLI/Tk GUI一致、PCM往復 | 改行以外の全プロサインに同じ検証があるわけではない |
| 和文文字・正規化・数字・制御 | tests/test_morse_wabun_text.py、tests/test_morse_wabun_amateur.py、tests/test_morse_wabun_abbreviated_numbers.py | 仮名正規化、濁点・半濁点、数字、和文制御、空白、再生シーケンス | 和文基本48字・全記号・全候補衝突を送受信PCMで網羅するものではない |
| 和文括弧衝突 | tests/test_morse_decoder_catalog.pyの括弧関連テスト、tests/test_sender_receiver_pcm_integration.py: test_wabun_parenthesis_collision_remains_ambiguous_after_pcm_decode | 開き・閉じ括弧の受信候補保持と、PCM復号後の曖昧さ | すべての和文・国際衝突に同じPCMテストがあるわけではない |
| 候補カタログの一般契約 | tests/test_morse_catalog.py | 重複符号候補の保持、namespace/profileフィルターと元候補の分離、未知符号 | 全登録エントリーを自動列挙してテストケースへ展開する仕組みは別途必要 |
| 受信候補選択GUI | tests/test_decoder_candidate_ui.py | 曖昧候補の自動確定防止、利用者選択後の再計算、出力、音声不確実性の維持 | 信号全種類の候補を実GUI操作で確認するものではない |
| CLI/Tk GUIの送信経路 | tests/test_sender_timing_integration.py | CLIとGUIの符号化・タイミングイベント一致、和文モード・和文制御の一致 | 全27テンプレートの実入力・全モード・全信号を横断するものではない |
| 定型文設定 | tests/test_template_phrase_config.py | プレースホルダー、動的値、定型文設定の構造 | テンプレート内のAR・BT・BK・VA・KN・ホレ・ラタの意味や期待符号を検証しない |
| 旧式符号表 | tests/test_morse_characterization.py | 旧表同士の一致と括弧割当差の記録 | 旧表を現行送信仕様として保証するテストではない |

## 3. 信号別の不足一覧

| 信号・衝突 | 現行データ状態 | 既存テストの状態 | 追加したい契約 |
|---|---|---|---|
| [AR]／+／和文ン | AR・+・ンの候補あり | ARと+の候補保持あり | 和文モードで3候補が残ること、受信GUIで選択結果が反映されること |
| [BT]／=／和文メ | BTは=へ正規化、メも候補 | BT/=正規化あり | 和文モードでメ候補も保持し、プリセットの裸BTとは異なること |
| [K]／通常K／和文ワ | K・手順信号K・ワの候補あり | Kと通常Kの候補保持あり | 和文モードでワ候補も含めた3候補を維持 |
| AA／和文ロ | AAとロの候補あり | AAの送信・時間・PCMあり | 和文モードでロ候補を含む受信表示と候補選択 |
| -.--.： ( ／和文ル | 両候補あり | 候補保持・PCM曖昧性あり | GUI候補選択を含む一連のテスト |
| -.--.-： ) ／和文（ | 両候補あり | 候補保持あり | PCM・GUI選択を含む一連のテスト |
| .-..-.：引用符／和文） | 両候補あり | カタログ候補テストあり | PCM・GUI選択を含む一連のテスト |
| .-.-.-：.／和文、／拡張。 | 国際記号、和文読点、別プロファイルの句点拡張 | 句読点・和文記号の個別テストあり | 拡張プロファイルの適用範囲と候補表示を固定 |
| -..-.：/／和文モ | 両候補あり | 通常句読点と和文入力の個別テストあり | 同一受信符号の全候補保持テスト |
| -.-.-：ITU Starting signal／和文サ | Starting signalは現行受信カタログ未登録 | 専用候補テストなし | 追加採用を決めた場合にサとの衝突を登録・テスト |
| .-...：ITU Wait／和文オ | Wait信号は現行受信カタログ未登録 | 専用候補テストなし | 追加採用を決めた場合にオとの衝突を登録・テスト |
| [SK]、VA、[KA]、[CT]、[AS]、SN | 未登録候補または表記未確定 | 専用テストなし | 出典・名称・入力表記・受信候補を決定してから追加 |
| [ホレ]・[ラタ] | 和文APPLICATION_CONTROLとして登録 | 正規化・CLI/GUI和文制御のテストあり | 受信候補とモード遷移を別仕様として検証。現状はモード切替なし |

## 4. 次に追加するテスト設計

1. **登録データ駆動テスト**: 正規カタログを走査し、各エントリーのID・符号・namespace・profile・出典を検証する。テストケースを手書きの別一覧に重複定義しない。
2. **入力字句テスト**: [AR]とAR、[BT]とBT、[BK]とBK、[K]とK、[ホレ]とホレを必ず対にして比較する。
3. **タイミング契約テスト**: 連続信号内部に3 ditの文字間隔が入らず、通常略語の各文字間には3 ditが入ることを検証する。
4. **全衝突候補テスト**: 同一符号に属する候補が、欧文・和文・数字略体・手順信号・受信専用記号の各namespace/profileで欠落しないことを検証する。
5. **CLI/Tk GUI統合テスト**: 同じ入力・同じモードで符号化シーケンスとタイミングイベントが一致することを確認する。
6. **送信→PCM→受信→候補GUIテスト**: 少なくとも各衝突グループから代表信号を選び、候補一覧・利用者選択・結果表示まで追跡する。
7. **定型文契約テスト**: 27件すべてを選択モードで符号化し、未対応文字の検出、連続信号と通常略語の差、和文制御表記を検証する。現行機能で送れない混在テンプレートは、未対応状態を明示するテストにする。
8. **実機試験**: Windows 7の実スピーカー・入力デバイスを使う確認を、自動テスト・合成PCM試験とは別の記録として残す。

## 5. 実施状況

- この文書は既存テストを静的に対応付けた設計資料である。
- テストコードの追加・修正、pytest実行、GUI実機操作、物理音声送受信は今回行っていない。
- 既存のユーザー提供325件成功ログは過去の実行結果として扱い、この文書作成時に再実行した結果とはしない。
