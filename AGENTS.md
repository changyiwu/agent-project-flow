# 跨電腦專案管理三技能（agent-project-flow）（專案藍圖）

> 本檔為跨 Agent 通用的專案藍圖（AGENTS.md 開放標準）。任何 Agent 的每個 session 都應先讀本檔＋`handoff.md`。
> Claude Code 自 v2.1.277 起可原生讀 `AGENTS.md`，但**有 `CLAUDE.md` 時就只讀 `CLAUDE.md`**（預設 `claude-md-or-agents-md`），所以本專案一律保留 `CLAUDE.md` 的 `@AGENTS.md` import（`CLAUDE.md` 只有這一行）；Claude 專屬規範寫在本檔〈Claude Code 專屬〉一節。

## 專案簡介

維護並改進 `project-init`／`project-startup`／`project-shutdown` 三個 Agent 技能，讓專案能在**任何電腦、任何 Agent** 之間無縫接續。三個口令搞定一切：「初始化專案」「開工」「收工」。技能會自動偵測工具鏈，做到本機能達成的最高層級（L1 本地／L2 GitHub／L3 Obsidian）。

## 關鍵時程

<!-- 目前無固定時程 -->

## 目標與路線圖

- [x] 階段一：三技能成形（project-init / startup / shutdown）＋ README 說明
- [x] 階段二：本專案自身完成初始化（AGENTS.md ＋ handoff.md ＋ git ＋ Obsidian）
- [ ] 階段三：跨電腦實測（在另一台電腦「開工／收工」驗證流程；**現在也包含 macOS 與 Windows on ARM（RTX Spark 筆電）實測**——ARM 的修正 2026-10-11 已依套件解析結果先做，規則見 `platform.md`〈Windows on ARM〉）
- [ ] 階段四：依實測回饋調整技能內容——**已有第一批（2026-09-20，Windows 端就測得出來的部分）**：`startup` 加藍圖檔前置檢查、`shutdown` 加刪除閘門，兩者都來自雲端硬碟同步殘留事件；其餘仍待階段三的 macOS 回饋
- [x] 階段五：既有 30 個專案依「時效性」規則整理完畢（`AGENTS.md` 移除 17 個 `## 最近進度`、30 個補上職責護欄；`handoff.md` 的 ⚠️ 從約 180 條分流到 33 條；缺漏的歷史先回填 Obsidian 才刪）
- [x] 階段七：全 `agents/` 移除原作者頻道品牌署名（8 個 repo 已改）——`LICENSE`／`LICENSE-ASSETS.md` 與各 repo 一句原作者歸屬保留，`agent-sensebar-vault` 整個 repo 例外不動
- [x] 階段六：跨平台改造（Windows ↔ macOS）——`platform.md` 定案（pwsh 7 唯一、路徑原則、能力分級）、`skill-sync` 與三技能改雙平台、`tools/check-platform.py` 建立可執行檢查、`teach-file-toolkit`／`media-voice-clone`／`agent-speak`／`slides-staff-share`／`agent-clasp-gas` 完成移植。**未在 macOS 實測過，那是階段三**
- [x] 階段八：藍圖檔名統一為大寫 `AGENTS.md`（36 個 repo 改名、384 處引用更新，3 個原本就是大寫）——Claude Code v2.1.277 起原生支援 `AGENTS.md`，但經評估**保留 `CLAUDE.md` 橋接檔**，理由見〈工作約定〉
- [x] 階段九：全 `agents/` 的 `CLAUDE.md` 精簡為一行 `@AGENTS.md`（2026-10-04）——9 個 repo 的 Claude 專屬規範搬進各自 `AGENTS.md`〈Claude Code 專屬〉，`project-init` 範本同步改
- [x] 階段十：全 `agents/` 產出統一放 `output/`（2026-10-21）——37 個 `AGENTS.md` 加規則、`project-init` 範本與 `.gitignore` 內建；`media-short-film`（`out/`）、`media-3d-studio`（`renders/`、`exports/`）、`draw` 技能（`slides/generated/`）等既有路徑全數搬遷。**實際重跑短片管線與 3D 渲染尚未驗證**

## 資料夾結構

```
agent-project-flow/
├─ README.md                 # 技能包說明、安裝方式（同步改指向 skill-sync 技能）
├─ AGENTS.md                 # 本檔：專案藍圖
├─ CLAUDE.md                 # 橋接檔（@AGENTS.md，讓 Claude Code 也載得到藍圖）
├─ platform.md               # 跨平台約定（Windows ↔ macOS）：路徑原則＋四個不報錯的坑
├─ handoff.md                # 交接檔（每次收工必更新；已 gitignore，只走雲端硬碟）
├─ skills/                   # 三技能正本（全域技能正本一律放 skills/，資料夾名 ＝ name）
│  ├─ project-init/
│  │  ├─ SKILL.md               # 「初始化專案」技能
│  │  └─ templates/
│  │     ├─ agents.template.md  # 專案藍圖範本
│  │     ├─ claude.template.md  # CLAUDE.md 橋接檔範本
│  │     ├─ handoff.template.md # 交接檔範本
│  │     └─ readme.template.md  # README.md 範本（給人看的專案說明）
│  ├─ project-startup/SKILL.md  # 「開工」技能
│  └─ project-shutdown/SKILL.md # 「收工」技能
├─ tools/
│  ├─ check-platform.py      # 跨平台檢查器（把 platform.md 的規則變成可執行檢查，跨 repo 掃）
│  ├─ check-deps.py          # 跨 repo 依賴檢查器（每個 repo 單獨下載也要能用，跨 repo 掃）
│  ├─ check-skills.py        # 技能放置檢查器（全域放 skills/、專案級正本＋Claude 入口，跨 repo 掃）
│  └─ check-drive-revert.py  # 雲端硬碟回溯檢查器（` (1)` 檔、工作區被倒回舊版、.git 被倒回，跨 repo 掃）
└─ .claude/settings.local.json
```

## 同步層級（本專案初始化至第 3 層級）

| 層級 | 平台 | 位置 | 讀取時機 |
|------|------|------|---------|
| L1 | 本地（GDrive） | `AGENTS.md`＋`handoff.md`（不進 git，只走雲端硬碟）＋`CLAUDE.md`（橋接） | 每個 session |
| L2 | GitHub | https://github.com/changyiwu/agent-project-flow （公開） | 指定時 |
| L3 | Obsidian | `agent-project-flow/專案工作流程.md` | 有需要時 |

## 三個檔案的職責（依「時效性」分家，不是依「詳細程度」）

| 檔案 | 時效 | 寫入方式 | 放什麼 |
|------|------|---------|--------|
| `handoff.md` | **只對下一個 session 有效**，過期即丟 | 每次收工整份重寫 | 做到哪、下一步、**這次**的暫時 workaround |
| `AGENTS.md`（本檔） | **長期有效**，每個 session 都適用 | 只有規則本身變了才改 | 目標、路線圖、常設規則、結構 |
| Obsidian／`git log` | **歷史**：發生過什麼、為什麼 | 只增不刪 | 決策紀錄、踩坑完整版、逐次進度 |

驗收標準：**`handoff.md` 整份刪掉，不應損失任何長期資訊**——會的話代表該升級進本檔卻沒升級。

**本檔不要出現的東西**：❌ `## 最近進度`／逐次工作紀錄（本檔曾有一節，2026-08-03 移除——內容在 Obsidian「🗓️ 最近更動紀錄」條條都有）、❌ 決策理由與踩坑完整版（在 Obsidian「🧠 決策紀錄」「🕳️ 踩坑筆記」）。踩過的坑只把**結論**收斂成一條祈使句寫進下面的〈工作約定〉，原因留 Obsidian。

## 工作約定

- 任何 Agent、任何電腦：**開工先讀 `handoff.md`，收工必更新 `handoff.md`**
- `handoff.md` **不進 git**（含真實電腦名與本機絕對路徑），已列入 `.gitignore`，跨電腦靠雲端硬碟同步——不要把它加回版控
- 修改共用檔案前先讀最新內容，避免覆蓋其他 Agent 的變更
- 所有回應與文件使用繁體中文
- 修改前先確認計畫，優先保留原有資料結構
- **本資料夾是技能原始檔**。改動一律改這裡，改完說「同步技能」，委派全域技能 `skill-sync`（`agent-skill-sync` 專案）覆蓋安裝副本。**同步的做法、驗證方式、注意事項都不要抄一份到本 repo**——只該有一份，在那個技能裡
- **這台電腦的技能安裝來源永遠是本機這個資料夾，不是任何遠端 repo**。README 的〈安裝〉`git clone` 是寫給外部使用者的步驟，**不要**拿來當我方的安裝／更新途徑；要更新安裝副本就從本資料夾走 `skill-sync`
- **`.mcp.json` 是本機專屬、已 gitignore，不要加回版控**。換到別台電腦（含 mac）要自己寫一份，不可直接沿用 Windows 這份
- **不要把三技能的「步驟 0」加回來**（已決定不裝 chezmoi，dotfile 漂移檢查整個不做）
- 寫任何要跨 Windows／macOS 的路徑或 PowerShell 前，先讀 `platform.md`。核心一條：**路徑一律相對 cwd 或往上找，不要解析「雲端硬碟根」**（例外只有全域技能，它沒有 cwd 可當錨點）；電腦名一律 `[Environment]::MachineName`，不可用 `$env:COMPUTERNAME`（macOS 是空字串且不報錯）
- **跨平台檢查器 `check-platform.py` 與各 repo 的 `.platform-ok` 不要移除**。2026-12-11 曾以「近期不用 macOS」為由移除，同日恢復：自己不用 macOS，但 repo 公開後下載的人可能會用
- 改完跨平台相關的東西，跑 `python tools/check-platform.py` 驗一次（不帶參數＝掃所有同層專案）。**只掃 git 追蹤中的檔案**——本機專屬的 `_work/`、`.mcp.json`、`settings.local.json` 因此自動排除，代價是還沒 commit 的新檔也掃不到。**豁免有三種**：①整檔平台專屬用 repo 根目錄的 `.platform-ok`（以 `/` 結尾的項目豁免整個資料夾，只給原樣收錄的第三方上游程式碼用）；②檔案跨平台但個別行包在 `if ($IsWindows)` 裡，用行內 `platform-ok:` 註解；③教學文件裡標了平台的程式碼區塊，**同一節裡 Windows 與 macOS 兩邊都在**時自動靜音，兩邊對稱（只放行 Windows 的話，補出來的 macOS 版寫 `.venv/bin/python` 反而製造新誤報）。不可用行內註解代替——那些區塊是給初學者整段複製貼上的，註解會被一起貼走。三種豁免的數量分開印在總結裡——**看得見的豁免才叫豁免**。另有兩種情形工具自己放行，不必標：同一行兩平台都寫了的直譯器路徑（`"Scripts/python.exe" if os.name == "nt" else "bin/python"`，算進靜音數）；`.ps1` 的整行註解裡的字面反斜線（註解不會執行，等同散文，不計數）
- 自動靜音**只認明確標了平台的區塊**。文件裡「Windows 版在上、macOS 版在下但上面那塊沒標題」的寫法仍會命中，該補的是標題（例如 `**Windows（PowerShell）**`），不是去放寬工具。標題要**自成一行**——圍籬前最近的非空行若是說明的續行，就配不到對
- **每個 repo 都要能單獨下載就用**（`agents/` 底下的 repo 隨時可能公開，使用者不會全部都裝）。依賴分三級：①基本必裝 repo `agent-setup-guide`、`teach-file-toolkit` 可以直接依賴，但 README 要有〈前置安裝〉附安裝網址，找不到時的錯誤訊息也附網址；②其他 repo 的技能只能**選用**，README 要附網址並標「選用」，找不到時跳過並告知，不可讓主流程壞掉；③維護用 repo（`agent-project-flow`、`agent-skill-sync`、`media-toolkit`）只服務維護工作流程，不算功能依賴。❌ 不可用路徑指到別的 repo（`../<repo>/`、`agents/<repo>/`）；❌ 程式碼找全域技能不可只找 `~/.claude/skills/`，四家 Agent 的目錄都要找
- 改完跨 repo 引用、README 安裝段或技能定位程式碼，跑 `python tools/check-deps.py`（不帶參數＝掃所有同層專案，同樣只掃 git 追蹤中的檔案）。不是真依賴的（歷史紀錄、只有維護者能重生的素材）寫進該 repo 根目錄的 `.deps-ok`（`skill:<技能名>` 或檔案路徑，**每行附理由**），或行內加 `deps-ok` 註解；`media-toolkit` 同步的副本自動略過，要改就改正本。豁免數量印在總結裡。基本必裝 repo 名單寫在工具的 `BASE_REPOS`，改名單兩邊一起改
- **技能放哪裡依「裝不裝全域」決定**：①會裝到全域的技能，正本放 repo 根目錄的 `skills/<資料夾>/`，**不要**另在 `.claude/skills/` 放入口檔（裝到全域後到處都能觸發，入口多餘，還會讓 `skill-sync` 撞名）；②專案級技能的正本放 `.agents/skills/<名>/`，Claude Code 入口放 `.claude/skills/<名>/SKILL.md`——frontmatter 只有與正本相同的 `name`、`description`，內文叫 Claude 去讀 `.agents/skills/<名>/SKILL.md`，資料夾裡不放別的檔案，不複製正本；專案級技能不可裝到全域，也不可與全域技能同名。「全域」以 `.skill-install/` 安裝清單所有電腦的聯集為準。改了技能位置、名稱或描述，跑 `python tools/check-skills.py`；豁免寫進該 repo 根目錄的 `.skills-ok`（一行一個技能名，`#` 後**必附理由**）。`skills/` 底下資料夾名 ≠ `name`、放了沒裝，只印警告
- **「一律無 BOM」有一個例外：公開懶人包裡給初學者用 `powershell.exe`（5.1）跑的 `.ps1`**。初學者的 Windows 預設沒有 pwsh 7，而 5.1 會把無 BOM 的 UTF-8 當 ANSI 讀、中文全爛。那些檔案的 BOM 是必要的，已列進各自的 `.platform-ok`，不要清
- **30 個公開 repo 的 git 歷史怎麼處理，尚未決定**：舊 commit 裡仍留著當年的 `handoff.md`。要清得重寫歷史＋強制推送 30 個 repo，屬不可逆操作。**在使用者明確決定之前，不要當成待辦逕行處理**
- **改完技能要開新對話才生效**——技能**本體**在 session 開始時就被快照，同步後在同一個對話裡呼叫，載到的仍是舊版。2026-09-20 直接觀察：同一對話內同步完再顯式呼叫 `shutdown`，載入內容是舊的，而磁碟上安裝副本的 sha256 已與原始檔相同。**技能「描述」清單會即時刷新、「本體」不會**——描述變新了不代表本體也新了，別被它騙過去。判斷一律用**直接法**：比對載入內容裡的特徵字串與磁碟檔案 hash。❌ **不可**再用「副本 mtime vs `Get-Process claude` 的 `StartTime`」下結論——那是間接推論，只排除得了「程序重開」，證明不了載到的是新內容；同一天稍早正是用它寫出「即時讀磁碟」的錯誤結論（2026-08-03 也錯過一次，這條規則已來回錯兩次）。Codex／OpenCode／Antigravity 三家與隱性觸發同樣未驗證，一律比照保守假設
- **所有檔案一律 UTF-8 無 BOM**（`.md`／`.ps1`／`.py` 都是，沒有例外）。`SKILL.md` 帶 BOM 會讓 frontmatter 解析失敗、技能觸發不了。舊的「`.ps1` 必須含 BOM」已隨 5.1 退場而廢止，詳見 `platform.md`
- **`~/.claude/CLAUDE.md` 這類全域設定不在雲端硬碟裡，不會自動跟著到新電腦**。每台新機器都要手動補（vault 路徑解析那段是必補項）。雲端硬碟同步的只有 `agents/` 底下的專案，家目錄的 dotfile 不在其中
- PowerShell 一律 **pwsh 7**，不支援 Windows PowerShell 5.1；跨平台能力不強求對等，mac 上沒有的能力要明說、不靜默降級（見 `platform.md`）
- **GDrive 上的 repo 一律以 git 為準，不以檔案內容或時間戳為準**。`git status` 出現 `MM` 但 `git diff HEAD` 為空時只是 LF/CRLF 差異，`git add --renormalize .` 可消除
- **原作者的頻道品牌不要加回來**。2026-08-22 依使用者決定，全 `agents/` 移除「三師爸 Sense Bar」「@sensebar」等頻道推廣署名、YouTube 連結與影片集數綁定（本 repo 的 README 也不再自稱「EP06 懶人包」）。保留的只有兩種：各 repo `LICENSE`／`LICENSE-ASSETS.md` 的原始著作權行（MIT 保留義務，**永遠不可刪**），以及出處說明裡「原作者三師爸（`mathruffian-dot`）、本專案為改作版本」一句。`mathruffian-dot` 的上游 URL 一律保留——那是安裝指令與出處追溯要用的。例外：`agent-sensebar-vault` 整個 repo 不動，它的存在目的就是抓該頻道字幕。
- PowerShell 裡 `'@{u}'` **一定要用單引號包起來**，裸的 `@{` 會被當成 hashtable 語法、直接噴解析錯誤
- **跨 Agent 藍圖的檔名一律是大寫 `AGENTS.md`**（開放標準的正式拼法，也是 Claude Code 原生辨識的拼法）。2026-09-20 全 `agents/` 36 個 repo 由舊的小寫 `agents.md` 統一改名。Windows 與 macOS 的檔案系統大小寫不敏感，**在這兩台永遠測不出檔名拼錯**，所以命名靠約定顧、不要靠實測；改名一律 `git mv -f`（`core.ignorecase=true` 時不加 `-f` git 看不到改名）
- **雲端硬碟同步的 repo 禁止純大小寫改名**。Google 雲端硬碟套用不了這種改名（兩端檔案系統都大小寫不敏感），另一台收到的會是「舊檔被刪＋新檔落成 `AGENTS (1).md`」——藍圖在磁碟上消失，而 `CLAUDE.md` 的 `@AGENTS.md` import **靜默失敗**（不報錯，只是整份藍圖沒載到）。2026-09-20 階段八改名後，36 個 repo 在第二台全中，沒中的 3 個正是原本就大寫、沒改名的。必須改大小寫時走**兩段式**：`X.md → X-tmp.md`，等雲端同步完成再 `X-tmp.md → NEWNAME.md`。已中招的修法是 `git checkout -- AGENTS.md` 還原後刪掉 `(1)` 副本，**刪前一定先 `cmp` 確認副本與 `git show HEAD:AGENTS.md` 逐位元組相同**；不同就停下來問，不要自己選一份
- **懷疑雲端硬碟把檔案倒回舊版時，跑 `python tools/check-drive-revert.py`**（不帶參數＝掃所有同層專案，約一分鐘；只讀不寫）。它抓三種長相：新版被擠成 ` (1)`（D1）、檔名不變但內容退回某次 commit 之前——常混著幾行新改動，看起來像一般未提交修改（R1／R2）、`.git` 跟著一起倒回而 `git status` 看似乾淨（G1／G2）。**以 git HEAD 為準**：被回溯的追蹤檔一律 `git checkout HEAD -- <檔>` 再補回真正的新改動，不要憑檔名或修改時間猜哪份新（2026-12-10 實例：`(1)` 版反而是舊的）。豁免寫進該 repo 根目錄的 `.revert-ok`（路徑前綴，`#` 後**必附理由**）。git 管不到的未追蹤檔（`output/`、`.mcp.json`）只換內容不換檔名時查不出來；`handoff.md` 只能間接比對 Obsidian（H1，警告）
- 掃雲端硬碟同步殘留時，**`slides-staff-share/ep01/DEMO/` 底下的 `(1)`／`(2)`／`(3)` 檔是示範素材、不是殘留**——已被 `.gitignore` 排除、含真實學籍資料，不要順手清
- **`CLAUDE.md` 橋接檔不要刪**。Claude Code 已能原生讀 `AGENTS.md`，但那是**二選一**不是兩份都讀：有 `CLAUDE.md` 就完全不碰 `AGENTS.md`。留著 import 不會讀兩次，且有四種場合原生讀不到（Amazon Bedrock、telemetry 停用、`disableAllHooks`／`allowManagedHooksOnly`、安裝或升級後的第一個 session）——跨電腦跨 Agent 正是本專案的承諾，不能賭
- **`CLAUDE.md` 只放一行 `@AGENTS.md`，不要再往裡面加內容**。Claude 專屬規範一律寫在 `AGENTS.md` 末尾的〈Claude Code 專屬〉一節（沒有就不設這節）——規範只有一處，那四種場合也靠 import 照樣載到。2026-10-04 全 `agents/` 已改成這個形式。專案若有「四家對等」之類的規則，要寫明〈Claude Code 專屬〉一節是例外
- 驗證橋接生效的方式**依載入途徑而不同**：走 `@AGENTS.md` import 就看 `/context` 的 **Memory files** 有沒有列到 `CLAUDE.md`；若哪天改走原生讀取，`AGENTS.md` **不會**出現在 `/memory` 與 `/context` 的清單裡，要改看 session 開頭的 `AGENTS.md loaded:` 那行——用錯方式會得到假陰性
- **產出一律放 `output/`**：本專案產生的檔案或資料夾（成品、匯出、報表、生成圖、渲染等）預設放專案根目錄的 `output/`，不另開 `outputs/`、`exports/`、`generated/`、`out/` 之類的資料夾，方便找；`output/` 不進 git。部署工具指定的建置目錄（`dist/`、`build/`）不在此限

## Claude Code 專屬

- 改技能一律改本資料夾的原始檔，改完說「同步技能」交給 `skill-sync` 技能覆蓋各家安裝副本；**絕不可用 Write/Edit 重建 `~/.claude/skills/` 的安裝副本**