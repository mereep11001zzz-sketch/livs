# 補足レコード候補と局所契約
既存WORLD101 FactRef/KnowledgeRefを維持。元12種類のObservation/Belief/Individual/Intent/Action等を置換しない。各レコードはself・context(world/branch)・as_of・確定event/元record版を参照。下記Core 12種を補足スキーマとして形状と限定的局所意味を検査。詳細な生成・音響・言語・個体モデルは別受入へ。

| Core型 | フィールド（概念と境界） |
|---|---|
| ObservationCore | observer、modality、observed_at、target(未識別null)、環境/能力/判定basis、感覚result、断片content、confidence（主観推定と区別） |
| BeliefCore | observer、subject、根拠KnowledgeRef配列、status、confidence、旧版/訂正event参照 |
| MemoryCore | owner、形成時刻、knowledge参照、state、想起/忘却のbasis、関連事実参照は権限分離 |
| UtteranceCore | speaker、source channel、language、content、voice profile、origin、発話時刻、実ユーザー音声の場合のみ同意参照 |
| ReceptionCore | listener、発話、到達時刻、アクセス判断、知覚結果、断片、理解結果、本人観測参照（別投影） |
| LanguageAbilityCore | individual、言語、listening/speaking/reading/writingの各能力（未知null）、実経験参照 |
| VoiceProfileCore | individual、独自voice asset、style/感情表現規則/身体参照、版 |
| InformationPublicationCore | publisher、内容版、世界内声/文字/画像等の媒体、scope/権限参照、公表時刻、訂正元 |
| InformationDeliveryCore | publication、recipient、実送信/受領/閲覧時刻、state、受領/閲覧内容の版 |
| PresentationCore | player、source utterance、reception、許可断片、access/locale、status、音声/字幕参照。事実や本人Knowledgeを変更しない |
| PlayerVoiceConsentCore | player、purpose(translation or recording or publication)、state、effective time、範囲。個別同意。 |
| GameIdentificationCore | observer、fictional subject candidate、authorized scope、state、abstract result、UI marker、request event。事実/有罪とは別。 |

## 不変条件
- 全生存参照のworld/branch一致、時点/版更新はF02の確定結果、出典は失わない。同一イベントの再送で二重発言・二重受領・経験二重加算にしない。
- 観測成立前のcontent無し、不可聴/未許可では受領断片なし。受け手本人の理解は受領に依存。翻訳提示は許可された受領断片内、生成キャッシュに新しい事実を書かない。
- 知識形成は観測/受領の時刻以降。伝聞元が実在事実と一致しなくても本人の信念は保存可能。圧縮による記憶変化と世界事実の削除を混同しない。
- 受信者の同意/権限と、話者・源の共有権限・可聴判定を全て考慮。ネット通信の受領、端末アクセス、音声提示を別契約。
- 実ユーザー音声の翻訳・録音・公開は別同意。ゲーム内合成リヴ声と混同しない。翻訳前後の言語能力は変化しない。
- ゲーム公的UIのred確認表示は権限かつ抽象確認済みに限る。未確認候補は真相や罪状の断定にならない。
- 記憶や認識は実行結果と別。表示や発言だけで購入、所有権、責任、親密さ、身体状態を更新しない。
- 世界停止または別分岐で未発生の観測・発話を生成しない。精度変更で全員へ情報が配布されない。

## 未確定
身体感覚の閾値・視界/音響計算、声の品質と多言語対応全言語一覧、音声遅延・同時発話・発音と口形・演技評価、認知記憶モデルの精度、ネットワーク負荷と個人情報保護/保持期間、モデル選定、字幕のアクセシビリティは製品検証と運用採否。既存W130のAUTH、身体・実機・世界規模未合格は変更しない。WCF15/29/48/53、GAP-W06/L11/S04/S12は参照窓口で不足の解消を宣言しない。
