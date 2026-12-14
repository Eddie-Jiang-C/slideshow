# Eddie 的剪輯規則（給 Claude 讀）

這個 repo 是 Eddie 的 fork（原作者 feliperun/slideshow，MIT）。Eddie 把照片、影片丟給 Claude 並說
「剪輯／做影片／幫我剪」時，**不用再問一輪細節，直接照下面規則做**，做完把成品傳給他，再問要不要微調。

## 1. 先判斷素材，再選做法

| 狀況 | 做法 |
| --- | --- |
| 少量素材（約 10 個以內）、要 1 分鐘內的短片 | 用 `tools/quickcut/`（ffmpeg + Python，快、可精準控制） |
| 大量素材（幾十張以上）、要照時間排序、要踩音樂節拍、要拼貼 | 用本 repo 的 slideshow 流程（Remotion） |

## 2. 預設值（Eddie 沒特別說就照這個）

- **直式 1080×1920、30fps**，會直接傳 LINE／IG。他說橫式才改。
- **不加字幕**（他明確說過不要）。他要字幕才加。
- **語言：繁體中文**回覆。
- 長度：1 分鐘左右；他要短版再縮。
- 配樂：他沒給音樂就自己合成，風格看他說的（他選過「溫馨」和「可愛」）。不要用有版權的歌。
- 影片原聲保留但壓小（約 0.3 倍），以配樂為主。
- 結尾淡出，不要硬切。
- 檔名用中文，只用文字、數字、空格、`. _ -`，例如 `小小兜風日_可愛版.mp4`。
- 做完用 SendUserFile 傳出，回覆只講成果和一個下一步，不要流水帳。

## 3. 素材處理規則（踩過的坑）

1. **先看每個檔案的內容再排**：用 ffprobe 看長度、旋轉資訊；每支影片抽 6 格縮圖拼成一張來看。檔名順序不等於拍攝順序，用內容和 `creation_time` 排。
2. **iPhone .mov 帶旋轉 metadata**（rotation=-90）。ffmpeg 預設會自動轉正，不要再手動轉一次。
3. **照片要先 EXIF 轉正**（`ImageOps.exif_transpose`）。
4. **直式版面**：4:3 或橫式素材不要硬裁。前景完整放中間，背景用同一張縮小＋模糊鋪滿（人臉不會被切）。9:16 素材直接 scale 滿版。
5. **太短的片段（< 2 秒）不要剪進去**，除非他指定。丟掉要在回覆裡講一聲。
6. 照片停留 3–4 秒，加輕微推近／拉遠（zoom 1.0→1.07，ease），結尾那張可以停 7 秒。
7. 轉場統一用 0.7 秒交叉淡化。
8. 開頭第一個畫面要有人（Eddie 的女兒是主角），不要用空鏡開場。
9. 人物資料：Eddie 一家三口（爸爸、媽媽、年幼女兒）。女兒是主角，鏡頭多給她。

## 4. 環境注意事項（Claude 的雲端工作區）

- 只有 2 顆 CPU、沒有 GPU、**不能連外網**（只開放 npm／pip／GitHub）。
- Remotion 預設會去 `remotion.media` 下載瀏覽器 → 在工作區會失敗。已在 `src/rendering/render.ts` 加上環境變數：
  `SLIDESHOW_BROWSER_EXECUTABLE=/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell`
  （路徑若變了，用 `find / -name chrome-headless-shell` 找）。
- pnpm 在沒有 TTY 的環境要先 `export CI=true`。
- Remotion 很慢：30 秒、540×960 約 2 分鐘；1 分鐘 1080×1920 估計 10 分鐘以上。長片要先講，或改走 `tools/quickcut/`。
- `targetDurationSeconds` 太短會報「Duração impossível」，要拉長或減少素材。
- 渲染長任務要設足夠 timeout（`timeout` 參數 ≥ 600000 ms）。
- 驗證：只抽幾張靜態畫面看（`ffmpeg -ss` 放在 `-i` 前面），不要整支重看；確認過再一次編碼。

## 5. tools/quickcut/ 是什麼

2026-12-12 做「小小兜風日」時寫的快速剪輯腳本，可當範本改：

- `build.py`：把每個片段（影片／照片）轉成 1080×1920 的小段。照片有推近動畫、影片有模糊背景。`segs` 清單決定順序、時長、來源。
- `final.py`：把小段用交叉淡化接起來，混入配樂和原聲，輸出 mp4。
- `music.py`：溫馨風（慢速音樂盒＋鋼琴琶音，F 大調）。
- `music_cute.py`：可愛風（112 BPM，鐵琴＋木琴＋沙鈴，C 大調）。

腳本裡的素材路徑是當時的，換新素材時改 `segs` 即可。

## 6. 不要做的事

- 不要把 Eddie 的照片、影片、成品 mp4 commit 進 repo（`.gitignore` 已擋 `media/`、`output/`）。
- 不要拿 `harshita713lab/Auto-reel-generator` 的程式碼進來：它沒有 LICENSE 檔，授權不明確。
