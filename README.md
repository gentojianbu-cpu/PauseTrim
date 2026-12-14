# PauseTrim for DaVinci Resolve

**Review cuts before they reach your timeline.** PauseTrim finds silence, repeated phrases and filler words in a recording. Click a row to keep or cut it, then export an editable timeline and captions timed to the new cut.

[Download v1.1.0 for Windows](https://github.com/gentojianbu-cpu/PauseTrim/releases/download/v1.1.0/PauseTrim-Windows.zip) · [Demo with sound (26 s, MP4)](https://github.com/gentojianbu-cpu/PauseTrim/releases/download/v1.0.0/PauseTrim-demo.mp4) · [日本語ガイド](#日本語ガイド) · [MIT](LICENSE)

[![PauseTrim flags a repeated sentence and silence. Switching the repeat to Cut changes the duration to 6.77 seconds.](docs/demo.gif)](https://github.com/gentojianbu-cpu/PauseTrim/releases/download/v1.0.0/PauseTrim-demo.mp4)

**10.33 s → 6.77 s in this example.** The first “Welcome to the tutorial” takes 34 frames. The pause takes another 73. At 30 fps that saves 3.57 seconds. Listen to the original at 0:00 and the edited take at 0:19 in the [full demo](https://github.com/gentojianbu-cpu/PauseTrim/releases/download/v1.0.0/PauseTrim-demo.mp4). It uses synthetic speech, real app screens and audio cut to the exported XML ranges. Analysis time is skipped.

## Windows x64

[Installer](https://github.com/gentojianbu-cpu/PauseTrim/releases/download/v1.1.0/PauseTrim-Setup.exe) · [Portable ZIP](https://github.com/gentojianbu-cpu/PauseTrim/releases/download/v1.1.0/PauseTrim-Windows.zip) · [English walkthrough](https://github.com/gentojianbu-cpu/PauseTrim/releases/download/v1.1.0/PauseTrim-Guide.mp4)

Extract the entire ZIP and open **English.cmd** or **PauseTrim.exe** (Japanese). The installer adds a Start menu shortcut and installs in %LOCALAPPDATA%\Programs\PauseTrim-1.1.0. Remove the shortcut and that folder to uninstall. Both builds are unsigned. No separate Python or FFmpeg installation is needed for the desktop app. The optional Resolve script still needs Python in Resolve. The first AI run downloads Whisper small. Use silence-only mode offline.

## Choose a workflow

| Goal | Mode | Output |
| --- | --- | --- |
| Shorten quiet gaps without downloading a model | Silence only | XML or Send to Resolve |
| Review repeated words and hesitations | AI · English, 日本語 or Auto | Click each suggestion to accept it |
| Caption an uncut recording | Any AI mode | Keep every row and save SRT |
| Caption a trimmed recording | Any AI mode | Export SRT after the final selection |

## Windows quick start

1. Choose the portable ZIP or installer above.
2. For source builds only, use Python 3.10 or 3.11 with Tk and run `python -m pip install -r requirements.txt` from the project folder. Launch with Start-English.cmd.
3. Choose a mode and click **Analyze video**. An MP4 or MOV with a single audio stream works best. Rerun analysis after changing settings.
4. Click a row to switch **Keep** and **Cut**. Green rows will be removed. Silence of 15 seconds or longer, repeated phrases and fillers start as **Keep**. Check quiet demonstrations before accepting cuts.
5. Save **XML** and import it as a timeline in Resolve, or use the integration below. Place **SRT** at the edited timeline’s start. Export captions again if you change any cuts. Choose new filenames for each export.

### Resolve integration

Copy **PauseTrim.py** to `%APPDATA%\Blackmagic Design\DaVinci Resolve\Support\Fusion\Scripts\Utility` with Python available to Resolve. In the app select **Send to Resolve**. Open the intended project at the source frame rate and run **Workspace → Scripts → PauseTrim**. This consumes the latest pending edit on success. The script imports the source, creates a timeline and checks V1/A1 positions, durations and source offsets. Save the project manually. Failed imports may leave partial timelines.

### Limits and privacy

Use a single constant-rate video stream, one mono or stereo audio stream, square pixels and zero source timecode. Frame rate detection is approximate. The bridge was tested with Resolve 20.2.1 on Windows at 30 fps. Other versions and rates may differ. Review sync and listen to edits before delivery.

Whisper may omit hesitation sounds or misrecognize speech. Suggestions match a short filler list and adjacent repeated tokens, not paraphrases. SRT uses recognized word midpoints and starts at zero. Music can mask silence. Audio stays on the machine. XML and local jobs in `%LOCALAPPDATA%\PauseTrim` contain absolute paths. Keep those files private.

Run tests with `python -B -m unittest`. MIT covers the code here. FFmpeg, Resolve, Python dependencies and model weights are separate.

## 日本語ガイド

[Windows版をダウンロード](https://github.com/gentojianbu-cpu/PauseTrim/releases/download/v1.1.0/PauseTrim-Windows.zip) · [音声付きデモを見る（約26秒）](https://github.com/gentojianbu-cpu/PauseTrim/releases/download/v1.0.0/PauseTrim-demo.mp4)

デモでは、冒頭の重複した一文と無音をカットし、10.33秒の録画を6.77秒に短縮しました。冒頭が元音声、19秒からが編集後です。英語の合成音声と実際の操作画面を使い、解析の待ち時間を省いています。音声は出力したXMLの区間に合わせて編集しました。

Windows用の録画編集ツールです。元動画を変更せず、選択した区間を除いたタイムラインと、その尺に合わせた字幕を作れます。

1. Windows x64版のZIPをすべて展開します。アプリ単体ではPythonやFFmpegの別途導入は不要です。インストーラー版はスタートメニューに登録します。どちらも未署名です。Resolve直接連携のみResolve側でPythonが必要です。
2. **PauseTrim.exe** を起動。無音のみ、AI 日本語、AI English、AI Autoを選んでから動画を開きます。初回のみWhisper smallを取得し、音声認識はPC内で行います。
3. 行をクリックして保持とカットを切り替えます。15秒以上の無音とAI候補は初期状態で保持します。設定変更後は再解析してください。
4. XMLを保存してResolveでタイムラインとして読み込むか、下の直接連携を使います。字幕SRTは別に書き出し、編集後のタイムライン先頭に配置します。カット変更後は再出力してください。

**直接連携**　ResolveでPythonを使える状態で、PauseTrim.py を上記のUtilityフォルダに配置します。「Resolve に送る」を押し、素材と同じfpsのプロジェクトで「ワークスペース → スクリプト → PauseTrim」を実行します。最後に送った1件を新しいタイムラインに反映します。プロジェクト保存は手動です。エラー時に途中のタイムラインが残る場合があります。

**対応素材**　固定fpsのMP4/MOV、映像1本、モノまたはステレオ音声1本、正方形ピクセル、開始タイムコード0を想定。無音検出はBGM、認識精度は録音状態に影響されます。言い直しは連続した同じ語句、フィラーは辞書にある語が対象です。意図した繰り返しや静かな発話を切らないよう確認してください。XMLとローカルの送信履歴には素材の絶対パスが残ります。

## Troubleshooting / よくある質問

| Symptom / 症状 | What to check / 確認すること |
| --- | --- |
| XML or Send disabled / 送信できない | Mark at least one cut and leave some footage. カット対象と残す映像が両方必要です。 |
| SRT disabled / 字幕を保存できない | Choose AI mode and analyze again. AIモードで再解析し、認識された語があるか確認してください。 |
| No silence detected / 無音が見つからない | Raise the threshold from −35 to −30 dB and review the new suggestions. 小声まで消さないよう候補を確認してください。 |

[Report an issue](https://github.com/gentojianbu-cpu/PauseTrim/issues) with your Resolve version, frame rate and reproduction steps. Remove local paths and private transcripts first. 不具合報告では素材のパスや個人情報を伏せてください。
