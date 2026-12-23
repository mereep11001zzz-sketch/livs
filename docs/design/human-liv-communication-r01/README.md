# ヒトリヴ｜会話・言語・音声・空間聴取の接続 R01

2026-12-24 JST。H07/H03/H04/H09、SA04/05/13/18、V-U01/V-D01、E27〜29、HL-F26/27/36〜40/94〜97。既決の文字/音声入力、複数の言語、本人の理解度・翻訳・学習、距離・遮蔽・通信手段、オフライン基本体験を維持。**実測は OpenAL Soft の非ゲーム2音ループバックだけ。音声認識/音声合成/LLM/実ゲームの実装や採用を意味しない。** [行動契約](../human-liv-action-contract-r01/README.md) と [生活UI](../human-liv-ui-contract-r03/README.md) に接続。

![空間音響の実測](audio-loopback-review.png)

## 1. 技術候補の一次資料・制約

[技術台帳](technology.csv)。公開ソース/公式モデルカード/公式仕様を2026-12-24 JSTに確認した。採用・性能保証・料金契約・モデルの再配布・外部音声送信は行わない。

- 音声認識候補：[whisper.cpp](https://github.com/ggml-org/whisper.cpp) と [OpenAI Whisper](https://github.com/openai/whisper) はコードと元重みのMITライセンス、CPU/オフライン、複数言語認識。[モデルカード](https://github.com/openai/whisper/blob/main/model-card.md)は誤った文を出す場合があると述べる。ローカルの入力音声から文字にするだけで、リヴの実際の語彙・聞こえ方・認識/学習へ直接書き込まない。翻訳機能の方向に制約があり、全言語間の通訳とはしない。ゲーム中の日本語/音声雑音/端末負荷は未測定。
- 音声合成候補：[Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) のApache-2.0表記、[推論コード](https://github.com/hexgrad/kokoro) と[日本語指定](https://github.com/hexgrad/kokoro/blob/main/kokoro/__main__.py)、[MeloTTS](https://github.com/myshell-ai/MeloTTS) のMITコードと[日本語CPU例](https://github.com/myshell-ai/MeloTTS/blob/main/docs/install.md)。音声/重み/依存/学習素材・声の再利用権を版ごとに分離して確認。Kokoro等の既製音声がLIVSの個体差・自然な感情や全言語を満たす保証なし。年齢・声域・速度/抑揚・喉の状態を個体別VoiceProfileで保持し、実トークン/音素と口元を接続する。実在人物や第三者の声のクローンをデフォルトにしない。
- [sherpa-onnx C API](https://k2-fsa.github.io/sherpa/onnx/c-api/html/tts.html)、[Kokoro配布の言語一覧](https://k2-fsa.github.io/sherpa/onnx/tts/pretrained_models/kokoro.html) の既成マルチ言語パッケージは英語/中国語の記述。日本語が同じパッケージで無条件に成功すると仮定しない。日本語G2Pと音声品質の独立試験が必要。
- 会話候補：[llama.cpp](https://github.com/ggml-org/llama.cpp) のローカル推論と[構造化出力GBNF](https://github.com/ggml-org/llama.cpp/blob/master/grammars/README.md)。[Qwen3-0.6B](https://huggingface.co/Qwen/Qwen3-0.6B) のApache-2.0表記と多言語能力の候補。実際のレイテンシ・日本語自然さ・長期同一性・個体の知識/誤解・応答の成立条件は未測定。生成会話は候補文/意図を出す補助であり、文法制約を通っても世界の事実/権限/物理条件の確認を代替しない。オフラインの基本機能がクラウドAPI必須にならないよう、構造化された会話/知識/行動への代替経路を維持。実装はCloud上で測定して選ぶ。
- 空間音響：[OpenAL Soft](https://github.com/kcat/openal-soft) はLGPL表記、距離減衰/方向/音響処理、[HRTFの資料](https://github.com/kcat/openal-soft/blob/master/docs/hrtf.txt)。同梱HRTFには別のデータライセンスがある。[Steam Audio C API](https://valvesoftware.github.io/steam-audio/doc/capi/index.html) は位置・遮蔽・反射・伝搬・複数CPU/GPUを扱うSDK、[リポジトリ](https://github.com/ValveSoftware/steam-audio)はApache-2.0。LIVS独自エンジンの機能ライブラリ候補で、既存ゲームエンジンに依存する方針ではない。今回はローカルのOpenAL Softだけを隔離して実行し採用判断を保留。実素材・壁・場面の音響/性能・ライセンスの配布条件は別途比較。
- 公式プロジェクトの音声例/動画はWhisper.cpp READMEのオフライン実演、MeloTTS READMEの言語別音声サンプル、Steam Audio公式C API/資料を参照候補とする。映像/音声の全編を視聴していないものを視聴済みとしない。

## 2. 独立した実音響ループバック

[loopback.py](loopback.py) はローカルのlibopenal.so.1をctypesで呼び、OpenAL Soft 1.24.2 ALC_SOFT_loopback の48kHz stereo float出力を実際にレンダー。自作440/1200Hzの人工2音、1秒間、音声や実在の人の声を収録/使用しない。聞き手の試験座標は前−Z、右+X、上+Y。LIVSの設計/GLB座標と変換を実際の実装で明記すること。

| ケース | 左RMS dBFS | 右RMS dBFS |
|---|---:|---:|
| 正面1m | -21.24 | -21.24 |
| 正面4m | -33.28 | -33.28 |
| 左 | -23.73 | -167.38 |
| 右 | -167.38 | -23.73 |
| 正面ゲイン0.25 | -33.28 | -33.28 |
| 聞き手の向きを変更 | -24.70 | -35.66 |
| 左 HRTF on | -25.31 | -30.43 |
| 右 HRTF on | -30.43 | -25.31 |

[実レンダー記録](loopback-result.json)、[8つの実出力WAV](loopback-wav.zip)、[再実行照合](repeat-check.json)。10/10（方向、回転、距離/ゲインの比率、HRTF有効・左右、非クリップ）。1m→4mの人工距離、0.25ゲインで振幅比約1/4（約−12.04dB）。このゲインは実際の壁遮蔽の測定ではない。dBFSを現実のdBSPLや人間の聴力閾値へ変換しない。HRTFでは左右の耳の両方に信号が出る。HRTFなしの強い片チャンネル制御もこの条件で確認した。1秒のレンダーはこのDot Cloud環境で通常0.16〜0.26ms程度、HRTF例6.17〜7.8ms。実際のデバイス・バッファ・音声数・ゲームとの同時負荷/性能の保証ではない。最初の実行では実ハードウェアバックエンド探索でPipeWire等の警告が出たがループバック成功。再実行はALSOFT_DRIVERS=nullで物理出力探索を避け、8出力すべてのWAV SHA-256一致。実スピーカー/マイクの動作は未確認。

## 3. 音声そのものと本人の理解を分離する

![本人の理解と翻訳UIの例](language-ui.png)

[14データ記録](conversation-contract.csv) に、音声入力/文字/意思伝達、世界内発話、音響伝達、聴取、言語知識、理解、翻訳、知識/記憶、会話意図/実行、声質、発話/リグを接続。直接・委任/自律で同じ世界ルール。近接の距離/遮蔽/環境の音、本人の感覚、通信端末・接続先・権限・言語/学習から理解される内容を決める。届かなかった内容・相手の未表出内心は字幕・モデル入力・記憶へ漏らさない。音声をテキスト入力へ変換するだけで伝達条件を迂回しない。

言語能力は同じ音源でもリヴごとに異なる。知らない語は不明のまま、翻訳機器で得た意味は翻訳と明示し学習値と分離。証拠・教わった内容・誤解の修正は個体別の記憶/知識に保持。相手の発話の主張を世界の確定事実にしない。生成モデルへは本人が知ってよい情報だけを投影し、世界を変更できる権限や別個体の内心は渡さない。

[人工会話フィクスチャ](conversation.py) **28/28**、[結果](conversation-result.json)。架空言語3語のうち1語だけ理解、翻訳器で補うが学習技能を自動更新しない。距離・遮蔽・聴力差・世界/通信相手、同じ入力ルール、学習、主張を未検証の報告として保持、発話候補の世界状態書換/権限外操作拒否、状態JSON往復。単純な人工値の比較であって実世界音響や自然言語理解・生成/翻訳・マルチ通信・永続保存を実測したものではない。グローバルSPL値や人工閾値・架空語は採用しない。

## 4. 制作・実ゲームの合格条件

[実ゲーム試験21件](production-tests.csv)。音声学習・音質・感情差が実際の個体と発話に接続すること、同じ実ゲームで本人/他者の認識、遠方/遮蔽/通信、字幕/翻訳、失敗/中断/保存、表情と口元、オフライン/複数人、CPU/GPU/メモリ/レイテンシ・FPSを測定する。モデル版・音声/学習権利・実行環境・入出力・物理音響・日本語/他言語の質を独立に確認する。機密の実音声を公開枝に保存しない。現在すべて実ゲーム未合格。

再現：Python numpy/Pillow/matplotlib、OpenAL SoftにLoopback Extensionがある環境、ALSOFT_DRIVERS=null python loopback.py → python conversation.py → [draw.py](draw.py)。最初の起動と再実行のWAV比較は[repeat-check.json](repeat-check.json)の記録を参照。同一アセット版が出るか検証する。図版とWAV ZIPは実物を開いて確認、[ハッシュ/画像サイズ](artifact-check.json)保存。ゲーム声素材や第三者の音声を再利用するものではない。
