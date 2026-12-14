# PauseTrim 1.0

Review silence, repeated takes and filler words before cutting a recording in DaVinci Resolve. PauseTrim builds a new timeline and exports captions timed to the cuts you selected. Your source file stays intact.

## Windows quick start

1. Install Python 3.10 or 3.11 with Tk, and put FFmpeg and ffprobe on PATH. For local speech recognition run `python -m pip install -r requirements.txt` in this folder.
2. Launch **Start-English.cmd**. Select silence only, Japanese, English or automatic speech detection, then choose an MP4 or MOV. AI mode downloads the multilingual Whisper small model on first use. Inference runs on the CPU.
3. Review the rows. Click to switch between Cut and Keep. Silence of 15 seconds or longer, fillers and consecutive repeated phrases start as Keep. Rerun analysis after changing settings.
4. Save XML and import it as a timeline in Resolve, or use the integration below. Save SRT separately and place it at the start of the edited timeline. Export captions again whenever cuts change. Existing files are never overwritten by these exports.

### Resolve integration

Copy **PauseTrim.py** to `%APPDATA%\Blackmagic Design\DaVinci Resolve\Support\Fusion\Scripts\Utility` with Python available to Resolve. In the app select **Send to Resolve**. Open the intended project at the source frame rate and run **Workspace → Scripts → PauseTrim**. This consumes the latest pending edit on success. The script imports the source, creates a timeline and checks V1/A1 positions, durations and source offsets. Save the project manually. Failed imports may leave partial timelines.

### Limits and privacy

Use a single constant-rate video stream, one mono or stereo audio stream, square pixels and zero source timecode. Frame rate detection is approximate. The bridge was tested with Resolve 20.2.1 on Windows at 30 fps. Other versions and rates may differ. Review sync and listen to edits before delivery.

Whisper may omit hesitation sounds or misrecognize speech. Suggestions match a short filler list and adjacent repeated tokens, not paraphrases. SRT uses recognized word midpoints and starts at zero. Music can mask silence. Audio stays on the machine. XML and local jobs in `%LOCALAPPDATA%\PauseTrim` contain absolute paths. Keep those files private.

Run tests with `python -B -m unittest`. MIT covers the code here. FFmpeg, Resolve, Python dependencies and model weights are separate.

## 日本語ガイド

Windows用の録画編集ツールです。元動画を変更せず、選択した区間を除いたタイムラインと、その尺に合わせた字幕を作れます。

1. Python 3.10または3.11（Tk付き）、FFmpeg、ffprobeを用意します。AI機能を使う場合はこのフォルダで `python -m pip install -r requirements.txt` を実行します。
2. **Start.cmd** を起動。無音のみ、AI 日本語、AI English、AI Autoを選んでから動画を開きます。初回のみWhisper smallを取得し、音声認識はPC内で行います。
3. 行をクリックして保持とカットを切り替えます。15秒以上の無音とAI候補は初期状態で保持します。設定変更後は再解析してください。
4. XMLを保存してResolveでタイムラインとして読み込むか、下の直接連携を使います。字幕SRTは別に書き出し、編集後のタイムライン先頭に配置します。カット変更後は再出力してください。

**直接連携**　ResolveでPythonを使える状態で、PauseTrim.py を上記のUtilityフォルダに配置します。「Resolve に送る」を押し、素材と同じfpsのプロジェクトで「ワークスペース → スクリプト → PauseTrim」を実行します。最後に送った1件を新しいタイムラインに反映します。プロジェクト保存は手動です。エラー時に途中のタイムラインが残る場合があります。

**対応素材**　固定fpsのMP4/MOV、映像1本、モノまたはステレオ音声1本、正方形ピクセル、開始タイムコード0を想定。無音検出はBGM、認識精度は録音状態に影響されます。言い直しは連続した同じ語句、フィラーは辞書にある語が対象です。意図した繰り返しや静かな発話を切らないよう確認してください。XMLとローカルの送信履歴には素材の絶対パスが残ります。
