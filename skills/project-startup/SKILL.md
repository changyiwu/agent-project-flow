---
name: project-startup
description: 開工接續助手（三層級自動偵測）。當使用者說「開工」、「開始工作」、「我來了」、「上次做到哪」、「我們繼續」、「接下來呢」、「接續工作」、「來吧」等任何要接續上次工作的請求時，請一定要使用此技能。本技能會讀取 AGENTS.md 專案藍圖與 handoff.md 交接檔、檢查 git 狀態（含遠端 fetch）、辨識上次是否在另一台電腦收工、建議下一步該做什麼。
---

# 開工接續助手（三層級）

新對話開始時，幫使用者快速進入「上次做到哪」的脈絡，避免從零開始解釋。

## 核心原則

1. **開工是「讀」、收工是「寫」**——本技能只讀、只報告，不改任何檔案。**唯一例外**是把雲端硬碟弄丟的檔案從 git 還原（見 L1 步驟 1）——那是取回 git 裡已有的內容，不是產生新內容
2. **不主動 `git pull`**（避免覆蓋本地未 commit 變動，只提醒「要不要 pull」）
3. **30 分鐘內 fetch 過就跳過**（避免單台多對話冗餘）
4. **Obsidian 有需要才讀**——L3 筆記是詳細背景資料，開工預設不讀、只列出路徑
5. 跟收工（project-shutdown）技能是**對偶關係**：收工存進去、開工讀出來

## 層級偵測（開工看「這個專案」建到哪層）

- **L1**：專案有 `AGENTS.md`／`handoff.md` → 讀
  - 你是 **Claude Code** 且專案有 `AGENTS.md`、卻沒有 `CLAUDE.md`（或 `CLAUDE.md` 裡沒有 `@AGENTS.md`）→ 藍圖這個 session **沒被自動載入**。用 Read 工具把 `AGENTS.md` 讀進來照常開工，並在回報最後提醒：「這個專案缺 `CLAUDE.md` 橋接，要不要補一行 `@AGENTS.md`？」
- **L2**：專案有 `.git` → 做 git 檢查
- **L3**：`AGENTS.md` 裡以「同步：」開頭的那一條登記了 Obsidian 筆記路徑（通常是〈工作約定〉第一條；寫「未啟用」或找不到這一條就是沒有），且 Obsidian MCP 可用 → 列出筆記路徑（不主動讀）

> 注意：偵測依據是「專案有什麼」，不是「電腦有什麼」。低層級電腦打開高層級專案時做得到的照做、做不到的註明（優雅降級）。

## 開工 SOP（依序執行）

### L1：讀藍圖與交接檔（永遠執行）

1. **先確認藍圖檔真的在**（雲端硬碟同步殘留檢查，幾秒鐘的事，**專案有 `.git` 才驗得了**）：
   - `AGENTS.md` 磁碟上沒有、`git ls-files` 卻有它 → 雲端硬碟把**純大小寫改名**搞砸了（見下方〈通用約定〉）。
     找同目錄的 `AGENTS (1).md`／`*衝突的複本*`／`*conflicted copy*`：
     用 `cmp` 跟 `git show HEAD:AGENTS.md` 比，**逐位元組相同**才 `git checkout -- AGENTS.md` 還原、
     並把副本移走（別直接 `rm`，先搬到暫存處留底）；**內容不同就停下來問使用者**，不要自己選一份
   - `CLAUDE.md` 裡每個 `@檔名.md` 的 import 目標都要存在。少一個 → 那份 import **靜默失敗**，
     不報錯、但整份藍圖這個 session 根本沒載到。先修再開工，別用沒載到藍圖的狀態繼續
   - **這個檢查一命中，八成不只這個 repo**（同一次改名會掃到所有 repo）。修完提醒使用者：
     「要不要把 `agents/` 底下全部掃一遍？」
   - **回溯檢查器（選用，維護者環境才有）**：找 `check-drive-revert.py`——專案本身就是
     `agent-project-flow` 時在 `tools/`，否則在專案根的同層 `../agent-project-flow/tools/`。
     找不到就跳過，報告寫一句「回溯檢查：略過（找不到檢查器）」，不要因此中斷開工。找到就跑（只讀不寫）：
     - 預設只掃這個專案：`python <檢查器> .`（約 1–2 秒）
     - `handoff.md` 最後更新的電腦名 ≠ 這台 → 雲端硬碟回溯幾乎都發生在換電腦時，
       改成不帶路徑全掃所有同層專案：`python <檢查器>`（約 1 分鐘，先告訴使用者在跑什麼）。
       這裡**先只看** `handoff.md` 的「最後更新」那一欄拿電腦名（比對方式同步驟 4），全文留到步驟 3 再讀；
       沒有 `handoff.md` 或讀不出電腦名，就當同一台、只掃本專案
     - **只把總結交給使用者**：乾淨就是報告裡一行「✅ 無回溯」；有違規才逐條列出命中的 repo、檔案、代號，
       不要把整份輸出貼進報告。修法照檢查器提示與下方〈通用約定〉（以 git HEAD 為準），
       **修之前先問使用者**——開工只讀，還原檔案要使用者點頭（步驟 1 第一點的 `AGENTS.md` 還原除外）
   - **技能副本驗證（選用，每次開工都跑，約 2 秒，只讀不寫）**：全域技能的安裝副本是**每台電腦各一份**，
     不會跟著雲端硬碟同步。在別台改完技能並同步後，回到這台用的仍是舊版，而且沒有任何跡象——
     所以這一步驗的是**這台**的副本有沒有跟上來源，而且要看**所有同層專案**（全域技能來自好幾個專案，
     別台改的不一定是現在開的這個）。不能比照回溯檢查器只在「換電腦」時跑：那個判斷靠本專案的 `handoff.md`，
     而它不會知道別的專案的技能被改過。
     驗證腳本是 `skill-sync` 技能帶的 `verify-copies.ps1`（選用，<https://github.com/changyiwu/agent-skill-sync>）。
     **先找來源、最後才找安裝副本**——這台的 `skill-sync` 副本自己就可能是舊的：

     ```powershell
     $rel   = Join-Path 'skills' 'skill-sync' 'verify-copies.ps1'
     $homes = @(
       (Join-Path $HOME '.claude' 'skills'), (Join-Path $HOME '.agents' 'skills'),
       (Join-Path $HOME '.config' 'opencode' 'skills'), (Join-Path $HOME '.gemini' 'config' 'skills')
     )
     $cands = @($rel) +
              @(Get-ChildItem -LiteralPath .. -Directory | ForEach-Object { Join-Path $_.FullName $rel }) +
              @($homes | ForEach-Object { Join-Path $_ 'skill-sync' 'verify-copies.ps1' })
     $v = $cands | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
     if ($v) { pwsh -NoProfile -File $v -Source . -Siblings -Brief } else { '略過：找不到 verify-copies.ps1' }
     ```

     - 找不到腳本，或腳本不認得 `-Siblings`／`-Brief`（這台的 `skill-sync` 太舊）→ 報告寫「技能副本：略過（原因）」，
       後者加一句「到 `skill-sync` 的專案說『同步技能』」，不中斷開工
     - 全部一致 → 報告一行，不貼輸出
     - 有不一致（結束碼 1，那是驗證結果，不是工具壞掉）→ 報告列出**哪個專案的哪些技能**，
       提醒到那些專案說「**同步技能**」。**開工不代為同步**（開工只讀；同步要先讓 git 確認來源可信，那是 `skill-sync` 的工作）
     - **「不一致」不一定是副本落後**：那個專案在這台還沒 `git pull`、有別的對話正在改還沒同步、
       或來源被雲端硬碟倒回舊版，長相都一樣。開工不會替每個專案 `fetch`，所以報告只說「不一致」，不要寫成「落後」
     - 這個 session 已載入的技能本體是開工前的快照：同步完要**開新對話**才會用到新版
2. **讀 `AGENTS.md`**：專案目標、〈待辦〉還沒做完的項目、專案專屬規則與工作約定（摘要，不全文倒出）
3. **讀 `handoff.md`**：上次做到哪、目前狀態、下一步、注意事項
4. **檢查「最後更新」欄**：
   - 若**更新者的電腦名 ≠ 這台電腦**（PowerShell 比對 `[Environment]::MachineName`；⚠️ 不可用 `$env:COMPUTERNAME`，它在 macOS 是空字串且不報錯，比對會永遠成立）→ 特別標示「⚠️ 上次在另一台電腦（名稱）收工」，若兩台是**不同作業系統**再加一句提醒（handoff 裡的本機路徑與指令可能不適用這台），並確認 GDrive 同步已完成（看 handoff.md 檔案時間戳是否與交接檔內時間吻合；若本地檔案明顯過舊，提醒等 GDrive 同步完再開工）
   - 若 handoff.md 的更新時間比 AGENTS.md 舊很多 → 提醒「上次可能沒有正式收工」

### L2：git 檢查（專案有 `.git` 才做）

5. **本地狀態**：`git status --short`
   - clean → 「本地工作區乾淨」
   - 有未 commit 變動 → 列出，提醒「上次有未完成的修改，要繼續還是放棄？」
6. **遠端狀態**（30 分鐘判斷）：
   - 看 `.git/FETCH_HEAD` 的最後修改時間（用手上的檔案工具或該平台的指令，**不要寫死只有某個 shell 才有的語法**）；檔案不存在或超過 30 分鐘 → `git fetch origin`
   - 再用 `git rev-list HEAD..origin/HEAD --count` 算落後幾個 commit（失敗就當 0），下稱 `BEHIND`
   - `BEHIND` > 0 → 提醒「遠端有 N 個新 commit，要 `git pull` 嗎？」**不主動 pull**
7. **交叉比對防呆**：若 handoff.md 寫「Git push：✅」但遠端沒有對應的新 commit → 警告「上次收工可能沒推成功，建議先確認再動工」
8. **近期脈絡**：`git log --oneline -5`
   - `AGENTS.md` 刻意不留逐次進度、`handoff.md` 只寫最後一次，所以**再往前的歷史只剩 commit 訊息**（沒有 L3 的專案更是唯一來源）。在報告中列最近 2-3 個標題即可，需要細節再 `git show`
   - 若最新 commit 明顯**晚於** handoff.md 的「最後更新」時間 → 提醒「上次可能改完就散了、沒正式收工，這幾個 commit 沒進交接檔」

### L3：Obsidian 筆記（有登記才列，不主動讀）

9. 在報告中列出筆記路徑（例：`<資料夾名>/專案工作流程.md`），註明「需要詳細背景時我再去讀」
10. 只有兩種情況才主動讀：handoff.md 的「下一步」明確指向筆記內容，或使用者要求（**專案的決策紀錄與歷史都在這裡**，問「上次為什麼那樣決定」時就是要讀它）

### 報告 + 建議下一步

給使用者**結構化摘要**（不要冗長）：

```
📂 專案：<資料夾名>（第 N 層級｜N 由上面的層級偵測決定：只有 L1＝1、有 `.git`＝2、登記了 Obsidian 筆記＝3）
🩹 同步殘留：<僅在 L1 步驟 1 命中時印這行，寫修了什麼｜沒命中就整行不要出現>
🔍 回溯檢查：<✅ 無回溯（本專案｜全部 N 個專案）｜❌ 命中 N 處：repo／檔案／代號｜略過（找不到檢查器）｜—（L1 專案）>
📦 技能副本：<✅ 與來源一致（N 個專案）｜⚠️ N 份不一致：<專案>（<技能名>）…，到該專案說「同步技能」｜略過（原因）>
📘 上次做到哪：<handoff 摘要 1-2 句>（<時間>，<更新者> @ <電腦名>）
🔧 本地 git：<clean｜有 N 個未 commit 變動｜—（L1 專案）>
🌐 遠端：<最新｜落後 N commits，建議 git pull｜—>
🕘 近期 commit：<最近 2-3 個標題｜—>
🧠 Obsidian：<筆記路徑，需要時再讀｜—>
➡️ 建議下一步：
   1. <handoff「下一步」第 1 項>
   2. <可選：第 2 項>

要從哪個方向開始？
```

最後**等使用者選方向**，不要自己擅自繼續。

## 通用約定（開工後，這個 session 接下來都適用）

下面是每個專案都一樣的約定，所以不在各專案的 `AGENTS.md` 各抄一份，由開工帶進來。**不必念給使用者**，照著做就好；專案的 `AGENTS.md` 另有寫法時以專案為準。

**專案放在雲端硬碟（Google 雲端硬碟、OneDrive）時**

- 新舊以 git 為準，不看檔案內容、檔名或修改時間。雲端硬碟會把檔案倒回舊版，或把新版擠成 `X (1).md`，而 `(1)` 那份不一定比較新。被倒回的追蹤檔用 `git checkout HEAD -- <檔>` 還原，再補回真正的新改動；還原前先問使用者
- `git status` 顯示有修改、`git diff HEAD` 卻是空的，只是換行差異，`git add --renormalize .` 可消除
- 不做純大小寫改名（例如 `agents.md` 改成 `AGENTS.md`）。雲端硬碟套用不了這種改名，另一台會變成舊檔被刪、新檔落成 `AGENTS (1).md`。非改不可就分兩段：先改成暫時的名字，等雲端同步完成再改成目標名字；改名用 `git mv -f`
- `handoff.md`、`.mcp.json`、真實電腦名、本機絕對路徑都不進 git。`.mcp.json` 每台電腦各寫一份，不沿用別台的
- npm 套件裝在雲端硬碟外，每台電腦各裝各的，不在專案資料夾跑 `npm install`／`npm ci`。`node_modules/` 的原生模組分作業系統與 CPU 架構，跟著雲端硬碟同步到另一台就可能跑不起來（錯誤訊息像「找不到 `*-binding.*.node`」）。做法：把專案鏡射到雲端硬碟外的本機資料夾（位置每台自己定），在那裡 `npm ci`，建置、開發伺服器、測試都在那裡跑；改了原始檔就再鏡射一次，那邊的 `node_modules/` 不會被動到
  - Windows：`robocopy . <本機資料夾> /MIR /XD node_modules dist .git output`（結束碼 0–7 都是成功）
  - macOS：`rsync -a --delete --exclude node_modules --exclude dist --exclude .git --exclude output ./ <本機資料夾>/`
  - 原始檔只在雲端硬碟這份改、只在這份 commit。鏡射出去的是用完即丟的，跑出來要留的產物再複製回專案的 `output/`
  - 專案資料夾裡已經有 `node_modules/` 時不要自己刪，先問使用者
  - 例外：套件全是純 JavaScript、沒有原生模組，而且專案的 `AGENTS.md` 明寫在專案資料夾安裝的，照專案的

**檔案要在 Windows 與 macOS 都能用**

- 文字檔一律存成 UTF-8 無 BOM。`SKILL.md` 帶 BOM 會讓技能觸發不了。例外只有刻意給 Windows PowerShell 5.1 執行的 `.ps1`
- PowerShell 只寫 pwsh 7 的語法。電腦名用 `[Environment]::MachineName`；組路徑用 `Join-Path`，不寫死反斜線；`'@{u}'` 要用單引號包起來
- 路徑相對於專案根目錄或往上找，不寫死磁碟機代號或雲端硬碟的位置
- 某個平台做不到的功能要明說，不要靜默略過

**藍圖、產出與技能**

- 藍圖檔名是大寫 `AGENTS.md`。`CLAUDE.md` 只有一行 `@AGENTS.md`：不要刪，也不要往裡面加內容。只有 Claude Code 才需要的規範，寫在 `AGENTS.md` 檔尾的〈Claude Code 專屬〉一節
- 專案產生的檔案放專案根目錄的 `output/`，不另開 `outputs/`、`exports/`、`out/` 之類的資料夾；部署工具指定的 `dist/`、`build/` 不在此限
- 會裝到全域的技能，正本放專案的 `skills/<資料夾>/`。只在專案內用的技能，正本放 `.agents/skills/<名>/`，另在 `.claude/skills/<名>/SKILL.md` 放一份入口檔：只有相同的 `name`、`description`，內文指向正本
- 改全域技能一律改專案裡的正本，改完請使用者說「同步技能」；不要直接編輯各家 Agent 的安裝副本。同步後要開新對話才會用到新版
- 每個專案都要能單獨下載就用：不用路徑指到別的專案；用到別的專案的技能時，在 README 附安裝網址並標明必裝或選用，找不到選用的技能就跳過並告知

## 不該做的事

- ❌ 主動 `git pull`（會撞本地未 commit 變動）
- ❌ 修改 `AGENTS.md`／`handoff.md`／Obsidian 筆記（那是收工的事）。**從 git 還原被雲端硬碟弄丟的 `AGENTS.md` 不算修改**——內容來自 `HEAD`、事前 `cmp` 驗過，見 L1 步驟 1
- ❌ 技能副本驗證報不一致時，開工自己把副本複製過去，或把「不一致」寫成「落後」（L1 步驟 1；只報告，同步交給 `skill-sync`）
- ❌ 沒有交接檔時硬建一個（先問使用者）
- ❌ 開工就把 Obsidian 筆記全文讀進來（違反「有需要才讀」的分層設計）
- ❌ 把藍圖與交接檔內容**全文倒出來**（要摘要、保持精簡）

## 與收工（project-shutdown）的對偶關係

| 面向 | 收工 | 開工 |
|------|------|------|
| 主要動作 | 摘要今天做什麼 | 摘要上次做什麼 |
| AGENTS.md / handoff.md | **寫入** | **讀出** |
| Git 動作 | add + commit + push | status + fetch（不 pull） |
| Obsidian | 寫詳細紀錄 | 只列路徑、需要才讀 |
| 對外副作用 | 推 GitHub、改檔案 | **無**（只讀、只報告） |

## 注意事項

- 所有訊息使用**繁體中文**
- 本 skill 的**原始檔**在 `我的雲端硬碟/agents/agent-project-flow/skills/project-startup/`（靠 Google 雲端硬碟跨電腦同步），各家 agent 的安裝副本是它的複本。一律改原始檔，改完說「**同步技能**」交給全域技能 `skill-sync` 覆蓋所有安裝副本——副本裝在哪幾個路徑、怎麼驗證，都由那個技能負責，這裡不重複一份
- 若與全域 CLAUDE.md 的文字版 SOP 重疊：**以本 skill 為準**（skill 是顯性觸發、文字 SOP 是 fallback）

