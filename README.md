# 跨電腦專案管理三技能（agent-project-flow）

> 讓你的專案在**任何電腦、任何 Agent** 之間無縫接續。
> 三個口令搞定一切：「**初始化專案**」「**開工**」「**收工**」。

## 這包裡有什麼

| 技能 | 口令 | 做什麼 |
|------|------|--------|
| `project-init` | 「初始化專案」 | 為專案建立藍圖（AGENTS.md）＋交接檔（handoff.md）＋Claude Code 橋接檔（CLAUDE.md）＋說明文件（README.md），有 GitHub 就順便建 repo（會問你要公開還是私有），有 Obsidian 就建詳細筆記 |
| `project-startup` | 「開工」 | 讀藍圖＋交接檔，回報上次做到哪（含「上次在哪台電腦收工」）、git 狀態、這台的全域技能副本有沒有跟上來源（選用，見下）、建議下一步 |
| `project-shutdown` | 「收工」 | 更新藍圖進度、改寫交接檔、git commit + push、詳細紀錄寫進 Obsidian |

**選用：技能副本驗證**。開工會比對這台所有同層專案的全域技能副本與來源，收工在改動碰到 `skills/` 時比對本專案的；兩者用的都是 [`skill-sync`](https://github.com/changyiwu/agent-skill-sync) 技能帶的 `verify-copies.ps1`。沒裝 `skill-sync` 就略過這一步並在報告註明，其餘流程不受影響。

**通用約定**。開工還會帶進一組每個專案都一樣的約定（雲端硬碟上的專案以 git 為準、文字檔存成 UTF-8 無 BOM、藍圖檔名與 `CLAUDE.md` 橋接、技能放哪裡…），所以各專案的 `AGENTS.md` 只要寫自己的規則。內容在 `skills/project-startup/SKILL.md` 的〈通用約定〉一節，不合用可以直接改。

## 三個層級：工具裝到哪，技能就做到哪

這三個技能會**自動偵測**你的工具鏈，不用選版本：

| 層級 | 需要安裝 | 你會得到 |
|------|---------|---------|
| **L1 本地** | 什麼都不用（建議專案放 Google 雲端硬碟資料夾） | `AGENTS.md`＋`handoff.md`＋`CLAUDE.md`（橋接）＋`README.md`，跨電腦靠雲端硬碟同步 |
| **L2 +GitHub** | [GitHub CLI](https://cli.github.com/)（`gh auth login` 登入） | 版本控制＋雲端備份，貼網址就能分享專案 |
| **L3 +Obsidian** | Obsidian＋Obsidian MCP | 專案詳細筆記（第二大腦） |

三層資訊的讀取頻率不同——這是整套設計的核心：

- `AGENTS.md`＋`handoff.md`：**每個 session 都讀**（放交接必需的精簡資訊）
- GitHub：**指定才讀**（備份與歷史）
- Obsidian：**有需要才讀**（完整脈絡與細節）

分家的判準是**時效性**，不是詳細程度——這決定了每樣東西該寫進哪個檔：

| 檔案 | 時效 | 寫入方式 | 放什麼 |
|------|------|---------|--------|
| `handoff.md` | **只對下一個 session 有效**，過期即丟 | 每次收工整份重寫 | 做到哪、下一步、**這次**的暫時 workaround |
| `AGENTS.md` | **長期有效**，每個 session 都適用 | 只有規則本身變了才改 | 目標、還沒做完的待辦、必守規則、〈動手前先讀〉對照表 |
| `docs/rules/<主題>.md` | **長期有效**，但只有做那一塊工作才用得到 | 同上 | 某一塊工作的規則（選用，專案變大才拆） |
| Obsidian／`git log` | **歷史**：發生過什麼、為什麼 | 就地增修；舊紀錄搬到 `歷史日誌.md`，不刪除 | 決策紀錄、踩坑完整版、逐次進度 |

三個實務後果：

1. **`AGENTS.md` 不放「最近進度」這種逐次流水帳**，也不放決策理由。它每個 session 都要被重讀，放進去就是無限膨脹。歷史有 Obsidian 就寫 Obsidian，沒有就靠 `git log`（所以 commit 訊息要寫「做什麼**＋為什麼**」）。
2. **`handoff.md` 該蒸發，不該結晶**。驗收標準：整份刪掉不該損失任何長期資訊。收工時 `project-shutdown` 會逐條檢視上一版的「⚠️ 注意事項」和這次對話新得到的經驗，會反覆遇到的坑收斂成一句規則，升級進 `AGENTS.md` 或 `docs/rules/`、並從交接檔刪掉。
3. **`AGENTS.md` 變長就拆到 `docs/rules/`**。留在本文的只有：違反後救不回來的、要先問使用者的，以及每種工作都用得到的規則。其他的依工作分檔，由〈動手前先讀〉表指過去（「改 `raffle.js` 之前先讀哪一份」）。拆出去的規則不會自動載入，所以表一定要列全。超過 120 行或 5,000 字時，收工會提醒；小專案不必拆。看過之後決定不拆的，在專案根目錄的 `.agents-ok` 寫一行 `AGENTS.md  # 理由`，收工就不再提醒，只列出目前長度。

## 安裝

```bash
git clone https://github.com/changyiwu/agent-project-flow.git
```

把 `skills/` 底下的 `project-init/`、`project-startup/`、`project-shutdown/` 三個資料夾原名複製到你的全域技能目錄（資料夾名已等於 `SKILL.md` 的 `name`）：

- Claude Code：`~/.claude/skills/`

然後跟你的 Agent 說一句：

> 「把剛裝的三個技能裡的 `<你的GitHub帳號>` 和 `<你的email>` 占位符，換成我的 GitHub 帳號和 email」

（只有 `project-init` 會用到，L1 使用者可跳過這步。）

### 改了技能之後

改動一律動這個 repo 的原始檔，改完說一句「**同步技能**」，交給全域技能 [`skill-sync`](https://github.com/changyiwu/agent-skill-sync) 覆蓋各家的安裝副本。同步的做法、驗證方式與注意事項都寫在那邊，本 repo 不重複一份。

> ⚠️ 編輯 SKILL.md 時**不要存成含 BOM 的 UTF-8**。開頭的 `EF BB BF` 會讓 frontmatter 解析失敗，技能雖然載入得了但描述變成 `---`、觸發不了。

## 典型的一天

```
早上（家裡電腦）
  你：「開工」
  Agent：📂 專案 xxx（第 2 層級）
         📘 上次做到哪：完成了報名表單（昨天 22:10，Claude Code @ 學校電腦）
         ⚠️ 上次在另一台電腦收工，GDrive 已同步完成
         ➡️ 建議下一步：1. 接 Firebase 寫入 …

  （工作中……）

晚上
  你：「收工」
  Agent：✅ L1：AGENTS.md 進度已更新、handoff.md 已改寫
         ✅ L2：已 commit + push「新增報名表單 Firebase 寫入」
```

## 三個核心檔案

- **`AGENTS.md`**（專案藍圖）：用 AGENTS.md 開放標準命名——Codex、Gemini CLI、OpenCode 都會自動讀，換 Agent 不用改檔案
- **`handoff.md`**（交接檔）：記錄「目前做到哪／下一步／注意事項／**最後更新者＋電腦名＋有沒有 push**」。不管是**換電腦**還是**換 Agent** 接手，都先讀這個檔。**不進 git**（`project-init` 會直接寫進 `.gitignore`）——它天生含真實電腦名與 `C:\Users\...` 絕對路徑，跨電腦靠雲端硬碟同步就夠了，不需要也不該進公開 repo
- **`CLAUDE.md`**（橋接檔）：Claude Code 自 v2.1.277 起能原生讀 `AGENTS.md`，但**有 `CLAUDE.md` 時就只讀 `CLAUDE.md`**，且原生讀取在 Bedrock／telemetry 停用／停用 hooks／升級後第一個 session 會失效（[官方文件](https://code.claude.com/docs/en/memory)明載），所以一律用一行 `@AGENTS.md` 把藍圖 import 進來。藍圖仍只有一份，四家 Agent 都吃得到

```markdown
@AGENTS.md
```

`CLAUDE.md` 就只有這一行。只有 Claude Code 才需要的規範，寫在 `AGENTS.md` 末尾的〈Claude Code 專屬〉一節（沒有就不設），規範永遠只有一處。

> 官方另一個做法是 `ln -s AGENTS.md CLAUDE.md`，但 Windows 建 symlink 要系統管理員或開發者模式，所以一律用 `@` import。
> 驗證方式：在 Claude Code 裡跑 `/context`，看 **Memory files** 有沒有列到 `CLAUDE.md`。

- **`README.md`**（說明文件）：給**人**看的專案門面（是什麼、功能、環境、怎麼用、部署、授權），格式比照 `agents/` 底下其他專案。規則不抄進來，只用一行連結指向 `AGENTS.md`；已有 README 的專案不會被覆蓋

範本在 `skills/project-init/templates/`，初始化技能會自動套用。

## 常見問題

**Q：專案資料夾一定要放 Google 雲端硬碟嗎？**
L1 的跨電腦同步就是靠雲端硬碟桌面版（要裝應用程式，不能只用網頁版）。不放 GDrive 也能用這三個技能，但跨電腦就得完全依賴 L2 的 git push／pull。

**Q：在 GDrive 資料夾跑 git 會出錯？**
初始化技能會自動設定 `git config windows.appendAtomically false`，這是 GDrive＋git 的已知坑。

**Q：兩台電腦可以同時開工同一個專案嗎？**
不建議——GDrive 會產生衝突副本。開工技能會顯示上次收工的電腦與時間，幫你避開這個情況。

**Q：我只有其中一台電腦裝 Obsidian，怎麼辦？**
沒關係，這正是自動偵測的用途：沒 Obsidian 的電腦收工時會在 handoff.md 註明「L3 未更新」，回到有 Obsidian 的電腦再補。
