---
name: project-shutdown
description: 收工同步助手（三層級自動偵測）。當使用者說「收工」、「結束了」、「下班」、「準備換電腦」、「同步」、「先到這裡」、「換電腦繼續做」等任何要結束工作並保存進度的請求時，請一定要使用此技能。本技能會更新 AGENTS.md 進度與 handoff.md 交接檔、git commit + push、把詳細紀錄寫進 Obsidian，確保下次（或在另一台電腦、或換一個 Agent）打開能無縫接續。
---

# 收工同步助手（三層級）

對話結束前，把這次的工作保存到專案建到的每一層：

| 層級 | 收工動作 | 給誰看 |
|------|---------|--------|
| L1 本地 | 更新 `AGENTS.md` 路線圖與規則＋改寫 `handoff.md` | 下一個 session 的任何 Agent、任何電腦 |
| L2 GitHub | commit + push | 版本歷史＋雲端備份（**沒有 L3 時，commit 訊息就是唯一的歷史**） |
| L3 Obsidian | 詳細紀錄寫進 `專案工作流程.md` | 未來需要完整脈絡的自己 |

## 核心原則

1. **開工是「讀」、收工是「寫」**——handoff.md 是收工的必寫項，這是跨電腦／跨 Agent 交接的生命線
2. **不在 vacuum 中執行**——先從對話脈絡盤點今天做了什麼
3. **只動需要動的**——沒實質進度（只是問問題、沒改檔案）就不跑同步
4. **有疑問先問人**——commit 前先給訊息草稿等點頭；不確定要不要 add 的檔案先問
5. **依「時效性」分家，不是依「詳細程度」**——這是三個檔案的唯一分界：

   | 檔案 | 時效 | 寫入方式 | 放什麼 |
   |------|------|---------|--------|
   | `handoff.md` | **只對下一個 session 有效**，過期即丟 | 整份重寫 | 做到哪、下一步、**這次**的暫時 workaround |
   | `AGENTS.md` | **長期有效**，每個 session 都適用 | 只有規則本身變了才改 | 目標、路線圖、常設規則、結構 |
   | Obsidian／`git log` | **歷史**：發生過什麼、為什麼 | 只增不刪 | 決策紀錄、踩坑完整版、逐次進度 |

   驗收標準：**`handoff.md` 整份刪掉，不應損失任何長期資訊**。會的話代表有東西該升級進 `AGENTS.md` 卻沒升級（見步驟 4）。

## 層級偵測（收工看「這個專案」建到哪層）

- **L1**：專案有 `AGENTS.md`／`handoff.md` → 更新（沒有就提議先跑「初始化專案」）
- **L2**：專案有 `.git` → commit + push
- **L3**：`AGENTS.md` 登記了 Obsidian 路徑，且這台電腦的 Obsidian MCP 可用 → 寫詳細紀錄

> 低層級電腦打開高層級專案：做得到的照做，做不到的在 handoff.md 註明（例：「本次在無 Obsidian 的電腦收工，L3 筆記未更新」），回到高層級電腦時補。

## 收工 SOP（依序執行）

### L1：更新藍圖與交接檔（永遠執行）

1. **盤點本次成果**：從對話歷史摘要——完成了哪些檔案、做了什麼決定、踩了什麼坑
2. **更新 `AGENTS.md`**——**只動「長期有效」的部分**：
   - 路線圖 checklist：勾掉完成項、新增發現的待辦
   - 「資料夾結構」有新增檔案就補
   - 〈工作約定〉／〈專案專屬規則〉：**規則本身變了**才改（含步驟 4 升級上來的）
   - ❌ **不要新增 `## 最近進度` 之類的逐次工作紀錄區塊**，也不要寫決策理由——那是歷史，有 L3 就寫 Obsidian（步驟 9），沒有就靠 commit 訊息（步驟 5）。已經有這種區塊的舊專案，順手把它搬走並刪掉區塊
3. **改寫 `handoff.md`**（整份重寫，不是往下堆）：
   - ⏯️ 目前做到哪：本次最後完成的動作
   - 🚦 目前狀態：可運行？哪些做一半？
   - ➡️ 下一步：具體、可執行的 1-3 項
   - ⚠️ 注意事項：**只放「下一個 session 仍未解」的東西**——未解風險、暫時 workaround、當前禁止變動項。已經解決的坑不要留在這裡
   - 🕐 最後更新：時間＋更新者（Agent 名 @ `[Environment]::MachineName`；⚠️ 不可用 `$env:COMPUTERNAME`，macOS 上是空字串且不報錯，會寫出沒有電腦名的交接檔）＋ Git push 狀態（先寫「待推」，L2 完成後回填）

4. **⚠️ 分流（必做，不可略過；實作上與步驟 3 一起完成）**：把**上一版** `handoff.md` 的「⚠️ 注意事項」**逐條**檢視，判定每一條屬於哪一類：

   | 判定 | 處置 |
   |------|------|
   | **這次限定**（本次的暫時 workaround、還沒解完的事） | 留在新版 handoff |
   | **會再遇到**（環境限制、工具脾氣、永久禁則） | 收斂成一句祈使句 → 寫進 `AGENTS.md`〈工作約定〉或〈專案專屬規則〉，**並從 handoff 刪掉**；完整原因寫 Obsidian「🕳️ 踩坑筆記」 |
   | **已解決且不會再犯** | 直接刪；值得留念的寫 Obsidian |

   搬移前**先看 `AGENTS.md` 有沒有同義的一條**——重複比遺漏更常見。動手前把「要升級哪幾條、要刪哪幾條」列給使用者過目。

   > 這步存在的理由：handoff 每次重寫，agent 傾向把舊的 ⚠️ 原封不動抄過去，於是常設的坑在交接檔裡沉積、每次重抄一遍，`AGENTS.md` 那邊卻早就有正本。handoff 該蒸發，不該結晶。

### L2：git 同步（專案有 `.git` 才做）

5. `git status --short` 看變動 → 擬**繁體中文** commit 訊息（標題：動詞＋對象；正文 3-5 條 bullet 描述變動＋為什麼）→ **給使用者過目，點頭再 commit**

   **🔍 依改動跑檢查（擬訊息之前，選用，維護者環境才有）**：檢查器在 `agent-project-flow/tools/`——
   專案本身就是 `agent-project-flow` 時在 `tools/`，否則在專案根的同層 `../agent-project-flow/tools/`。
   找不到就跳過，回報寫一句「檢查：略過（找不到檢查器）」，不中斷收工。
   改動範圍＝`git status --short` 列出的檔案，加上還沒推的 commit 動過的檔案
   （`git diff --name-only '@{u}..HEAD'`，**整串**包單引號——只包 `'@{u}'` 的話 PowerShell 會把後面的 `..` 當運算子、git 收到壞參數；沒有上游就只看前者）。
   **只掃這個專案**（路徑給 `.`），依範圍決定跑哪支，都沒碰到就一支都不跑：

   | 改動碰到 | 跑 | 單一專案耗時 |
   |---|---|---|
   | `skills/`、`.agents/skills/`、`.claude/skills/` 底下任何檔案 | `python <tools>/check-skills.py .` | 約 4 秒 |
   | 任何文字檔：`.md`、程式檔（`.py`／`.ps1`／`.psm1`／`.sh`／`.js`／`.mjs`／`.cjs`／`.ts`／`.cmd`／`.bat`）、設定與文字檔（`.json`／`.yaml`／`.yml`／`.toml`／`.txt`／`.html`） | `python <tools>/check-deps.py .` | 約 10 秒 |
   | `.md`／`.py`／`.ps1`／`.psm1`／`.sh`／`.js`／`.mjs`／`.json`／`.yaml`／`.yml`／`.toml`／`.txt` | `python <tools>/check-platform.py .` | 不到 1 秒 |

   第二、三列就是 `check-deps.py`、`check-platform.py` 各自實際會掃的副檔名（工具裡的 `TEXT_SUFFIXES`）——只動圖片、音訊等二進位檔才不必跑。
   `check-platform.py` 刻意不掃 `.cmd`／`.bat`（整個檔就是 Windows 專屬）。

   **`check-platform.py` 只逐條列這次改動範圍內的命中**。它掃的是整個專案，而不少專案帶著還沒清的舊命中；
   把輸出的命中依檔名對回上面的改動範圍：範圍內的照下面的規則逐條列出並詢問，
   範圍外的只在回報寫一句「另有 N 處既有命中未處理」，不逐條列、不問。
   它有命中時結束碼是 1，那不是工具壞掉。

   **⚠️ 三支都只掃 git 追蹤中的檔案**。範圍內有這次新增的檔案（`git status --short` 的 `??`）時，
   先把確定要收進這次 commit 的新檔 `git add`（不明的新檔照步驟 8 先問使用者），**再**跑檢查——
   否則新技能、新腳本根本沒被掃到，卻會印出「通過」。有新檔因為還沒確認而沒 add，就在回報註明「未掃：<檔名>」。

   乾淨就在回報寫一行「✅ 檢查通過（跑了哪幾支）」，**不要貼整份輸出**；有命中才逐條列出，
   問使用者「這次一起修，還是先記進 handoff 下次處理？」——不可擅自修完混進這次的 commit。

   **📦 技能副本驗證（改動碰到 `skills/` 才跑，選用）**：專案的 `skills/` 是全域技能的正本，改了卻沒同步，
   各家 Agent 載到的仍是舊版。這裡只**提醒**，不代為同步、不擋收工。
   這是補漏用的（改了技能卻忘了同步就收工），只驗本專案；「別台改過、這台副本沒跟上」由開工那一步驗所有同層專案。
   驗證腳本是全域技能 `skill-sync` 帶的 `verify-copies.ps1`（選用，<https://github.com/changyiwu/agent-skill-sync>），
   四家目錄都要找，用第一個找到的；專案自己就有 `skills/skill-sync/verify-copies.ps1` 時用專案那份：

   ```powershell
   $roots = @(
     (Join-Path $HOME '.claude' 'skills'), (Join-Path $HOME '.agents' 'skills'),
     (Join-Path $HOME '.config' 'opencode' 'skills'), (Join-Path $HOME '.gemini' 'config' 'skills')
   )
   $v = @((Join-Path 'skills' 'skill-sync' 'verify-copies.ps1')) +
        @($roots | ForEach-Object { Join-Path $_ 'skill-sync' 'verify-copies.ps1' }) |
        Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
   if ($v) { pwsh -NoProfile -File $v -Source . } else { '略過：這台沒裝 skill-sync' }
   ```

   - 找不到腳本 → 回報寫「技能副本：略過（沒裝 skill-sync）」，不中斷收工
   - 全部一致 → 回報寫一行，不貼輸出
   - 有不一致（結束碼 1，那是驗證結果，不是工具壞掉）→ 回報列出是哪幾個技能，提醒使用者說「**同步技能**」。
     **不可在收工裡自己複製副本**——同步要先讓 git 確認來源可信，那是 `skill-sync` 的工作；
     比對規則也只在那支腳本裡，這裡不重複一份
   - 它只比這台電腦的副本，別台要在那台跑才知道；這句不必每次寫進回報

   **🚧 刪除閘門（擬訊息之前先過這關）**：`git status --short` 裡凡是 `D`（刪除），**逐條**自問
   「這是這個 session 刻意刪的嗎？」——**不是就停下來問使用者，不可放行**。
   - 刪除項要**單獨列一段**給使用者看，不可混在變動清單裡跟著批次點頭。清單一長，`D` 最容易被滑過去
   - `D AGENTS.md`／`D CLAUDE.md` 幾乎一定**不是你刪的**，而是雲端硬碟的純大小寫改名殘留
     （見 `AGENTS.md`〈工作約定〉那條）。正確處理是 `git checkout -- <檔名>` 還原、清掉 `(1)` 副本，
     **不是**把刪除 commit 出去——一旦推上去，藍圖就從 repo 消失，而且是在所有電腦上消失
   - 同理適用任何「我不記得刪過」的檔案。**還原的成本是一行指令，推錯的成本是回頭 revert 加重推**

   > **沒有 L3 的專案，commit 訊息就是這個專案唯一的歷史**（`AGENTS.md` 不留逐次進度、handoff 每次重寫）。所以「為什麼」一定要寫進正文，不能只寫改了什麼——未來要回溯只剩 `git log` 可問。
6. commit → `git push`
7. **回填 handoff.md 的 Git push 欄**：成功 → `✅ 已推`；失敗 → `❌ 未推（原因）`，並在回報中標紅提醒（沒推成功，另一台電腦就拿不到 GitHub 備份）
8. 不要 add：`.claude/`、`.env`、API key、untracked 的不明新檔（先問）

### L3：Obsidian 詳細紀錄（可用才做）

9. 更新 `<vault>/<資料夾名>/專案工作流程.md`——**這裡是專案歷史的正本**（`AGENTS.md` 不留逐次進度、`handoff.md` 每次重寫，兩者都不記得發生過什麼）。**只在 `project-init` 定義的五個區塊內就地增修，絕不在檔尾附加新區塊或新表格**（附加式寫法正是筆記格式跑掉的元兇）：
   - 「🗓️ 最近更動紀錄」：**在既有的同一張表**加一行（日期＋摘要＋同步狀態）。全篇只能有這一張表；若發現多張表或「（本次）」之類的重複表／重複區塊，順手合併成一張。
   - 「🕳️ 踩坑筆記」：有新坑就依分類補（含原因與解法，這裡寫詳細版）。步驟 4 升級進 `AGENTS.md` 的那幾條，**規則留那邊、原因寫這邊**
   - 「決策紀錄」：本次做了什麼取捨、為什麼（handoff 與 `AGENTS.md` 都不放這些，放這裡）
   - 「專案背景」「素材與相關筆記連結」：有變動才改，沒有就不動
   - ❌ **不要**在 L3 寫「目前狀態／下一步／上次做到哪」——那是 `handoff.md` 的職責。L3 永遠維持五段結構：專案背景與詳細脈絡、決策紀錄、素材與相關筆記連結、🕳️ 踩坑筆記、🗓️ 最近更動紀錄
10. 表格超過 30 行 → 提醒使用者歸檔到 `歷史日誌.md`

### 回報（層級 checklist）

```
✅ L1 本地：AGENTS.md 進度已更新、handoff.md 已改寫（更新者：<Agent> @ <電腦名>）
✅ L2 GitHub：<repo> 已 commit + push（<commit 標題>）
🔍 檢查：<✅ 通過（check-skills／check-deps／check-platform）｜❌ 命中 N 處，已修／記進 handoff｜改動沒碰到相關檔案，未跑｜略過（找不到檢查器）>
📦 技能副本：<✅ 與來源一致（N 份）｜⚠️ N 份未同步（<技能名>），說「同步技能」｜改動沒碰到 skills/，未跑｜略過（沒裝 skill-sync）>
✅ L3 Obsidian：專案工作流程.md 已補紀錄
⚠️ 手動處理：<例：本次新增了 ~/.xxx_api_key，另一台電腦要手動建>
```

沒做到的項目用 ⚠️ 或 ❌ 並說明原因。

## 不該做的事

- ❌ 對「沒實質進度」的對話也跑同步
- ❌ 沒更新 handoff.md 就收工（那是下次開工的唯一線索）
- ❌ commit message 寫「更新」、「修改」這種沒資訊的字
- ❌ 自動 add untracked 的新檔或敏感檔（要使用者確認）
- ❌ 把沒逐條確認過的刪除（`D`）commit 出去——尤其 `D AGENTS.md`／`D CLAUDE.md`，那通常是雲端硬碟同步殘留、不是你刪的（見步驟 5 的刪除閘門）
- ❌ 技能副本驗證報不一致時，在收工裡自己把副本複製過去（步驟 5；只提醒，同步交給 `skill-sync`）
- ❌ 把該寫進 Obsidian 的長篇細節塞進 handoff.md（交接檔要保持一頁內讀完）
- ❌ 在 `AGENTS.md` 開「最近進度」之類的逐次紀錄區塊，或往裡面寫決策理由（藍圖只放長期有效的東西，否則每個 session 都要重讀一份越長越肥的流水帳）
- ❌ 把上一版 handoff 的「⚠️ 注意事項」原封不動抄進新版（步驟 4 必須逐條分流；常設的坑要升級進 `AGENTS.md` 並從 handoff 刪掉）

## 與開工（project-startup）的對偶關係

| 面向 | 收工 | 開工 |
|------|------|------|
| AGENTS.md / handoff.md | **寫入** | **讀出** |
| Git 動作 | add + commit + push | status + fetch（不 pull） |
| Obsidian | 寫詳細紀錄 | 只列路徑、需要才讀 |
| 對外副作用 | 推 GitHub、改檔案 | 無 |

## 注意事項

- 所有訊息使用**繁體中文**
- GDrive 內的 repo 首次操作若遇 git 寫入錯誤：`git config windows.appendAtomically false`（**Windows 專屬**；macOS 沒有這個問題，設了也無效）
- **GDrive 上的 repo，一律以 git 為準、不以檔案內容為準**：GDrive 可能回傳過期內容，導致「讀檔看起來是舊版、`git status` 卻乾淨」。判斷版本用 `git diff HEAD`／`git log`，不要靠讀檔或看時間戳。`git status` 出現 `MM` 但 `git diff HEAD` 是空的，通常只是 LF/CRLF 差異，用 `git add --renormalize .` 消掉即可
- 本 skill 的**原始檔**在 `我的雲端硬碟/agents/agent-project-flow/skills/project-shutdown/`（靠 Google 雲端硬碟跨電腦同步），各家 agent 的安裝副本是它的複本。一律改原始檔，改完說「**同步技能**」交給全域技能 `skill-sync` 覆蓋所有安裝副本——副本裝在哪幾個路徑、怎麼驗證，都由那個技能負責，這裡不重複一份

