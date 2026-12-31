# 外部公開資料に基づくモールス符号参照台帳・横断クロスウォーク

- 確認日: 2026-12-31
- 対象ブランチ: `work/v2-design-implementation`
- 作成時の基準HEAD: `c3dc8722a96a86fde9c14c680427b061bab0cb7e`
- 現行コード・テスト基準: `d139d38`。
- ローカル全テスト実行証拠: `92b255d` で357件成功。以後のCL出典追加、Internationalコロン・アポストロフィ受信登録、namespace更新は未実行。
- 関連設計: `docs/v2-design.md`
- 和文8資料の全行照合: `docs/eight-source-morse-crosscheck.md`
- 文書区分: 外部公開資料の参照・出典台帳
- 状態: 出典・設計・現行実装の追跡台帳。調査時点の履歴記録と現行実装状態を区別して記載する。

## 1. 目的と適用範囲

本書は、公開されている規格・団体資料・運用資料・学習資料・符号表を照合し、Morse_denshinKit 2.x の符号データと設計判断を追跡可能にするための参照台帳である。

今回の調査では40件を超える公開ページ・PDF等を確認した。ただし、インターネット上の全サイトを網羅したと保証するものではない。検索で発見できた資料を対象に、発行主体、資料の目的、原典との関係、掲載値、記述の明確さを評価した。

本書では次を区別する。

1. **規格・公的資料**: ITU等が発行する規格・勧告や法令。
2. **団体・運用資料**: IARU、JARL、アマチュア無線クラブ等が示す運用・学習上の説明。
3. **二次的な符号表・学習サイト**: 便利な一覧だが、誤植・転記誤り・旧版・独自拡張を含み得る。
4. **現行コードの事実**: 調査時点の実装に登録されている値・プロファイル・処理。
5. **承認済み設計**: 採用方針として合意済みだが、コード反映済みとは限らない事項。
6. **未解決・要確認**: 公開資料間の不一致、原資料未確認、または実装契約との不整合。

掲載件数の多数決で標準性を決めない。法令表を転載した複数サイトを、独立した複数のアマチュア運用根拠として数えない。

## 2. 出典レジストリ

### 2.1 規格・団体資料

| ID | 発行主体・資料 | URL | 日付・版 | 位置付け・今回の用途 |
|---|---|---|---|---|
| S-ITU-01 | ITU-R Recommendation M.1677-1, *International Morse code* | https://www.itu.int/rec/R-REC-M.1677-1-200910-I/en | 2009-10、ITUページでIn force | 国際モールス文字・記号・運用規定の最優先参照。A-Z、0-9、国際句読点・手順信号の確認に用いる。 |
| S-IARU-01 | IARU, *Ethics and Operating Procedures for the Radio Amateur*, 4th Edition Revision 4.2.0 | https://www.iaru-r1.org/wp-content/uploads/2026/07/IARU-Ethics-and-Operating-Procedures-for-the-Radio-Amateur-4th-Ed-v4.2.0_F.pdf | 2026年、4th Edition Revision 4.2.0 | IARU Region 1の現行運用ガイド。KNの連続送信慣行と規制上の標準化注記、BKの分類、CLの通常略号としての用法を確認。規制文書ではない。 |
| S-IARU-02 | IARU, *Ethics and Operating Procedures for the Radio Amateur*, Third Edition | https://www.iaru-r1.org/wp-content/uploads/2021/01/Eth-operating-IARU-ENGLISH-version3-2010-amended-2021.pdf | 第3版、2010年版・2021年改訂PDF | §II.9.3でAR/AS/CL/SK/HHをプロサインとして列挙。CLの連続送信形を扱う運用ガイド。 |
| S-IARU-03 | IRA, *Conflicting CW Procedure*, IARU Region 1 General Conference 2014, paper VA14_C3_40 | https://www.ira.is/wp-content/uploads/2017/07/VA14_C3_40-IRA-Conflicting-CW-Procedure.pdf | 2014年、IARU Region 1会議提出資料 | IRAが提出した立場表明・勧告案。CLを2文字で送る慣行、KNを一つのシンボルとして送る慣行を併記する。IARUの採択済み勧告・規制機関の規則とは扱わない。 |
| S-A1-01 | A1 CLUB, 和文モールス符号表 | https://a1club.org/wabun/wabun.html | ウェブページ。ページ上で固定版番号を確認できず | アマチュア無線クラブの和文符号表。和文48字の主要な実装転記元。 |
| S-A1-02 | A1 CLUB, モールス通信への誘い | https://a1club.org/info/Invitation_to_CW.pdf | PDF | 和文・欧文の対応、通常数字、符号の構成・間隔に関する補助資料。 |
| S-A1-03 | A1 CLUB, 和文練習：[ホレ]と[ラタ] | https://a1club.org/info/wabun/rensyu.html | ウェブページ | ホレを和文本文開始、ラタを訂正符号と説明し、アマチュア運用での欧文・和文切替前置にも言及。 |
| S-A1-04 | A1 CLUB / ICWC / KCJ, CW HANDBOOK 2024, C3 和文モールス符号 | https://a1club.org/info/CWHANDBOOK2024.pdf#page=95 | 2024年版ハンドブック、C3 | PDF抽出時に複数列・改行の再構成が必要。行列を再構成すると和文48字と括弧等の符号値はA1 CLUBウェブ表と一致。ウェブ表とは別の資料として運用例・表記も参照する。 |
| S-A1-05 | A1 CLUB, CW略符号 | https://a1club.org/info/abbreviation.htm | ウェブページ | 下線付き略号は続けて送信するという凡例、KN等のアマチュア運用略号の送信形態を確認。 |
| S-KB6NU-01 | KB6NU, *CW Geek’s Guide to Having Fun With Morse Code: Prosigns* | https://www.kb6nu.com/cw-geeks-no-nonsense-guide-to-having-fun-with-morse-code-prosigns/ | 2014年 | AR/AS/BK/CL/SK/VE等のアマチュア運用上のプロサイン説明。二次的な運用・学習資料。 |
| S-JARL-01 | JARL 2017 和文モールス資料 | 既存の `docs/eight-source-morse-crosscheck.md` に記録した原資料リンクを参照 | 2017年資料 | 和文48字の照合。PDF抽出テキストだけでなく表の視覚的な行対応も確認した。 |

### 2.2 参考となる二次資料・学習サイト

| ID | 資料 | URL | 用途・留意点 |
|---|---|---|---|
| S-MCW-01 | Morse Code World, International Morse Code | https://morsecode.world/international/morse2.html | 国際符号とプロサイン表記・間隔の学習用資料。ITUを一次参照とする。 |
| S-MCW-02 | Morse Code World, CW QSO Formats and Conventions | https://morsecode.world/qso-formats.html | IARU第4版のKN・BKに関する記述を解説。 |
| S-MCWK-01 | Morse Code Works, Japanese Morse Code Translator | https://morsecodeworks.com/japanese-morse-code-translator/ | 和文48字・句読点の掲載値を確認。句点「。」を独立掲載するが、その値は他資料と一致しない。 |
| S-MCWK-02 | Morse Code Works, 日本語版トップ | https://morsecodeworks.com/ja/ | 和文48字と記号の一覧。和文表の由来説明も併せて確認。 |
| S-HARC-01 | HARCMT, Morse Code Chart Rev.4 | https://harcmt.org/wp-content/uploads/harc-ref/cw-morse-code-chart-rev4.pdf | 学習用チャート。開き括弧とKNの同一性を説明する一方、KN欄の符号表記に誤記とみられる箇所がある。 |
| S-K3WWP-01 | K3WWP, Morse Code Punctuation | https://k3wwp.com/cw_ss_list_punc.html | 個人運用者のCW句読点一覧。セミコロン、アンダースコア、ドル記号、感嘆符等の拡張符号と、感嘆符の複数表記・曖昧さを確認。規格資料ではない。 |
| S-CROM-01 | Cromwell International, Morse Code | https://cromwell-intl.com/radio/morse-code.html | 欧文・和文・DO/SNの切替説明を確認。和文表の独立した標準根拠とはみなさない。 |
| S-MCODES-01 | MorseCodes.org, Morse Code Chart | https://morsecodes.org/morse-code-chart.pdf | 国際句点を `.-.-.` と誤掲載。ITUの `.-.-.-` と照合する誤記例。 |
| S-MCN-01 | MorseCodeNow, Morse Code Chart | https://morsecodenow.com/chart | 国際句点を `.-.-.` と誤掲載するページがある。一方、同サイトの句読点解説はITU値 `.-.-.-` を掲載しており、サイト内資料間でも差がある。 |
| S-MCODER-01 | MorseCoder, Morse Code Reference Chart | https://morsecoder.us/downloads/morse-code-chart-a4.pdf | 国際句点を `.-.-.` と誤掲載。ITUを出典と掲げることと個別値の正しさは別に検証する。 |
| S-MCN-02 | MorseCodeNow, Morse Code Punctuation | https://morsecodenow.com/morse-code-punctuation | 国際句点 `.-.-.-` 等をITU値として掲載。句点の誤記例との対照資料。 |
| S-POT-01 | Potamo, モールス | https://potamo.net/morse | 和文、数字略体、句読点の掲載状況を確認。法令表由来の説明がある項目は独立したアマチュア根拠に数えない。 |

和文基本48字の8資料比較の対象、各資料の法令表依存関係、通常数字・略体数字・句読点の資料別掲載値は `docs/eight-source-morse-crosscheck.md` に保持する。本書は同表を重複転記せず、そこから得られた横断的な判断・衝突・未解決点をまとめる。

## 3. 符号体系ごとの照合結果

### 3.1 国際モールス

- A-Zと通常数字0-9の現行割当てはITU-R M.1677-1および主要な学習資料と一致する。
- 現行International送信経路はITU-R M.1677-1 §1.1.3の句読点・記号を共通文字表または明示拡張表で送信する。`.`, `,`, `?`, `-`, `/`, `(`, `)`, `:`, apostrophe, quotation marks, `=`, `+`, `@` を含む。`×` はITU §3.2.1に従いXへ正規化する。
- `:`, apostrophe, parentheses, quotation marks, `@` は `INTERNATIONAL_SENDER_EXTENSION_CODES` に含まれ、受信カタログにも `INTERNATIONAL_EXTENSION` namespaceで登録。ASCII apostropheを正規表記、right single quotation markをaliasとする。
- アクセント付きe `..-..` はInternational受信専用候補で、通常A–Z送信表には加えない。
- セミコロン `;` とアンダースコア `_` はITU標準外の慣用拡張として送信互換性を維持する。`!`、`&`、`# 外部公開資料に基づくモールス符号参照台帳・横断クロスウォーク

- 確認日: 2026-12-31
- 対象ブランチ: `work/v2-design-implementation`
- 作成時の基準HEAD: `c3dc8722a96a86fde9c14c680427b061bab0cb7e`
- 現行実装照合基準: `92b255d`（コード・テスト状態。以後の更新は本台帳の追補で明記）
- 関連設計: `docs/v2-design.md`
- 和文8資料の全行照合: `docs/eight-source-morse-crosscheck.md`
- 文書区分: 外部公開資料の参照・出典台帳
- 状態: 出典・設計・現行実装の追跡台帳。調査時点の履歴記録と現行実装状態を区別して記載する。

## 1. 目的と適用範囲

本書は、公開されている規格・団体資料・運用資料・学習資料・符号表を照合し、Morse_denshinKit 2.x の符号データと設計判断を追跡可能にするための参照台帳である。

今回の調査では40件を超える公開ページ・PDF等を確認した。ただし、インターネット上の全サイトを網羅したと保証するものではない。検索で発見できた資料を対象に、発行主体、資料の目的、原典との関係、掲載値、記述の明確さを評価した。

本書では次を区別する。

1. **規格・公的資料**: ITU等が発行する規格・勧告や法令。
2. **団体・運用資料**: IARU、JARL、アマチュア無線クラブ等が示す運用・学習上の説明。
3. **二次的な符号表・学習サイト**: 便利な一覧だが、誤植・転記誤り・旧版・独自拡張を含み得る。
4. **現行コードの事実**: 調査時点の実装に登録されている値・プロファイル・処理。
5. **承認済み設計**: 採用方針として合意済みだが、コード反映済みとは限らない事項。
6. **未解決・要確認**: 公開資料間の不一致、原資料未確認、または実装契約との不整合。

掲載件数の多数決で標準性を決めない。法令表を転載した複数サイトを、独立した複数のアマチュア運用根拠として数えない。

## 2. 出典レジストリ

### 2.1 規格・団体資料

| ID | 発行主体・資料 | URL | 日付・版 | 位置付け・今回の用途 |
|---|---|---|---|---|
| S-ITU-01 | ITU-R Recommendation M.1677-1, *International Morse code* | https://www.itu.int/rec/R-REC-M.1677-1-200910-I/en | 2009-10、ITUページでIn force | 国際モールス文字・記号・運用規定の最優先参照。A-Z、0-9、国際句読点・手順信号の確認に用いる。 |
| S-IARU-01 | IARU, *Ethics and Operating Procedures for the Radio Amateur*, 4th Edition Revision 4.2.0 | https://www.iaru-r1.org/wp-content/uploads/2026/07/IARU-Ethics-and-Operating-Procedures-for-the-Radio-Amateur-4th-Ed-v4.2.0_F.pdf | 2026年、4th Edition Revision 4.2.0 | IARU Region 1の現行運用ガイド。KNの連続送信慣行と規制上の標準化注記、BKの分類、CLの通常略号としての用法を確認。規制文書ではない。 |
| S-IARU-02 | IARU, *Ethics and Operating Procedures for the Radio Amateur*, Third Edition | https://www.iaru-r1.org/wp-content/uploads/2021/01/Eth-operating-IARU-ENGLISH-version3-2010-amended-2021.pdf | 第3版、2010年版・2021年改訂PDF | §II.9.3でAR/AS/CL/SK/HHをプロサインとして列挙。CLの連続送信形を扱う運用ガイド。 |
| S-IARU-03 | IRA, *Conflicting CW Procedure*, IARU Region 1 General Conference 2014, paper VA14_C3_40 | https://www.ira.is/wp-content/uploads/2017/07/VA14_C3_40-IRA-Conflicting-CW-Procedure.pdf | 2014年、IARU Region 1会議提出資料 | IRAが提出した立場表明・勧告案。CLを2文字で送る慣行、KNを一つのシンボルとして送る慣行を併記する。IARUの採択済み勧告・規制機関の規則とは扱わない。 |
| S-A1-01 | A1 CLUB, 和文モールス符号表 | https://a1club.org/wabun/wabun.html | ウェブページ。ページ上で固定版番号を確認できず | アマチュア無線クラブの和文符号表。和文48字の主要な実装転記元。 |
| S-A1-02 | A1 CLUB, モールス通信への誘い | https://a1club.org/info/Invitation_to_CW.pdf | PDF | 和文・欧文の対応、通常数字、符号の構成・間隔に関する補助資料。 |
| S-A1-03 | A1 CLUB, 和文練習：[ホレ]と[ラタ] | https://a1club.org/info/wabun/rensyu.html | ウェブページ | ホレを和文本文開始、ラタを訂正符号と説明し、アマチュア運用での欧文・和文切替前置にも言及。 |
| S-A1-04 | A1 CLUB / ICWC / KCJ, CW HANDBOOK 2024, C3 和文モールス符号 | https://a1club.org/info/CWHANDBOOK2024.pdf#page=95 | 2024年版ハンドブック、C3 | PDF抽出時に複数列・改行の再構成が必要。行列を再構成すると和文48字と括弧等の符号値はA1 CLUBウェブ表と一致。ウェブ表とは別の資料として運用例・表記も参照する。 |
| S-A1-05 | A1 CLUB, CW略符号 | https://a1club.org/info/abbreviation.htm | ウェブページ | 下線付き略号は続けて送信するという凡例、KN等のアマチュア運用略号の送信形態を確認。 |
| S-KB6NU-01 | KB6NU, *CW Geek’s Guide to Having Fun With Morse Code: Prosigns* | https://www.kb6nu.com/cw-geeks-no-nonsense-guide-to-having-fun-with-morse-code-prosigns/ | 2014年 | AR/AS/BK/CL/SK/VE等のアマチュア運用上のプロサイン説明。二次的な運用・学習資料。 |
| S-JARL-01 | JARL 2017 和文モールス資料 | 既存の `docs/eight-source-morse-crosscheck.md` に記録した原資料リンクを参照 | 2017年資料 | 和文48字の照合。PDF抽出テキストだけでなく表の視覚的な行対応も確認した。 |

### 2.2 参考となる二次資料・学習サイト

| ID | 資料 | URL | 用途・留意点 |
|---|---|---|---|
| S-MCW-01 | Morse Code World, International Morse Code | https://morsecode.world/international/morse2.html | 国際符号とプロサイン表記・間隔の学習用資料。ITUを一次参照とする。 |
| S-MCW-02 | Morse Code World, CW QSO Formats and Conventions | https://morsecode.world/qso-formats.html | IARU第4版のKN・BKに関する記述を解説。 |
| S-MCWK-01 | Morse Code Works, Japanese Morse Code Translator | https://morsecodeworks.com/japanese-morse-code-translator/ | 和文48字・句読点の掲載値を確認。句点「。」を独立掲載するが、その値は他資料と一致しない。 |
| S-MCWK-02 | Morse Code Works, 日本語版トップ | https://morsecodeworks.com/ja/ | 和文48字と記号の一覧。和文表の由来説明も併せて確認。 |
| S-HARC-01 | HARCMT, Morse Code Chart Rev.4 | https://harcmt.org/wp-content/uploads/harc-ref/cw-morse-code-chart-rev4.pdf | 学習用チャート。開き括弧とKNの同一性を説明する一方、KN欄の符号表記に誤記とみられる箇所がある。 |
| S-CROM-01 | Cromwell International, Morse Code | https://cromwell-intl.com/radio/morse-code.html | 欧文・和文・DO/SNの切替説明を確認。和文表の独立した標準根拠とはみなさない。 |
| S-MCODES-01 | MorseCodes.org, Morse Code Chart | https://morsecodes.org/morse-code-chart.pdf | 国際句点を `.-.-.` と誤掲載。ITUの `.-.-.-` と照合する誤記例。 |
| S-MCN-01 | MorseCodeNow, Morse Code Chart | https://morsecodenow.com/chart | 国際句点を `.-.-.` と誤掲載するページがある。一方、同サイトの句読点解説はITU値 `.-.-.-` を掲載しており、サイト内資料間でも差がある。 |
| S-MCODER-01 | MorseCoder, Morse Code Reference Chart | https://morsecoder.us/downloads/morse-code-chart-a4.pdf | 国際句点を `.-.-.` と誤掲載。ITUを出典と掲げることと個別値の正しさは別に検証する。 |
| S-MCN-02 | MorseCodeNow, Morse Code Punctuation | https://morsecodenow.com/morse-code-punctuation | 国際句点 `.-.-.-` 等をITU値として掲載。句点の誤記例との対照資料。 |
| S-POT-01 | Potamo, モールス | https://potamo.net/morse | 和文、数字略体、句読点の掲載状況を確認。法令表由来の説明がある項目は独立したアマチュア根拠に数えない。 |

和文基本48字の8資料比較の対象、各資料の法令表依存関係、通常数字・略体数字・句読点の資料別掲載値は `docs/eight-source-morse-crosscheck.md` に保持する。本書は同表を重複転記せず、そこから得られた横断的な判断・衝突・未解決点をまとめる。

## 3. 符号体系ごとの照合結果

### 3.1 国際モールス

- A-Zと通常数字0-9の現行割当てはITU-R M.1677-1および主要な学習資料と一致する。
 は非標準の符号・意味の揺れや衝突があるため、現行は未対応とする。
- SOS `...---...` は遭難信号として扱い、通常の単独送信文字トークンと同一視しない。

### 3.2 国際句読点・括弧の誤記資料

MorseCodes.org、MorseCodeNowのチャートページ、morsecoder.usのPDFでは、国際句点を `.-.-.` と掲載している。これは `+` / AR の `.-.-.` と同じであり、ITUの句点 `.-.-.-` と一致しない。一方、MorseCodeNowの句読点解説ページは `.-.-.-` を掲載しているため、同一サイト内でもページ間の値が異なる。

HARCMT Rev.4の句点は `.-.-.-` と正しく掲載されている。ただし、同PDFのKN欄には、開き括弧とKNを同じ符号と説明しながら、KNの符号列を `-.-..-` とする誤記とみられる箇所がある。ITUの開き括弧は `-.--.` である。

したがって、一覧表の掲載数や検索順位を根拠に誤った値を採用しない。国際符号の正誤はITU-R M.1677-1を優先して判断する。HARC資料は句点値の根拠としては利用できるが、KN欄の該当箇所は無検証の転記元にしない。
### 3.3 和文基本48字

- `docs/eight-source-morse-crosscheck.md` に記録した8資料では、基本48字の掲載値が全行一致した。
- ただし8資料が8つの独立した標準根拠であるわけではない。複数のサイトは無線局運用規則の表を直接参照・転記している。
- A1 CLUBウェブ表をアマチュア向け実装データの直接転記元とし、法令表は歴史・法令資料の原典転記として分離する既存設計を維持する。
- CW HANDBOOK 2024 C3はPDF抽出テキストの列・行を再構成して照合した結果、和文48字と括弧等の符号値はA1 CLUBウェブ表と一致した。以前の「複数行不一致」「キ重複」という記述は抽出列の誤対応に基づく可能性が高く、撤回した。ハンドブックは[KN]・[DO]の実例も含むため、運用表記の補助根拠として利用する。
- JA1XRQ HamFair 2019 PDFの抽出テキストで `イ` と `ウ` が同じ値に見える箇所は、原画像で確認できるまで確定誤記と断定しない。

### 3.4 和文句読点と句点「。」

| 項目 | 符号 | 資料上の位置付け |
|---|---|---|
| 区切点「、」 | `.-.-.-` | A1 CLUB、JARL等で確認。国際句点と同じ物理符号。 |
| 段落（A1 CLUB表記「」」） | `.-.-..` | A1 CLUB等に掲載。資料によって「段落」「。」等の表示名に差がある。 |
| 句点「。」 | `.-.-.-` | 現行アプリの拡張値だが、8資料の合意ではない。 |
| 句点「。」 | `.-.-..` | Morse Code Works等の二次資料に掲載。A1 CLUBの段落符号と同じ。 |
| 句点「。」 | 独立符号なし | Potamo等は専用符号なしと説明。 |

結論:

1. 和文「、」の `.-.-.-` は複数資料で確認できる。
2. 和文「。」の専用符号は公開資料間で一致していない。
3. 現行アプリの `。` = `.-.-.-` は、標準和文48字や8資料の合意値ではなく、プロジェクト独自の拡張として区別する。
4. 「、」と同符号であることだけを理由に「。」も同じ符号とする根拠にはならない。
5. 句点拡張の出典メタデータ `MORSE_REFERENCE_CHECK_SHEET_20261226` ID052 は、原資料本体を再確認できるまで未検証根拠として扱う。

### 3.5 数字

次の3系統は別のデータ体系として保持する。

| 系統 | 例 | 出典上の性質 | 設計上の扱い |
|---|---|---|---|
| 国際・通常アラビア数字 | 0=`-----`、1=`.----` | ITUおよびアマチュア学習資料 | `AMATEUR_NUMERIC` として直接数字キーを保持 |
| 法令表の和文数字 | 漢数字の法令表記 | 法令・歴史資料 | 原典転記専用。実行時候補に登録しない |
| 和文数字略体 | 0=`-`、1=`.-`、2=`..-` 等 | 和文運用・学習資料 | `WABUN_ABBREVIATED_NUMERIC` として独立 |

IARU資料等に記載される国際アマチュア無線のcut numbers（0=T、1=A、2=U、3=V、5=E、7=G、8=D、9=N等）は、和文数字略体とは別の運用略記である。通常数字や和文略体の符号表へ混在させない。

## 4. プロサイン・手順信号・略語のクロスウォーク

信号名、物理符号、意味、標準上の分類は別項目で管理する。名称がプロサインとして紹介されている二次資料があることだけで、ITUやIARUがその名称・分類を標準化したとは判断しない。

| 表記・名称 | 連続符号 | 意味・用途の要約 | 根拠と分類上の注意 |
|---|---|---|---|
| AR | `.-.-.` | End of message | ITU表・IARU運用ガイドで確認。国際 `+` と同符号。 |
| AS | `.-...` | Wait / Stand by | ITU系資料・IARU学習資料で手順用途を確認。すべての資料が同じ分類語を使うわけではない。 |
| K | `-.-` | Invitation to transmit | ITUの手順信号。通常文字Kと物理符号が同一。 |
| SK / VA | `...-.-` | End of work/contact | SKを正規候補とし、VAは同一物理信号の別表記aliasとして保持。 |
| CL | `-.-..-..`（C+Lを連続） | Closing / Closing down | IARU第3版・一部アマチュア資料は連続CLをプロサインとする一方、IARU第4版・2014年勧告は通常のCLを示す。A1 CLUB HTMLのテキスト抽出では下線書式が保持されず、CLの連続送信有無は未判定。受信候補は出典依存として保持し、送信形態を一つに断定しない。 |
| CT / KA | `-.-.-` | Starting signal | CTを正規候補、KAを同一信号の別表記aliasとして保持。 |
| BT / = | `-...-` | Break / separator | `=`を正規候補、BTを別表記aliasとして保持。通常のBT文字列は別々の文字。 |
| KN | `-.--.` | 指定局以外の応答を求めない | 連続KNをPROSIGN受信候補として登録。通常K・N間隔付きの文字列は別扱い。規制当局による標準化なしという状態は独立属性で保持。 |
| BK | `-...-.-` | Break in conversation | IARU第4版の説明では2文字略語として標準化される一方、`<BK>` プロサインとしては標準化されていない。連続送信形を採用する実装はアプリ契約として明記する。 |
| HH | `........` | Error / correction | ITU系資料・学習資料で確認。短点数を勝手に短縮しない。 |
| Understood / SN / VE | `...-.` | Understood | ITU掲載のUnderstood信号を正規候補とし、SN/VEは運用資料上の別表記alias。和文[ラタ]とは別意味候補として併存。 |
| SOS | `...---...` | Distress signal | 遭難信号。一般の文字・プロサイン候補とは区別する。 |

### 4.1 既存のアプリ契約との関係

- `[BT]` と `=` は同じ意味・符号として扱い、逆変換は `=` に正規化する。
- 通常の `BT` はBとTの2文字であり、`[BT]` と同じ入力トークンではない。
- `[BK]` は本アプリが採用する連続BK形 `-...-.-`。これを国際標準の独立プロサインであるとの主張に使わない。
- `[K]` は通常Kと物理的に区別できない手順信号。受信時の曖昧さを保持する。
- `[SK]` を採用し、別名 `[VA]` を別トークンとして増やさない既存設計を維持する。
- AS、SK、CTは受信カタログに登録済み。Kは単一文字の手順信号、AS・CTは連続信号として transmission_form を分ける。
- `[AA]` はアプリケーション固有の改行制御であり、国際規格のプロサインと同列に分類しない。
- `[ホレ]`・`[ラタ]` は和文運用上の制御トークンであり、一般文字エントリーとは分ける。

## 5. 和文切替信号

A1 CLUBの和文練習資料は、[ホレ]を和文本文開始、[ラタ]を訂正符号と説明し、アマチュア運用で欧文から和文、和文から欧文へ切り替える際の前置用法にも言及する。

他の公開資料にはDO/SNを使う説明もある。物理符号は次の対応として扱われる。

| 和文運用表記 | 符号 | 別資料の表記 | 注意 |
|---|---|---|---|
| [ホレ] | `-..---` | DO | 和文開始・切替の運用説明がある。 |
| [ラタ] | `...-.` | SN / Understood | 和文訂正・欧文復帰の運用説明と国際側候補が同符号。 |

本アプリの現行メッセージ全体モード選択は、文中の信号を見て欧文・和文モードを自動トグルする状態機械ではない。`[ホレ]`・`[ラタ]` の登録だけをもって文中混在モード切替が実装済みとは評価しない。

## 6. 全namespace横断の主要衝突行列

同じ物理符号を異なる体系・意味が共有する。送信元の意図が失われた受信符号列だけから、根拠なく候補を一つに確定してはならない。

| 符号 | 国際文字・記号・手順側 | 和文・和文制御側 | 数字略体側 | 衝突の扱い |
|---|---|---|---|---|
| `.-` | A | イ | 1 | 国際・和文・略体の3候補 |
| `-...` | B | ハ | 7 | 3候補 |
| `-..` | D | ホ | 8 | 3候補 |
| `-.-` | K / [K] | ワ | — | 文字と手順信号の同符号を保持 |
| `-.` | N | タ | 9 | 3候補 |
| `-` | T | ム | 0 | 3候補 |
| `..-` | U | ウ | 2 | 3候補 |
| `...-` | V | ク | 3 | 3候補 |
| `-...-` | = / [BT] | メ | — | BT/等号と和文メの候補 |
| `.-.-.` | + / [AR] | ン | — | AR/プラスと和文ン |
| `-..-.` | / | モ | — | スラッシュと和文モ |
| `-.--.` | ( / KN関連 | ル | — | 開き括弧・KNと和文ル |
| `-.--.-` | ) | （ | — | 国際閉じ括弧と和文始め括弧 |
| `.-..-.` | 引用符 | ） | — | 国際引用符と和文終わり括弧 |
| `.-.-` | [AA]（アプリ改行） | ロ | — | アプリ制御と和文ロ |
| `.-.-.-` | . | 、 / 拡張「。」 | — | 国際句点、和文区切点、未確定拡張 |
| `-.-.-` | CT / KA関連 | サ | — | Starting signal系ラベルと和文サ |
| `.-...` | AS / Wait | オ | — | 手順信号と和文オ |
| `...-.` | SN / Understood | [ラタ] | — | 国際側候補と和文訂正・切替信号 |
| `...-.-` | SK / VA | — | — | 同一物理符号の別ラベル |
| `-..---` | DO | [ホレ] | — | 和文切替表記の別名 |
| `-..-` | X | マ | — | 国際Xと和文マ |
| `.-.-` | [AA] | ロ | — | 改行制御と和文ロ |

上表は全データ行の代わりとなる単一逆引き辞書を定義するものではない。出典別候補を保持するための設計用クロスウォークである。送信モード・プロファイル・トークン間隔などの文脈情報が存在する場合は候補集合に反映するが、受信情報だけでは判定できない場合は複数候補を残す。

## 7. 公開資料の不一致・誤記・信頼度の扱い

| 対象 | 不一致・問題 | 採用判断 |
|---|---|---|
| 国際句点 | MorseCodes.org、MorseCodeNowのチャートページ、morsecoder.usで `.-.-.` と誤記。MorseCodeNowの解説ページは正しい値を掲載。 | ITUの `.-.-.-` を採用。サイト内ページ間の差も記録する。 |
| HARC Rev.4の括弧/KN欄 | KNと開き括弧の同一性を説明しつつ、KN欄の符号列に誤記とみられる箇所 | 開き括弧のITU値 `-.--.` を優先。HARCの当該KN値を転記しない。 |
| 和文48字 | 今回の8資料では全48行一致 | A1 CLUB Web表を実装転記元とし、他資料は照合根拠として記録。 |
| A1 CLUB CW HANDBOOK 2024 C3 | 抽出テキストの列・行対応を再構成するとウェブ表と符号値が一致 | 8資料とは別の補助資料として保持し、[KN]・[DO]等の運用例も参照。 |
| JA1XRQ 2019 PDF | 抽出テキストに同符号の重複疑い | PDF原画像確認まで確定誤記としない。 |
| 和文句点「。」 | `.-.-.-`、`.-.-..`、専用符号なしの複数説 | 標準和文48字に含めず、独立拡張として保留。 |
| DO/SNとホレ/ラタ | 資料・運用文脈で表記が異なる | 同符号の別名・運用説明として登録し、無条件の自動モード切替はしない。 |
| KN/BK | 通常略語と連続送信の扱いに幅がある | 物理符号、文字間隔、分類、アプリ入力トークンを別属性として記録。 |

## 8. コード・設計への反映状況

| 項目 | 設計状態 | コード状態・次の確認 |
|---|---|---|
| 国際A-Z・0-9 | 既存仕様 | 今回の外部照合で誤割当てなし。 |
| 和文48字 | 既存仕様 | 8資料照合済み。今回の調査による変更なし。 |
| 通常数字・法令数字・略体数字の分離 | 承認済み設計 | 既存データ分離を維持。 |
| [BT] / = 正規化 | 実装済み | `=` 候補にBT aliasと連続送信形を保持。 |
| [BK] 連続送信形 | 実装済み | 略語としての標準化とプロサインとしての標準化状態を分離。 |
| AS / SK / CT / K | 実装済み | 受信候補に登録。Kは単一文字、AS・CT・SKは連続送信形として記録。 |
| [ホレ] / [ラタ] | 実装済み | 連続送信形として記録。メッセージ全体モードを自動切替する機能とは区別。 |
| 「。」拡張 | 根拠未確定 | `PROFILE_AMATEUR_JOINED_EXTENDED` でのみ有効化。ID052の原資料本体は未検証として扱い、標準和文表の合意値とはしない。 |
| 全namespace衝突 | 実装済み | 受信カタログで同一符号の別意味候補を保持し、`tests/test_morse_decoder_catalog.py` 等の回帰テストで確認。 |

### 8.1 句点拡張のプロファイル境界（修正済み）

`WABUN_PERIOD_EXTENSION_ENTRY` は `PROFILE_AMATEUR_JOINED_EXTENDED` のみに属する。通常の `PROFILE_AMATEUR_JOINED` では和文「。」の拡張候補を有効にせず、利用側が `active_profile=PROFILE_AMATEUR_JOINED_EXTENDED` を明示した場合に限り利用できる。拡張プロファイルは通常のアマチュア連接プロファイル、和文基本表、通常数字を継承するため、句点以外の基本文字・数字・ホレ／ラタを失わない。

これは資料間で合意された標準和文符号への変更ではなく、出典の確度を限定したプロジェクト拡張の適用範囲を修正したもの。`tests/test_morse_wabun_text.py` と `tests/test_morse_decoder_catalog.py` に、通常プロファイルで無効、拡張プロファイルで有効、基本和文文字を継承する回帰テストを追加した。

### 8.2 受信候補・回帰テスト

追加・再確認対象（カタログ・回帰テストへの登録済み）:

- `-.--.`: 国際開き括弧、連続KN、和文ル
- `-.--.-`: 国際閉じ括弧、和文（
- `.-..-.`: 国際引用符、和文）
- `.-...`: AS/Wait、和文オ
- `...-.`: Understood/SN/VE、和文ラタ
- `-.-.-`: CT/KA Starting signal、和文サ
- `.-.-.`: AR/プラス、和文ン
- `-...-`: BT/等号、和文メ
- `-.-`: K、和文ワ
- `.-.-`: AA改行、和文ロ
- `...-.-`: SK/VAの同符号別名
- `-.-..-..`: 連続CL（出典依存の受信候補）
- `-..---`: DO/ホレの別名

テストは、符号列の候補保持、送信側トークンの正規化、モード・プロファイルごとの候補集合、別名の表示、曖昧時に一候補へ潰さないことを分けて検証する。送信側のトークン認識テストだけで受信側の候補網羅を証明しない。

## 9. 結論

1. 国際A-Z・通常数字と和文基本48字の現行主要割当てについて、今回の照合で修正すべき誤割当ては見つからなかった。
2. 国際句点の誤記を含む公開表が存在するため、公開表の件数・多数決ではなくITU一次資料を優先する。
3. 和文句点「。」は公開資料の合意がなく、現在の `.-.-.-` はプロジェクト拡張として分離する。
4. プロサイン名、手順信号、通常略語、連続送信形、アプリ入力トークンは同じ概念ではない。名前と符号の対応だけで規格上の分類を推定しない。
5. 受信側では同一物理符号の候補を保持し、括弧3種、KN/左括弧/ル、CL、Understood/ラタ、AS/オ、CT/サ、AR/ン、BT/メを候補集合と回帰テストに含める。
6. 本書は設計・出典・実装状態の追跡台帳である。ユーザー提供のWindows 7 / Python 3.8.10 / pytest 8.3.5の実行ログでは、コード・テスト基準HEAD `92b255d` において357件すべて成功（7.53秒）。この結果はユーザー環境での実行証拠であり、GitHub Actionsや実機送受信試験の結果ではない。

---

## 付記：変更範囲

この改訂系列では、受信カタログにKN、CL、Understood/SN/VE、INT、AA All After等の候補を登録し、BT・KA・VA・DO/NJ等の別表記aliasと送信形態・標準化状態メタデータを記録した。送信側には`[KN]`、`[CL]`、`[SN]`、`[VE]`、`[INT]`、`[SOS]`、`[AA_ALL_AFTER]`等の明示トークンを追加し、Wabunでは`[DO]` / `[NJ]`を[ホレ]のaliasとして受け付ける。ユーザー提供のローカル全テスト357件成功はHEAD `92b255d` のコード・テストに対する結果。今回の文書更新自体はコード変更ではなく、GitHub Actions・GUI手動試験・実機音声試験を実施したものではない。


## 追加照合資料（2026-12-31）

| Source ID | 資料 | URL | 今回確認した範囲 |
|---|---|---|---|
| MFJ_451_MORSE_MODEM_MANUAL | MFJ-451 Operating Manual | https://manuals.repeater-builder.com/MFJ/MFJ-451/MFJ-451.pdf | 句読点コンマ `--..--` と overline abbreviation MIM の対応。 |
| US_ARMY_SSTS_56004A_RADIOTELEGRAPH_PROCEDURES | US Army Signal Center and School, SSTS 56004A Radiotelegraph Procedures (1964) | https://www.navy-radio.virhistory.com/tty/relay/ssts-56004a-radiotelegraph-proc.pdf | Appendix IでAA=All after、INT=Interrogatoryをradiotelegraph prosignとして掲載。Appendix IIは質問用operating signalの前にINTを使うと説明。 |
| CALCULLA_MORSE_CODES | Calculla, Morse codes table | https://calculla.com/morse_codes | INT `..-.-` Interrogative の符号値。二次資料であり、軍用手順資料と役割を分ける。 |
| MORSE_CODE_WORLD_INTERNATIONAL_MORSE2 | Morse Code World, International Morse Code | https://morsecode.world/international/morse2.html | SOS連続遭難信号、DO `-..---`、標準句読点コンマ `--..--`、プロサイン表。 |
| ARRL_TALK_WITH_THE_HAND_MORSE | ARRL, Talk With The Hand! The Radiotelegraph Morse Code | https://www.arrl.org/files/file/Morse/Talk_With_The_Hand_1.pdf | SOSが一続きに近い形で送信される遭難呼出しであること。 |
| WIKIPEDIA_PROSIGNS_FOR_MORSE_CODE | Wikipedia, Prosigns for Morse code | https://en.wikipedia.org/wiki/Prosigns_for_Morse_code | NJの和文シフト用途、RRRRRの歴史的受信完了符号とRへの置換。二次資料としてのみ使用。 |
| CCITT_RECOMMENDATION_F30_1964 | CCITT Blue Book, Recommendation F.30 (1964) | https://search.itu.int/history/HistoryDigitalCollectionDocLibrary/4.254.43.en.1002.pdf | NNNNはテレプリンタ網の自動・半自動メッセージ中継用end-of-message switching signal。CW無線用合符とは区別。 |
