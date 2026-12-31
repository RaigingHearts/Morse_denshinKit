# 特殊信号プリセット実装計画・変更影響マップ

- 文書区分: 2.x 仕様改善台帳・作業4成果物
- 対象ブランチ: `work/v2-design-implementation`
- 基準HEAD: `6c8eadfc9273247629636eab09232a7f8c6bf472`
- 調査日: 2026-12-31
- 前提仕様: [特殊信号プリセット・略語の推奨仕様](signal-preset-recommendations.md)
- 状態: **現行ソース・関連テストの静的再確認を完了。実装タスクと依存関係を整理。実装未着手。**

## 1. 目的と境界

作業3で採用した推奨仕様を、送信トークン、受信候補、GUIプリセット、定型文、回帰テストへ分解する。ここでは変更対象と順序を定義し、実装時に既存契約を壊さないための検証条件を明示する。

本書は実装計画であり、実装許可・実装完了を意味しない。今回の作業ではコード、データセット、GUI、テストを変更していない。pytest、GUI操作、PCM実機試験も実行していない。

## 2. 基準ソースの再確認

基準HEAD `6c8eadfc9273247629636eab09232a7f8c6bf472` の次のファイルを読み直した。

| 層 | 現行ファイル | 現行責務・確認事項 |
|---|---|---|
| 欧文送信トークン | `morse_common.py` | `CONTROL_TOKEN_PATTERNS`に[K]/[BT]/[BK]/[AR]/[HH]/[AA]を登録。角括弧トークンを先に走査し、裸の略号は通常文字として符号化。 |
| 送信モード振分け | `morse_encoding.py` | 全文を選択中の欧文または和文エンコーダーへ振り分ける。文中での文字体系切替はない。 |
| 和文トークン | `morse_wabun_text.py` | [ホレ]/[ラタ]を認識。既存モードの状態を切り替える処理ではない。 |
| 受信符号・分類 | `morse_decoder_codes.py` | `PROSIGN_CODE_DICT`、`PROCEDURAL_SIGNAL_CODE_DICT`、表示値・出典参照を別々に保持。現在はKのみ手順信号。 |
| 受信カタログ構築 | `morse_decoder_catalog.py` | 送信側とは独立した受信辞書から候補を構築し、同一物理符号の候補を統合せず保持。 |
| 候補解決 | `morse_catalog.py` | namespace/profile/stateを用いて候補を抽出。元候補とフィルター後候補を分け、曖昧性を保持。 |
| 受信GUI | `morse_decoader/main.py` | 候補一覧・選択・確定の既存UIを持つ。 |
| GUIプリセット・定型文 | `morse_sound_generator/appconfig.py` | 表示ラベルと挿入文字列を保持。現在の「特殊符号」はAR/BT/BK/SK/VA/KA/Kを裸の文字列で挿入。AS (Wait) は一般略語にある。 |
| プリセット表示・挿入 | `morse_sound_generator/tk_main.py` | `PHRASE_CATEGORIES`の各値をそのままボタンへ割り当て、押下時に入力欄へ挿入。分類・トークン変換を行わない。 |
| 送信タイミング | `morse_timing.py` | 点・線・要素間・文字間・語間のタイミングを共通処理。任意の符号パターンを文字トークン境界で送る。 |

## 3. 変更影響マップ

| ID | 推奨仕様 | 変更対象 | 依存・注意点 | 主な検証 |
|---|---|---|---|---|
| S-01 | [SK]をQSO終了信号として追加 | `morse_common.py`、`morse_decoder_codes.py` | 送信側トークンと受信側候補は別登録。受信分類はPROSIGN。 | [SK]と裸のSKの符号・文字境界差、受信候補・出典 |
| S-02 | [AS]をWait signalとして追加 | `morse_common.py`、`morse_decoder_codes.py`、`morse_decoder_catalog.py` | 受信分類はPROCEDURAL_SIGNAL。和文オと同じ `.-...`。 | AS/オ両候補、和文受信モードでの候補選択 |
| S-03 | [CT]をStarting signalの通称として追加 | `morse_common.py`、`morse_decoder_codes.py`、`morse_decoder_catalog.py` | 受信分類はPROCEDURAL_SIGNAL。和文サと同じ `-.-.-`。ITU掲載名とCT通称を混同しない。 | CT/サ両候補、和文受信モードでの候補選択 |
| S-04 | VA/KAの独立プリセットを廃止 | `morse_sound_generator/appconfig.py` | VA/KAを受信別名や送信トークンとして追加しない。テンプレート中の意味は個別確認。 | プリセット一覧にVA/KAが独立項目として残らない |
| S-05 | Kの表示を送信要求に修正し、必要箇所は[K]挿入 | `morse_sound_generator/appconfig.py` | [K]と通常Kは物理符号同一。明示入力意図と通常文字列の契約は維持。 | ラベル・挿入値、通常Kとの境界 |
| S-06 | BT/AR/BKプリセットを明示トークン化 | `morse_sound_generator/appconfig.py` | 現在の裸のBT/AR/BKは通常文字。BTは[BT]と=の既存同符号・受信時=正規化を維持。BKの承認済み連続形を維持。 | 押下挿入値、送信パターン、受信表示 |
| S-07 | ASを一般略語から特殊信号へ移動 | `morse_sound_generator/appconfig.py` | 通常A/Sを使う別用途がある場合は別項目として明示。 | カテゴリと挿入値の整合 |
| S-08 | KNは通常文字間隔を維持し説明を修正 | `morse_sound_generator/appconfig.py` | [KN]を追加しない。「了解、送れ」という誤説明を改める。 | KNの通常K/N境界、ラベル |
| S-09 | 定型文のAR/BT/K/VAを文脈に応じて修正 | `morse_sound_generator/appconfig.py` | 単純な一括置換は禁止。E Eの意味は未確定のため保持して別途判断。 | 全定型文の期待値・送信モード |
| S-10 | 和文単独テンプレートのホレ/ラタを[ホレ]/[ラタ]に修正 | `morse_sound_generator/appconfig.py` | 和文エンコーダーは角括弧付きだけを制御トークンとして認識。 | 和文テンプレートの符号列 |
| S-11 | 欧文・和文混在テンプレートを送信可能機能として表示しない | `morse_sound_generator/appconfig.py`、必要なら`tk_main.py` | 現行GUIは全項目を無条件でボタン化する。単にラベルを変えるだけでは誤操作を防げない。 | 未対応テンプレートが送信ボタンとして使えないこと |
| S-12 | 既存の受信候補選択動作を維持 | `morse_decoder_catalog.py`、`morse_decoader/main.py` | 新規namespaceを増やす必要はなく、既存PROSIGN/PROCEDURAL_SIGNALを使用。 | AS/CT衝突の候補が消えず、利用者が確定できる |
| S-13 | 登録データとテストを拡充 | `tests/*` | 送信辞書と受信辞書の二重管理をテストで照合。 | 下記テスト計画 |

## 4. 推奨実装順序

### Phase A — 送受信信号登録

1. `morse_common.py`へ[SK]、[AS]、[CT]を追加する。
2. `morse_decoder_codes.py`へSKをPROSIGN、AS/CTをPROCEDURAL_SIGNALとして追加する。
3. 各信号の表示値と`SourceRef`を登録する。ITUの説明語（End of work / Wait / Starting signal）と通称（SK / AS / CT）をソース参照のlocatorで分離する。
4. `morse_decoder_catalog.py`の既存構築処理で新候補が登録されることを確認する。新しいnamespaceや候補優先順位は追加しない。

このPhaseではGUIや定型文を先行変更しない。送信と受信の両辞書が整合してから次へ進む。

### Phase B — プリセットと説明の整合

1. `appconfig.PHRASE_CATEGORIES`の特殊信号プリセットを、推奨ラベルと明示トークン挿入値へ修正する。
2. VA/KAの独立項目を削除し、終了意図をSKへ統合する。CTはStarting signalの通称として表示する。
3. ASを一般略語から特殊信号へ移す。
4. Kを「送信要求 K」とし、挿入値を[K]にする。
5. KNは裸の`KN`を維持し、説明だけを「指定局への送信権移譲」へ改める。
6. カテゴリ分割は必須条件にしない。まず表示・挿入値の正しさを優先する。

### Phase C — 定型文の文脈別修正

1. [K]が必要な送信要求箇所、[BT]が区切りの箇所、[AR]がメッセージ終了の箇所を個別に修正する。
2. QSO終了の意図が明らかな`TU VA`は`TU [SK]`へ修正する。
3. `AR ... TU VA E E`のE Eは変更せず、別途意味が確定してから扱う。
4. 和文単独テンプレート3件の裸のホレ/ラタを[ホレ]/[ラタ]へ修正する。
5. 混在テンプレート4件は送信可能ボタンから外すか、明確に無効化した参考表示へ移す。現行GUIに無効項目の表現がないため、実装前にUI挙動を決める。

### Phase D — 回帰テスト

1. トークン単位の送信契約。
2. 受信カタログ・出典・namespace契約。
3. 和文候補との衝突とGUI候補確定。
4. プリセットの表示文字列と挿入値。
5. 27件の定型文の構文・意味別期待値。
6. 送信タイミング・PCM結合テスト。
7. 全既存テスト実行後、GUI手動確認とWindows 7実機確認を別工程として記録する。

## 5. テスト変更影響マップ

| テストファイル | 追加・修正する検証 |
|---|---|
| `tests/test_bk_prosign_contract.py` | BK契約を維持。SK/AS/CT用の独立した送信トークン契約テストを追加するか、共通トークン契約テストへ整理。 |
| `tests/test_morse_decoder_catalog.py` | SKのPROSIGN登録、AS/CTのPROCEDURAL_SIGNAL登録、SourceRef、通常文字との区別を追加。 |
| `tests/test_morse_catalog.py` | AS/オ、CT/サのoriginal_candidatesとfiltered_candidatesを確認。 |
| `tests/test_decoder_candidate_ui.py` | AS/オ、CT/サの曖昧候補を自動選択せず、利用者の確定操作で選べることを追加。 |
| `tests/test_template_phrase_config.py` | プリセットのラベル・挿入値、VA/KA不在、ASカテゴリ、KNラベル、テンプレート内プレースホルダーを検証。 |
| `tests/test_morse_wabun_text.py` | [ホレ]/[ラタ]を含む和文テンプレート文字列の制御トークン解釈を確認。 |
| `tests/test_morse_timing.py` | 新規トークンの内部要素間隔と前後の文字間隔が標準規則に従うことを確認。 |
| `tests/test_sender_timing_integration.py` | CLI/Tk送信経路で同一の符号列・タイミングイベントになることを確認。 |
| `tests/test_sender_receiver_pcm_integration.py` | AS/CT/SKの送受信PCM結合、和文オ/サの曖昧候補保持を確認。 |
| `tests/test_template_phrase_config.py` | 混在テンプレートが送信可能一覧から除外または無効化されることを検証。 |

`morse_timing.py`は既存の一般トークン境界処理を利用できる見込みであり、信号追加だけを理由にロジック変更を予定しない。テストで標準の3単位文字間隔・7単位語間隔・符号内1単位間隔が崩れることが確認された場合に限り、変更を再検討する。

## 6. 受け入れ条件

- [SK]は`...-.-`として一つの送信トークンになり、受信側でPROSIGN候補として表示される。
- [AS]は`.-...`、[CT]は`-.-.-`として一つの送信トークンになり、受信側でPROCEDURAL_SIGNAL候補として表示される。
- 裸のSK/AS/CTは通常の文字列であり、角括弧付き入力と文字境界・タイミングが異なる。
- ASと和文オ、CTと和文サの候補が同一符号から併存し、受信モード・候補選択で誤って消えない。
- [BT]の受信正規化「=」、[BK]の連続運用形、[K]と通常Kの物理符号同一性を維持する。
- VA/KAを独立した送信プリセット・受信候補として追加しない。
- KNは通常文字間隔のままで、[KN]を追加しない。
- 和文単独テンプレートでは[ホレ]/[ラタ]が制御トークンとして符号化される。
- 混在テンプレートはモード切替実装前に送信可能な機能として表示されない。
- E Eは意味を確定するまで自動削除・変換しない。
- 既存の候補選択UI、送信タイミング、CLI/Tk共通経路を壊さない。

## 7. 実装前に解決するUI上の未確定事項

| 項目 | 現状 | 決める必要があること |
|---|---|---|
| 混在テンプレート4件 | 現在は全テンプレートが押下可能なボタンとして表示される | 送信ボタンから完全に除外するか、参考表示専用の無効状態をGUIに追加するか。単にラベルへ「未対応」と追記するだけでは不十分。 |
| E E | 定型文末尾に現れるが、意図を特定できていない | 意味が確認できるまで文字列を保持する。後続の文面整理時にユーザー意図を確認する。 |
| ASの通常略語用途 | 現行一般略語カテゴリにAS (Wait)が一件ある | ASを連続Wait signal [AS]に移す。通常のA/S二文字略語を使う具体的な定型句が見つかった場合だけ別項目化する。 |
| カテゴリ構成 | 現行GUIはカテゴリ名をそのままLabelFrame見出しにする | Phase Bでは既存構造を維持し、分類再編は別GUI改善として扱う。 |

## 8. 今回の確認範囲と未実施事項

**確認済み（静的ソース読解）**
- 基準HEADの送信・受信辞書、候補カタログ、タイミング層、GUIプリセット・テンプレート、候補選択UI関連ソースを再確認。
- 関連する既存テストの構造と対象を確認。
- 現行GUIがプリセット値をそのまま入力欄へ挿入し、特殊トークン化を行わないことを確認。
- 和文モードが全文単一モードであり、[ホレ]/[ラタ]はモード切替状態機械ではないことを再確認。

**未実施**
- コード・データ・GUI・テスト変更
- pytest実行
- GUI操作・手動送受信
- PCM音声・物理オーディオ試験
- GitHub Actions実行
- PR作成・マージ・main変更

