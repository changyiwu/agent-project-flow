# 跨平台約定（Windows ↔ macOS）

> 同一份技能／腳本要在兩個平台都能跑時，這裡是唯一權威。
> 時效性等級同 `AGENTS.md`：**長期有效**，只有規則本身變了才改；逐次的踩坑經過留 Obsidian。
> **這份檔是邊撞邊長的**——先在 mac 上實測，撞到什麼才補什麼，不預先寫規格。

## 執行環境

一律 **pwsh 7**（macOS：`brew install --cask powershell`），不可退回 Windows PowerShell 5.1。

## 路徑原則（只有一條）

**路徑一律相對 cwd，或從 cwd 往上找；不要解析「雲端硬碟根」。**

實際會用到的存取模式只有這兩種，而兩種都天生跨平台：

- 技能操作的是**當前專案目錄**，agent 啟動時 cwd 就是它
- 要找上層共用資料夾（例如 `.skill-install/`）就**從 cwd 往上走**（見 `skill-sync` 步驟 4）

跨專案互相引用時**不要寫絕對路徑**，改成相對路徑或往上找——這樣就永遠不需要知道雲端硬碟掛在哪。

### 唯一的例外：全域技能

**全域安裝的技能沒有 cwd 可以當錨點**——它從任何工作目錄都可能被觸發，而它要用的專案跟它自己的安裝位置沒有關係。這種技能只能當場解析絕對路徑，兩條規矩：

1. **候選清單 ＋ 錨點驗證**，不可寫死。Windows 試 `$HOME` 與各磁碟機根下的雲端硬碟資料夾，macOS 掃 `~/Library/CloudStorage/GoogleDrive-*`（帳號名不定，一定要用萬用字元）。
2. **用專案裡的某個檔案認人**（例如 `clone.py`），不能只 `Test-Path` 資料夾——mac 掛兩個 Google 帳號時會挑到錯的那顆而且毫無徵兆。

實例見 `media-voice-clone/skills/voice-clone/SKILL.md` 的步驟 1。

寫程式碼時的三條配套規則：

- 組路徑一律 `Join-Path`，不要出現字面 `\`（為什麼會靜默失敗見下面第 5 坑）
- 正則裡的分隔符一律 `[\\/]`
- 需要單一分隔符字元時用 `[IO.Path]::DirectorySeparatorChar`

## 五個坑（都是「不報錯」型的）

這五個的共同特徵：**失敗時沒有任何錯誤訊息**，所以要先知道才找得到。

### 1. `$IsWindows` 在 5.1 是 `$null`，不是 `$false`

任何 `if ($IsWindows) {...} else {...}` 在 5.1 上會**直接掉進 macOS 分支**，然後回報「找不到 X」——失敗原因指向完全錯誤的方向。有分支就先擋：

```powershell
if ($null -eq $IsWindows) { throw '需要 PowerShell 7；5.1 沒有 $IsWindows，會靜默走錯分支' }
```

### 2. `$env:COMPUTERNAME` 在 macOS 是空字串

一律用 `[Environment]::MachineName`。用錯的兩個後果都不報錯：

- `handoff.md` 的「最後更新者 @ 電腦名」寫出空白，跨機接手時看不出上次是哪台
- `skill-sync` 步驟 7 的 `"$me.json"` 會生出一個**檔名就叫 `.json`** 的隱藏檔，別台永遠讀不到那台裝了什麼，於是那台的技能全被歸進「都沒裝（八成是刻意的）」

### 3. 中文檔名的 NFD／NFC 差異

macOS 檔案系統用 NFD、Windows 用 NFC，同一個「我的雲端硬碟」在兩邊的 bytes **不同**，字串等值比對會失敗**而路徑其實有效**。

git 的 `core.precomposeunicode` 會在 mac 端轉回 NFC（新版預設開），但要確認：

```powershell
git config --get core.precomposeunicode    # mac 上應為 true
```

比對含中文的路徑時用 `Test-Path`／`Resolve-Path` 判斷實體存在，不要用 `-eq` 比字串。

### 4. macOS 的 APFS 預設不分大小寫

`Skill.md` 與 `SKILL.md` 在 mac 上是同一個檔（Linux 則不是）。**不要靠大小寫區分兩個檔名**，也不要在雲端硬碟上做「只改大小寫」的更名——GDrive 同步這種更名容易產生重複檔或不傳播。

### 5. macOS 的反斜線是合法檔名字元，不是分隔符

`"$HOME\.claude\skills\x"` 在 mac 上**不會**報「路徑格式錯誤」。它組出來的是一個名字裡真的帶反斜線的單層項目，於是 `Test-Path` 回 `False`，技能只會說「找不到腳本」——失敗原因指向完全錯誤的方向。

這條是上面〈路徑原則〉那句「不要出現字面 `\`」的後果說明，也是最常被漏掉的一種：前面幾條路徑規則都要求開頭有磁碟機代號，**變數接反斜線那種組法完全不在它們的視野內**。2026-09-20 補進 `check-platform.py` 後一次掃出 7 個 repo、47 處。

正解一律 `Join-Path`：

```powershell
$skills = Join-Path $HOME '.claude/skills'      # 正斜線兩平台都吃
```

### 檢查器怎麼分辨「路徑」與「正則」

這條規則在 `check-platform.py` 裡分成兩段，因為「變數接反斜線」與「整串都是字面」要用不同的方式才抓得準：

| 形態 | 例子 | 怎麼抓 |
|------|------|--------|
| 變數接反斜線 | `"$GEOM\render.py"` | `$變數` 當錨點，任何語言都掃 |
| 整串字面 | `'skills\clasp-setup'` | **只在 PowerShell 語境**掃，見下 |

第二種為什麼要限定語境：**兩種語言對反斜線的語意相反**。PowerShell 的跳脫字元是反引號，所以字串裡的反斜線幾乎必然是路徑分隔符；Python 剛好相反（`\n`、`\d`、`\s` 滿天飛）。混在一起掃必然誤報——實測「任何語言都掃」的版本會把 `re.split(r"\r?\n\r?\n")` 與 JSON 裡的 `"2 天前是\n4×(-2)"` 全算成路徑。

四層過濾，缺一層誤報就爆掉：

1. 只看 `.ps1`／`.psm1`，以及 `.md` 裡**標了 `powershell`** 的圍籬（沒標語言的圍籬一律不算——寧可漏，不要誤報）
2. 排除同一行有 `-match`／`-replace`／`-split`／`[regex]` 的（PowerShell 裡唯一會把字串當正則吃的場合）
3. 反斜線後面要接**兩個**路徑字元（首字可為點，因為 `.claude` 這種隱藏目錄很常見）
4. 排除含字元類別 `[...]` 或量詞 `{n,m}` 的行——補第 2 層漏掉的「正則存進變數、運算子不在同一行」

`.ps1` 的整行註解不套這條規則：註解不會執行，提到 `configs\profile.cmd` 這類檔名不是缺陷。只放行這條——磁碟機代號、環境變數那幾條在註解裡照掃。

已知的兩個代價，都是**漏報不是誤報**：反斜線後緊接 `<佔位符>` 的寫法抓不到；非 PowerShell 檔裡的字面路徑也抓不到。

⚠️ **登錄檔路徑（`HKLM:` 那串）與磁碟機字母的範例路徑不要自動轉**。前者根本不是檔案路徑，正斜線是錯的；後者只會半轉成前半反斜線後半正斜線的四不像。這兩類用行內 `platform-ok:` 標記。

## 檢查器的用法與豁免

`python tools/check-platform.py`：不帶參數掃所有同層專案，帶路徑只掃指定的專案。它**只掃 git 追蹤中的檔案**，所以本機專屬的 `_work/`、`.mcp.json`、`settings.local.json` 自動排除，代價是還沒 `git add` 的新檔也掃不到。

豁免有三種，數量分開印在總結裡——看得見的豁免才叫豁免：

1. **整檔平台專屬**：寫進該 repo 根目錄的 `.platform-ok`。以 `/` 結尾的項目豁免整個資料夾，只給原樣收錄的第三方上游程式碼用
2. **檔案跨平台、個別行包在 `if ($IsWindows)` 裡**：行內加 `platform-ok:` 註解
3. **教學文件裡標了平台的程式碼區塊**：同一節裡 Windows 與 macOS 兩邊都在時自動靜音，兩邊對稱。這種區塊不可改用行內註解豁免——它們是給初學者整段複製貼上的，註解會被一起貼走

自動靜音只認明確標了平台的區塊。「Windows 版在上、macOS 版在下，但上面那塊沒標題」的寫法仍會命中，該補的是標題（例如 `**Windows（PowerShell）**`），不是放寬工具。標題要自成一行：圍籬前最近的非空行若是說明的續行，就配不到對。

另有兩種情形工具自己放行，不必標：同一行兩平台都寫了的直譯器路徑（例如 Python 三元式同時寫出 Windows 與 macOS 的 venv 直譯器位置，算進靜音數）；`.ps1` 整行註解裡的字面反斜線（註解不會執行，等同散文，不計數）。

## 編碼：一律 UTF-8 無 BOM

`.md`、`.ps1`、`.py` **全部無 BOM**，沒有例外。

舊規則「`.ps1` 必須含 BOM，否則 PowerShell 5.1 當成 ANSI 讀、中文字串爛掉」**已廢止**——那條的前提是 5.1，而 5.1 不再是支援目標。兩條相反的編碼規則就此收斂成一條。

用 PowerShell 寫檔一律：

```powershell
[IO.File]::WriteAllText($path, $text, [Text.UTF8Encoding]::new($false))
```

不要用 `Set-Content -Encoding UTF8`。

> 既有的 `.ps1` 多數還帶著 BOM。**pwsh 7 讀有 BOM 的檔沒問題**，所以不急著全部重存；處理到哪個專案就順手把那個專案的檔案改成無 BOM 即可。

## 能力分級：不強求對等

跨平台**不等於功能對等**。某個能力在 mac 上沒有對應時，正確行為是**明說**，不是找次級替代品硬湊。

| 能力 | Windows | macOS | 處置 |
|------|---------|-------|------|
| Word 轉 PDF（`docx2pdf`） | ✅ COM | ✅ 需 Word for Mac | 同一個套件兩條路：Windows 走 COM、macOS 走 AppleScript。**兩邊都要求裝桌面版 Word**，沒有就明說缺前置 |
| PowerPoint 逐頁匯出 PNG、Word 讀 `.doc` | ✅ COM | ⚠️ 能力有，但要自己寫 | **沒有 mac 對應的是 COM 這個介面，不是那個能力**——Office for Mac 有 AppleScript 字典，PowerPoint 可 `export` 成 PNG、Word 可開 `.doc` 另存。差別只在沒有現成套件把兩條路包起來（`docx2pdf` 有，所以它兩邊都能用）。在寫出 AppleScript 那條路之前，mac 上標為不可用並停下 |
| 離線語音備援 | SAPI | `say` | 備援鏈末端換掉；前面的 Edge-TTS 兩層本來就跨平台 |
| 瀏覽器 headless 截圖 | Edge | Chrome／Edge 皆可 | 偵測可用瀏覽器，不寫死執行檔路徑 |
| Tesseract OCR | `C:\Program Files\Tesseract-OCR` | `brew --prefix tesseract` | 一律 `Get-Command tesseract`，不寫死安裝路徑 |
| 套件安裝 | winget | brew | 只有安裝指示分流，其餘步驟共用 |
| chezmoi | 已決定不裝 | — | 不處理 |

實作規範，三條：

1. **技能的〈環境需求〉要寫明平台支援**，不支援時的行為是「講清楚 ＋ 建議替代做法」，**不是靜默降級**——靜默降級會產出看起來正常、其實是次級品的結果，比直接失敗更難發現。
2. **偵測工具用 `Get-Command`，不要寫死安裝路徑。** 兩個平台的安裝位置本來就不同，寫死等於保證有一邊會壞。
3. ⚠️ **不要為了跨平台把 Office COM 換成 LibreOffice。** `slides-staff-share/AGENTS.md` 已經驗證過：`soffice` 在 Windows 會因 `socket.AF_UNIX` 直接 `AttributeError`，而且它替換字型導致字寬不同，「文字有沒有溢出」會**判斷錯誤**——那是比不支援更糟的失敗方式。**這個理由在 mac 上一樣成立**，所以 mac 的正解是 AppleScript 驅動 Office，不是改用 LibreOffice。

4. **「沒有 mac 對應」要分清楚是「介面」還是「能力」。** COM 確實只有 Windows 有，但 Office for Mac 是 AppleScript 可驅動的——把「要另外寫一條路」講成「做不到」，會讓本來能做的事被永久劃掉。判斷方式：那個功能靠的是**應用程式**（Word／PowerPoint／Excel，mac 有）還是**Windows 專屬子系統**（WMI、登錄檔、Smart App Control，mac 沒有）。

## Windows on ARM（第三種環境，尚未實機驗證）

上面講的「Windows」預設是 x64。Windows on ARM（例如 RTX Spark／N1X、Snapdragon）路徑規則、pwsh、編碼全部照 Windows，**差別只在原生二進位與 GPU**：

- **判斷架構看作業系統，不看 pwsh 自己**：`[Runtime.InteropServices.RuntimeInformation]::OSArchitecture -eq 'Arm64'`。x64 版 pwsh 在 ARM 上模擬執行時，`ProcessArchitecture` 會回報 `X64`
- **x64 程式靠 Prism 模擬照樣能跑**（Tesseract、只出 x64 的 Electron 打包、puppeteer 的 Chrome），只是比較慢——這類不算壞，不用改
- **會真的壞的是「看到 NVIDIA 就走 CUDA」的寫死**：PyTorch 的 `cu128` 這類索引沒有 `win_arm64` wheel，指定 `--index-url` 後 uv 不會去別處找，直接安裝失敗
- **「改走 CPU」還不夠，Python 環境本身可能就建不起來**：原生 ARM64 的 Python 會去找 `win_arm64` wheel，而很多套件沒有——`torchaudio`（官方索引連 CPU 版都沒有）、`pyarrow`、`tiktoken`、`soxr`、PyMuPDF 舊版、新版 `cryptography`。沒有 wheel 就退回原始碼編譯，ARM 上幾乎必敗。**Python 專案在 ARM 上預設建 x64 環境**：`uv venv --python cpython-3.12-windows-x86_64-none`，整個環境靠 Prism 模擬（GPU 用不到，走 CPU）。要不要改原生，用 `uv pip compile <需求> --python-platform aarch64-pc-windows-msvc --python-version 3.12` 解析後逐一查 wheel，全部有才改
- **GPU 只有原生 ARM64 環境用得到**：模擬中的 x64 程式載不到 ARM64 的 NVIDIA 驅動。NVIDIA 另有開發者預覽的 PyTorch 索引（`https://pypi.nvidia.com/nvtorch_oot_nightly`，有 `win_arm64` 的 CUDA 版 torch／torchaudio／torchvision），但其他相依缺 wheel 的問題照樣在。只在相依全部解得開、且使用者同意用預覽版時才走這條
- **RTX Spark 是統一記憶體**：`nvidia-smi` 的 `memory.total` 可能回 `[N/A]`、登錄檔的 VRAM 很小，用「VRAM ≥ N GB」篩獨顯的邏輯必然落空。照 Apple Silicon 的方式以系統記憶體比例估
- **原生指令失敗不受 `$ErrorActionPreference = 'Stop'` 管**，安裝腳本的 `uv`／`pip` 要自己檢查 `$LASTEXITCODE`——ARM 上原生套件裝不起來的機率高，沒檢查就會一路印「安裝完成」
