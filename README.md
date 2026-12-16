# 🚇 港鐵車費快查（MTR Fare Checker）

輕量級港鐵官方車費查詢網頁工具，專為公司交通費報銷（Claim）而設，支援 **GitHub Pages** 直接開啟使用，並透過 **GitHub Actions** 每日自動由港鐵開放數據同步最新票價。

## 功能特色

- **開連結即用**：純靜態網頁，無須安裝任何軟件、亦無須啟動本機 PowerShell / `.bat`。
- **英文排序雙語站名**：起點及終點站選單按英文字母排序並附中文站名，支援一鍵互換起終點。
- **成人八達通 / 單程票切換**：顯示及一鍵複製兩位小數金額（例如 `$12.50`）。
- **每日自動同步官方票價**：GitHub Actions 每日香港時間 06:00 自動檢查港鐵官方 CSV，如有更新會自動提交並重新發佈網頁。
- **離線快取提示**：無法連線時會自動改用瀏覽器快取，並清楚標示快取日期作提醒。

## 專案結構

```text
.
├── index.html                        # 網頁主頁
├── data/
│   ├── mtr_lines_fares.csv           # 港鐵官方車費 CSV
│   └── meta.json                     # 數據更新時間及校驗資訊
├── .github/
│   └── workflows/
│       ├── deploy-pages.yml          # 自動部署至 GitHub Pages
│       └── update-fares.yml          # 每日同步港鐵官方票價並觸發部署
├── .nojekyll                         # 停用 Jekyll 處理以加速部署
├── .gitignore
├── LICENSE
└── README.md
```

## 上載至 GitHub 及啟用 GitHub Pages 步驟

### 1. 建立 GitHub Repository 並推送檔案

在 GitHub 建立一個新的公開（Public）Repository（例如 `mtr-fare-checker`），預設分支為 `main`，然後在本機此資料夾執行：

```bash
git init -b main
git add .
git commit -m "Initial commit: MTR Fare Checker for GitHub Pages"
git remote add origin https://github.com/<你的用戶名>/<你的Repo名稱>.git
git push -u origin main
```

> 亦可直接在 GitHub 網頁版使用 **Add file → Upload files** 上載整個資料夾內容（留意需要一併上載隱藏資料夾 `.github` 及 `.nojekyll`）。

### 2. 開啟 GitHub Pages

1. 進入 Repository 的 **Settings** → 左側選單 **Pages**。
2. 在 **Build and deployment → Source** 選擇 **GitHub Actions**。
3. 到上方 **Actions** 分頁，點選 **Deploy to GitHub Pages** → **Run workflow**（或日後每次推送至 `main` 都會自動部署）。
4. 完成後即可經以下網址開啟使用：
   ```text
   https://<你的用戶名>.github.io/<你的Repo名稱>/
   ```

### 3. 手動觸發票價更新（可選）

除每日香港時間早上 06:00 自動檢查外，你亦可隨時在 **Actions** → **Update MTR Fares** 點選 **Run workflow** 手動向港鐵官網拉取最新車費 CSV。

## 本機預覽

由於瀏覽器安全限制，直接雙擊 `index.html`（`file://`）無法 `fetch` CSV 檔案。如需在本機預覽，可在專案根目錄啟動任何簡易 HTTP 伺服器：

```bash
python -m http.server 8000
```

然後用瀏覽器開啟 `http://localhost:8000`。

## 數據來源與免責聲明

- 數據來源：[港鐵官方開放數據 — 車費 CSV](https://opendata.mtr.com.hk/data/mtr_lines_fares.csv)
- 本工具未計算個別優惠、免費轉乘及其他特別票務安排，亦不包括機場快綫及輕鐵。
- 實際報銷金額請以港鐵官方公佈為準。
