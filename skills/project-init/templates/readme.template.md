<!--
  README 範本（給「人」看的專案門面：GitHub 首頁、第一次接觸的使用者）。
  - 規則與工作約定寫在 AGENTS.md，這裡只寫「這是什麼、怎麼用」，不要抄規則過來（兩份會分叉）
  - README 會進 git，公開 repo 所有人都看得到：不寫電腦名、本機絕對路徑、帳號、金鑰
  - 不寫逐次進度（那是 handoff.md／Obsidian 的事），也不寫版本流水帳
  - 用不到的節整節刪掉；填好後把所有 HTML 註解（含本段）一併刪除
-->
# <專案名稱>

<一段話：這個專案是什麼、給誰用、解決什麼問題。有正式站或成品網址就放在這段。>

## 功能

<!-- 條列 3～7 項，每項一行，寫「使用者能做什麼」而不是「用了什麼技術」 -->
- <功能一>
- <功能二>

## 開始之前

- 先讀 [AGENTS.md](AGENTS.md)（專案藍圖：目標、資料夾結構、工作約定），再讀 `handoff.md`（上次做到哪，不進 git）。

## 需要的環境

<!-- 執行或開發需要裝什麼。純文件專案沒有就整節刪掉 -->
- <例：Node.js LTS、Python 3.12＋uv>

## 前置安裝

<!-- 用到別的 repo 的全域技能才寫，沒有就整節刪掉。基本必裝 repo 直接寫；其他 repo 一律標「選用」。
     每個技能都附 repo 網址，例：
- 基本 repo [agent-setup-guide](https://github.com/changyiwu/agent-setup-guide) 的 `draw` 技能（#05 生圖）：封面用
- **選用**：[teach-comic](https://github.com/changyiwu/teach-comic) 的 `comic` 技能：暖身漫畫；沒裝時自動略過
-->

## 使用方式

<!-- 本機開發、執行、測試、打包的指令；跨平台指令不同時兩邊都寫並各加標題（例：**Windows（PowerShell）**） -->
```bash
<指令>
```

## 部署

<!-- 部署到哪、怎麼觸發（push 自動部署或手動指令）。沒有就整節刪掉 -->

## 目錄

```text
<專案資料夾名>/
├── AGENTS.md        專案藍圖（規則都在這裡）
├── CLAUDE.md        Claude Code 橋接檔（@AGENTS.md）
├── README.md        本檔
└── output/          產出（不進 git）
```

## 授權

<!-- 有 LICENSE 檔就寫採用的授權並連過去；含第三方內容時另列出處。沒決定就整節刪掉 -->
