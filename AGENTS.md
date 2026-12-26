# 跨電腦專案管理三技能（agent-project-flow）

> 跨 Agent 的專案藍圖（AGENTS.md 開放標準），每個 session 都會讀。Claude Code 由 `CLAUDE.md` 的 `@AGENTS.md` 載入本檔。

## 專案簡介

`project-init`／`project-startup`／`project-shutdown` 三個全域技能的正本，讓專案能在任何電腦、任何 Agent 之間接續，口令是「初始化專案」「開工」「收工」。技能會自動偵測工具鏈，做到本機能達成的最高層級（L1 本地／L2 GitHub／L3 Obsidian）。另外放五支跨專案檢查器（`tools/`）與跨平台約定（`platform.md`）。

## 待辦

- [ ] 新格式實跑驗證：空資料夾跑一次「初始化專案」，換了新格式的專案跑「開工」
- [ ] 規則分層實測：在拆過 `docs/rules/` 的專案開新對話交辦一件小事，確認 Agent 真的先讀完規則檔再動手（目前只驗到它說得出該讀哪一份）
- [ ] macOS 與 Windows on ARM 實測：macOS 完全沒跑過；Windows on ARM 的筆電已在用，但 `platform.md`〈Windows on ARM〉仍標著尚未實機驗證，要逐條核對

## 專案專屬規則

**技能**

- 本資料夾是三技能的正本。改動一律改這裡，改完說「同步技能」，交給全域技能 `skill-sync` 覆蓋安裝副本。同步的做法與驗證方式不要抄一份到本 repo
- 這台電腦的技能安裝來源永遠是本機這個資料夾。README〈安裝〉的 `git clone` 是寫給外部使用者的，不是我方的安裝或更新途徑
- 改完技能要開新對話才生效：技能本體在 session 開始時就被快照，描述清單卻會即時刷新，別被它騙過去。要判斷載到哪一版，比對載入內容的特徵字串與磁碟檔案的 hash，不要用檔案時間或程序啟動時間推論。四家 Agent 與隱性觸發一律比照這個保守假設
- 不要把三技能的「步驟 0」加回來（已決定不裝 chezmoi，dotfile 漂移檢查整個不做）
- 每個專案都一樣的約定，正本是 `skills/project-startup/SKILL.md`〈通用約定〉。要改就改那裡，不要抄回本檔或各專案的 `AGENTS.md`
- 「規則放哪裡」的判斷順序，正本是 `skills/project-shutdown/SKILL.md` 步驟 4。技能與範本都照它，要改就從那裡改起
- 各專案 `AGENTS.md`〈工作約定〉的四條以 `skills/project-init/templates/agents.template.md` 為準。「同步：」那一條的寫法不能改，開工與收工靠它找 GitHub 與 Obsidian 的位置

**檢查器（`tools/`，都只讀不寫）**

- 五支都一樣：不帶參數掃所有同層專案，帶路徑只掃指定的專案；只掃 git 追蹤中的檔案，新檔要先 `git add`。豁免寫在該 repo 根目錄的豁免檔並附理由，數量印在總結裡
- `check-platform.py`：改完跨平台相關的東西就跑。規則、三種豁免與自動放行的情形都在 `platform.md`，寫跨平台的路徑或 PowerShell 前先讀它。這支檢查器與各 repo 的 `.platform-ok` 不要移除：自己不用 macOS，但下載的人可能會用
- `check-deps.py`：改完跨 repo 引用、README 安裝段或技能定位程式碼就跑。豁免寫 `.deps-ok`（`skill:<技能名>` 或檔案路徑），或行內 `deps-ok` 註解
- `check-skills.py`：改了技能位置、名稱或描述就跑。豁免寫 `.skills-ok`（一行一個技能名）
- `check-agents.py`：改了 `AGENTS.md` 或 `docs/rules/` 就跑，查長度、指到的檔案在不在、有沒有漏列。豁免寫 `.agents-ok`（檔案路徑）。長度門檻同時寫在工具的 `MAX_LINES`／`MAX_CHARS`、`skills/project-shutdown/SKILL.md` 與藍圖範本，要改就一起改
- `check-drive-revert.py`：懷疑雲端硬碟把檔案倒回舊版時跑，全掃約一分鐘。代號與修法在檔頭，豁免寫 `.revert-ok`（路徑前綴）
- 公開懶人包裡給初學者用 `powershell.exe`（5.1）跑的 `.ps1` 必須帶 BOM，已列進各自的 `.platform-ok`，不要清
- 改了檢查器就跑測試：`python -m unittest discover -s tests`（約一分鐘，只用標準函式庫）。每個測試在系統暫存資料夾建假專案，不碰真的專案；新增或修改規則時補一個對應的測試。測試檔裡刻意寫了被禁的寫法，已列進本 repo 的 `.platform-ok`、`.deps-ok`

**依賴與技能放置的政策（`check-deps.py`、`check-skills.py` 執行的就是這幾條）**

- `agents/` 底下每個 repo 都要能單獨下載就用。❌ 不可用路徑指到別的 repo；❌ 程式碼找全域技能不可只找 `~/.claude/skills/`，四家 Agent 的目錄都要找
- 基本必裝的 `agent-setup-guide`、`teach-file-toolkit` 可以直接依賴，但 README 要有〈前置安裝〉附安裝網址，找不到時的錯誤訊息也附網址。這份名單同時寫在工具的 `BASE_REPOS`，要改就兩邊一起改
- 其他 repo 的技能只能選用：README 附網址並標「選用」，找不到就跳過並告知，不可讓主流程壞掉
- 維護用的 `agent-project-flow`、`agent-skill-sync`、`media-toolkit` 只服務維護流程，不算功能依賴。`media-toolkit` 同步出去的副本，檢查器自動略過，要改就改正本
- 專案級技能不可裝到全域，也不可與全域技能同名。「全域」以 `.skill-install/` 安裝清單所有電腦的聯集為準

**全 `agents/` 的決定**

- 原作者的頻道品牌不要加回來（頻道推廣署名、YouTube 連結、影片集數綁定）。保留三樣：各 repo `LICENSE`／`LICENSE-ASSETS.md` 的原始著作權行（永遠不可刪）、出處說明裡「原作者三師爸（`mathruffian-dot`）、本專案為改作版本」一句、`mathruffian-dot` 的上游 URL。`agent-sensebar-vault` 整個 repo 例外不動
- 公開 repo 的舊 commit 裡仍留著當年的 `handoff.md`。要不要重寫歷史尚未決定；使用者明確決定之前，不要當成待辦處理
- commit 的作者信箱用 GitHub noreply（`252014858+changyiwu@users.noreply.github.com`），不用個人信箱
- `slides-staff-share/ep01/DEMO/` 底下的 `(1)`／`(2)`／`(3)` 檔是示範素材，不是同步殘留，含真實學籍資料，不要清
- 專案若有「四家 Agent 對等」之類的規則，要寫明〈Claude Code 專屬〉一節是例外
- 家目錄的設定不在雲端硬碟，不會跟著到新電腦，每台要手動補：全域指示檔（`~/.claude/CLAUDE.md` 等），以及 `~/.gitconfig` 的 `user.email`（上面那個 noreply）與 `init.defaultBranch main`

## 工作約定

- 同步：GitHub `changyiwu/agent-project-flow`（公開）；Obsidian 筆記 `agent-project-flow/專案工作流程.md`。
- 開工先讀 `handoff.md`，收工整份重寫。它不進 git，只放下一個 session 要用的事。
- 本檔只放長期有效的規則。歷史、決策理由、踩坑經過寫 Obsidian 筆記，或看 `git log`。
- 回應與文件用繁體中文。產出放 `output/`，不進 git。

## Claude Code 專屬

- 絕不可用 Write／Edit 重建 `~/.claude/skills/` 等安裝副本，一律走 `skill-sync`
- 驗證 `CLAUDE.md` 橋接有沒有生效：看 `/context` 的 Memory files 有沒有列到 `CLAUDE.md`。若改走原生讀取，`AGENTS.md` 不會出現在那份清單，要看 session 開頭的 `AGENTS.md loaded:` 那行
