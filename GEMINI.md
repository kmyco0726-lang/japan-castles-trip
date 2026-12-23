---
description: JP 日本山陰山陽旅遊專案固定開發與 GitHub 自動同步推送規則
---

# JP 專案固定規則

本規則僅適用於 `JP`（`kmyco0726-lang/japan-castles-trip`）工作區。

## 1. Git 指令路徑與改前同步
- 本機 PowerShell 預設 `PATH` 不含 `git`，執行 Git 指令請使用完整路徑：`& 'C:\Program Files\Git\cmd\git.exe'`。
- 每天或每次開始修改檔案前，先執行 `git pull --ff-only` 確認與 `origin/main` 同步；若無法 fast-forward 或遠端有衝突，先停下回報，禁止 `push --force` 覆寫遠端歷史。

## 2. 專案多檔同步規範
- 行程或資料修改時，依影響範圍同步更新：
  - `index.html` 與 `trip.html`（兩檔保持逐字節完全一致）
  - `spots_data.js`、`spots_data.json`、`trip_schedule_data.json`、`admin.html`
- 新增或替換 `timetables/` 圖片時：
  - 同步更新 `timetables_b64.js`（僅存 `timetables/<檔名>` 單一 canonical key，由檔尾 IIFE 自動掛載裸檔名別名，避免重複膨脹）。
  - 確認所有檔案均 `< 25 MB`（符合 GitHub 上傳上限）。
- `CHECKLIST_DEFAULT` 區分團隊共用（`shared: true` 與 `train` 類，強制同步最新版）與個人打包（各自存於瀏覽器 `localStorage`）。

## 3. 每次更新完自動 Push 到 GitHub
- 所有檔案修改並通過驗證（語法、`index.html === trip.html`、圖檔與 Base64 一致）後，**直接自動執行**以下收尾流程，不需再等使用者另外下指令：
  1. 檢查 `git status`（遵守 `.gitignore`，不把 `*.bak*`、暫存檔、`.docx` 加進版控）。
  2. `git add` 本次相關異動檔案。
  3. `git commit` 寫明清楚的異動摘要。
  4. `git push origin main` 推送至 `https://github.com/kmyco0726-lang/japan-castles-trip`。
  5. 回報時附上 commit hash 與確認已 push 完成。
