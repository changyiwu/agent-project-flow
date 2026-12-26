---
name: project-init
description: 專案初始化技能（三層級自動偵測）。當使用者說「初始化專案」、「專案初始化」、「幫這個專案做初始化」、「開新專案」、「建立專案藍圖」、「幫我 init 專案」等要為當前資料夾建立專案基礎建設的請求時，請一定要使用此技能。本技能會依這台電腦的工具鏈自動建到最高可用層級：L1 本地（AGENTS.md + handoff.md + CLAUDE.md 橋接 + README.md）→ L2 GitHub（git init + repo，建立前詢問公開或私有）→ L3 Obsidian（專案詳細筆記）。
---

# 專案初始化技能（三層級自動偵測）

## 設計理念

一套技能、三個層級。**這台電腦裝了什麼工具，就自動建到哪個層級**——不用問使用者「你要第幾層級」。

三層資訊的定位與讀取頻率不同：

| 層級 | 平台 | 建立的東西 | 讀取時機 |
|------|------|-----------|---------|
| L1 本地 | 專案資料夾（建議放 GDrive） | `AGENTS.md`（專案藍圖）＋`handoff.md`（交接檔）＋`CLAUDE.md`（橋接檔）＋`README.md`（給人看的說明） | **每個 session 都讀** |
| L2 GitHub | repo（公開／私有由使用者選） | git 版本控制＋雲端備份 | 指定才讀 |
| L3 Obsidian | 第二大腦 vault | `專案工作流程.md`（詳細筆記） | 有需要才讀 |

藍圖用 `AGENTS.md`（跨 Agent 開放標準，Codex、Gemini CLI、OpenCode 自動讀）；另建只有一行 `@AGENTS.md` 的 `CLAUDE.md` 讓 Claude Code 載入同一份。Claude Code 的原生讀取在上層有 `CLAUDE.md` 等幾種場合會失效，所以橋接檔一律要建。用 `@` import，**不要用 symlink**（Windows 要管理員權限，雲端硬碟同步 symlink 也不可靠）。

## 層級偵測（初始化看「這台電腦」有什麼）

依序檢查，決定本次能建到第幾層級：

1. **L1**：無條件可建
2. **L2**：跑 `gh auth status`，成功（已登入 GitHub CLI）→ 可建
3. **L3**：目前有可用的 Obsidian MCP 工具（能列目錄、建立筆記）→ 可建
   - 依「你手上實際有哪些工具」判斷，不要假設特定工具名稱：不同的 Obsidian MCP 名稱不一樣

檢查完先告訴使用者：「這台電腦可初始化至第 N 層級」，再開始執行。

## 初始化 SOP（依序執行）

### L1：本地藍圖（永遠執行）

1. **掃描資料夾現況**：列出既有檔案，若已有 `AGENTS.md`、`handoff.md` 或 `CLAUDE.md` → 停下來問使用者是否要覆蓋；`README.md`（不分大小寫，`readme.md` 也算）已存在時見步驟 6
2. **詢問使用者**：專案名稱、一句話目標、關鍵時程（沒有就留白，不要硬編）
3. **建立 `AGENTS.md`**：用 `templates/agents.template.md` 為底，填入實際內容，範本裡的 HTML 註解填完一併刪除
   - **〈工作約定〉四條逐字照範本，不要刪也不要改寫**——第 2、3 條是防止藍圖日後被寫成流水帳的護欄；只有第 1 條的 repo 與筆記路徑照實填（還沒建的寫「未啟用」，L2、L3 做完再回填）
   - 〈待辦〉只列還沒做的事，沒有就整節刪掉；〈專案專屬規則〉問使用者有沒有常設約束（技術限制、部署方式、安全邊界），沒有就整節刪掉
   - 〈動手前先讀〉在初始化時**通常整節刪掉**，也不要先建空的 `docs/rules/`。使用者一開始就有大量只屬於某一塊工作的規則時才留，每一列都要指到真的存在的檔案
   - **不要加〈資料夾結構〉樹、〈關鍵時程〉空節、〈同步層級〉表或〈三個檔案的職責〉表**：前兩個最容易過期，後兩個已收進〈工作約定〉。使用者有真的時程才寫進〈專案簡介〉或〈待辦〉
   - 專案有 `requirements.txt` 之類的依賴清單時，〈工作約定〉加一條「程式新增第三方套件的匯入時，登記進去」；專案收了別的 repo 同步來的檔案副本時，加一條「副本不就地改，回正本改再同步」
4. **建立 `handoff.md`**：用 `templates/handoff.template.md` 為底，「目前做到哪」填「專案初始化完成」，更新者填 Agent 名＋電腦名（PowerShell 用 `[Environment]::MachineName` 取得；⚠️ 不可用 `$env:COMPUTERNAME`，macOS 上是空字串且不報錯）
5. **建立 `CLAUDE.md` 橋接檔**：用 `templates/claude.template.md` 為底，**整份就只有一行**——**任何內容都寫進 `AGENTS.md`，不要寫在這裡**（兩份會分叉）。只有 Claude Code 才需要的規範，寫在 `AGENTS.md` 末尾的〈Claude Code 專屬〉一節（範本已留好，沒有就整節刪掉）：

   ```markdown
   @AGENTS.md
   ```

   已有 `CLAUDE.md` 而使用者不要覆蓋時：只在檔案**最上方補一行 `@AGENTS.md`**，其餘內容不動，並告知使用者：跟 `AGENTS.md` 重複的段落可刪，Claude 專屬的段落建議搬進 `AGENTS.md`〈Claude Code 專屬〉、讓 `CLAUDE.md` 只剩一行。
6. **建立 `README.md`**：用 `templates/readme.template.md` 為底，填入專案名稱、一句話目標，以及問得到的功能、環境、使用方式；問不到的節**整節刪掉**，不要留 `<...>` 佔位或空標題。「目錄」區塊沿用步驟 1 掃描出的結構，範本裡的 HTML 註解填完一併刪除
   - 檔名一律大寫 `README.md`（與全 `agents/` 慣例一致）
   - **README 給人看、`AGENTS.md` 給 Agent 看**：README 只寫「這是什麼、怎麼用」，規則與工作約定一律留在 `AGENTS.md`、README 用連結指過去，不要抄一份（會分叉）
   - README 會進 git：**不寫電腦名、本機絕對路徑、帳號、金鑰**，也不寫逐次進度
   - 專案會用到別的 repo 的全域技能時才保留〈前置安裝〉：每個技能附 repo 網址；不是基本必裝 repo（`agent-setup-guide`、`teach-file-toolkit`）的標「選用」，技能找不到時要能跳過
   - 已有 README（不分大小寫）→ **不覆蓋、不改名**（雲端硬碟同步的 repo 禁止純大小寫改名），只告知使用者，問要不要補一行「先讀 [AGENTS.md](AGENTS.md)」的指引
7. 若路徑含「雲端硬碟」、「My Drive」或「CloudStorage」（macOS 的掛載點是 `~/Library/CloudStorage/GoogleDrive-<帳號>/`）→ 提醒使用者確認 Google 雲端硬碟桌面版的同步圖示已打勾（檔案要真的躺在雲端，換電腦才拿得到）

### L2：GitHub（gh 已登入才做，否則跳過並註明）

8. **git 初始化**：
   ```bash
   git init -b main                             # 分支一律叫 main，不靠這台電腦的 git 預設值（沒設時是 master）
   git config windows.appendAtomically false   # 僅 Windows 需要：GDrive 上跑 git 避免寫入錯誤
   git config --global user.name                # 這兩行只是查：commit 作者沿用這台電腦的全域設定
   git config --global user.email
   ```

   作者名稱與信箱**不要寫進這個 repo 的設定**，沿用全域的。上面兩行查出來有缺，或信箱不是 `@users.noreply.github.com` 結尾（個人信箱會跟著 commit 公開），就停下來告訴使用者，並附上用 GitHub 帳號算出來的 noreply 信箱讓他決定要不要設成全域：

   ```bash
   gh api user --jq '"\(.id)+\(.login)@users.noreply.github.com"'
   ```

   使用者同意才跑 `git config --global user.email <那個信箱>`（缺名稱時 `user.name` 用 `gh api user --jq .login`）；他要沿用原本的信箱就照舊，不要再問。

   資料夾已經是 git repo、分支卻不叫 `main` 時不要自己改名，在回報裡提醒使用者。

   `windows.appendAtomically` 那行在 macOS 設了無效也無害，但沒必要——那是 Windows 端的 GDrive 檔案鎖問題。
9. **建立 `.gitignore`**（GDrive 專用）：
   ```
   desktop.ini
   *.tmp
   ~$*
   .env
   *.key
   credentials.*

   # 交接檔含真實電腦名與本機路徑，只走雲端硬碟同步，不進公開 repo
   handoff.md

   # 產出一律放 output/，不進 git
   output/
   ```

   **`handoff.md` 一律不進 repo**，即使這次選私有也一樣（repo 可能之後才轉公開，屆時沒人會記得回頭清）。交接檔天生會寫進真實電腦名、本機絕對路徑（`C:\Users\<帳號>\...` 或 `/Users/<帳號>/...`）、未公開的工作細節與踩坑經過——這些對接續工作有用，對外人只是個資。它靠**雲端硬碟**跨電腦同步，本來就不需要 git；放進 repo 只是多一條外洩管道。

   > 對**既有 repo** 補做時（不是初始化）：先 `git rm --cached handoff.md` 停止追蹤再 commit，本機檔案會保留。注意這只讓它從此不再更新，**舊 commit 裡的內容仍留在歷史**——要連歷史一起清得另外重寫並強制推送，那是獨立決定，不要順手做。

10. **建立 `.gitattributes`**（跨平台必備，一行就好）：
   ```
   * text=auto eol=lf
   ```

   Windows 的 git 預設 `core.autocrlf=true`，checkout 時會把 LF 寫成 CRLF。危險的不是轉換本身，而是**它不出現在任何檢查裡**：`git status` 比對索引時會先轉回 LF，所以永遠乾淨。於是「工作區的檔案已經跟 repo 裡的不是同一組位元組」這件事，用 git 完全查不出來——任何拿工作區檔案去複製、比對、hash 的工具（例如 `skill-sync` 同步四家技能副本）都會被這個看不見的差異絆倒，而且症狀是「內容差異」但兩邊讀起來一模一樣。

   跟 `windows.appendAtomically false` 同一類：**建 repo 那一刻就該定好的環境約定**，事後補要一個一個掃。

   > 對**既有 repo** 補做時：加完跑 `git status` 確認只多一個未追蹤檔。已經以 CRLF 進庫的檔案 git 不會回頭正規化（`text=auto` 刻意如此，避免整包 modified），所以那些檔案維持 CRLF——這沒關係，重點是它們**每台電腦都一樣**，不會漂移。

11. **初始 commit**：`git add .` → `git commit -m "初始化專案：<專案名稱>"`

   commit 前跑一次 `git status --short` 確認 `handoff.md` **沒有**出現在待提交清單裡。
12. **建立 repo**：問使用者兩件事——
   - 偏好的英文 repo 名
   - **可見度：公開（public）還是私有（private）？** 一定要問，不要自己決定；使用者沒明確回答就用 **private**

   然後依選擇執行（`<可見度>` 填 `--private` 或 `--public`）：
   ```bash
   gh repo create <repo-name> <可見度> --source=. --push   # 不寫帳號：建在 gh 目前登入的帳號底下
   ```
   選公開前先提醒一句：公開 repo 的內容與 commit 歷史所有人都看得到，確認沒有金鑰、個資或未公開素材再建。
13. **回填 `AGENTS.md`**〈工作約定〉第 1 條的 GitHub 位置（`<owner>/<repo>`，並註明公開／私有）

### L3：Obsidian（MCP 可用才做，否則跳過並註明）

14. 在 vault 根目錄建立與專案資料夾**同名**的資料夾
15. 建立 `<資料夾名>/專案工作流程.md`，照這個骨架（說明文字換成實際內容，還沒有內容的段落只留標題）：

    ```markdown
    ---
    title: <資料夾名> 專案工作流程
    date: <今天，YYYY-MM-DD>
    type: 專案工作流程
    tags:
      - 專案
      - <1–3 個主題標籤>
    ---

    # <資料夾名> 專案工作流程

    ## 📌 專案背景與詳細脈絡

    ## 💡 決策紀錄（為什麼這樣做）

    ## 🔗 素材與相關筆記連結

    ## 🕳️ 踩坑筆記

    ## 🗓️ 最近更動紀錄

    | 日期 | 變動摘要 | 同步狀態 |
    |---|---|---|
    | <今天> | 專案初始化 | <已推／未推／無 repo> |
    ```

    - frontmatter 四個欄位都要有。`date` 是筆記的建立日期，之後不改；不加 `updated`，更動紀錄已經有日期
    - 標籤不能有空格，用 `-` 連接。vault 自己的規則檔（根目錄的 `AGENTS.md`）另有規定時以它為準
    - 各段寫什麼、寫多長，由收工技能（project-shutdown）的 L3 步驟規定，這裡不重複

    這五段是**專案歷史的正本**：`AGENTS.md` 只放長期有效的規則、`handoff.md` 每次收工整份重寫，兩者都不記得發生過什麼。沒建 L3 的專案，歷史只剩 `git log`——那種專案的 commit 訊息要寫得夠完整。
16. **回填 `AGENTS.md`**〈工作約定〉第 1 條的 Obsidian 筆記路徑（vault 內路徑）。開工與收工技能靠這一條判斷專案有沒有 L3，不要漏

### 回報

給使用者一個層級 checklist：

```
🏗️ 本專案初始化至第 N 層級
✅ L1 本地：AGENTS.md ＋ handoff.md ＋ CLAUDE.md（橋接，讓 Claude Code 也讀得到藍圖）＋ README.md
✅ L2 GitHub：<帳號>/<repo>（私有／公開，照使用者的選擇寫）
⚠️ L3 Obsidian：未建（這台電腦沒有 Obsidian MCP，之後可在有 Obsidian 的電腦說「補建第三層級」）
```

## 不該做的事

- ❌ 未經確認就覆蓋既有的 `AGENTS.md`／`handoff.md`／`CLAUDE.md`；既有的 README 一律不覆蓋
- ❌ 把 `AGENTS.md` 的規則抄進 `README.md`（README 只寫是什麼、怎麼用，規則用連結指過去）
- ❌ 只建 `AGENTS.md` 就結束（原生讀取有四種場合失效，一定要補 `CLAUDE.md` 橋接）
- ❌ 把專案內容同時抄進 `AGENTS.md` 和 `CLAUDE.md`（藍圖只留一份，`CLAUDE.md` 只做 import）
- ❌ 在初始的 `AGENTS.md` 裡放資料夾樹、空的佔位節，或刪改〈工作約定〉的四條
- ❌ 在初始的 `AGENTS.md` 裡放「最近進度」或決策記錄區塊（藍圖只放長期有效的東西；歷史寫 Obsidian 或靠 `git log`）
- ❌ 電腦沒 gh／Obsidian 時報錯中斷（正確行為：跳過該層級、在回報中註明原因）
- ❌ 把 `.env`、API key 之類敏感檔 commit 進 git
- ❌ 把 `handoff.md` commit 進 repo（含真實電腦名與本機路徑；私有 repo 也一樣，它可能之後轉公開）
- ❌ 沒問使用者就決定 repo 可見度（一定要問公開或私有；沒回答才用 private 當預設）

## 注意事項

- 所有訊息與檔案內容使用**繁體中文**
- 本 skill 的**原始檔**在 `我的雲端硬碟/agents/agent-project-flow/skills/project-init/`（靠 Google 雲端硬碟跨電腦同步），各家 agent 的安裝副本是它的複本。一律改原始檔，改完說「**同步技能**」交給全域技能 `skill-sync` 覆蓋所有安裝副本——副本裝在哪幾個路徑、怎麼驗證，都由那個技能負責，這裡不重複一份
- 之後的日常循環交給搭檔技能：開工（project-startup）讀、收工（project-shutdown）寫

