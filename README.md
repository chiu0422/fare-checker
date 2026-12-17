# 🚇🚌 香港交通車費快查（港鐵・九巴・城巴）

輕量級香港公共交通官方車費查詢網頁工具，專為公司交通費報銷（Claim）而設，支援 **GitHub Pages** 直接開啟使用，並透過 **GitHub Actions** 每日自動由港鐵及運輸署開放數據同步最新票價。

## 功能特色

- **🚇 港鐵 MTR 查價**：英文排序雙語站名選單、一鍵互換起終點、成人八達通 / 單程票切換。
- **🚌 九巴／城巴單程查價**：
  - 輸入路線號碼（或地點）即時篩選，支援常規班次及特別班次。
  - **過海聯營線合併顯示**（例如 `101`、`104`、`112`、`905` 等統一顯示為「九巴／城巴聯營」，不會重複出現）。
  - 選擇方向及上落車站，自動計算官方單程成人車費（含單向及雙向分段收費，並清楚標示原全程票價）。
  - 亦順帶涵蓋龍運（LWB）及龍運／城巴聯營路線。
- **一鍵複製金額**：顯示及複製兩位小數金額（例如 `$12.90`）。
- **每日自動同步官方數據**：GitHub Actions 每日香港時間 06:00 自動由港鐵官網及運輸署 DATA.GOV.HK 同步最新票價；有變動時自動提交並重新發佈網頁。
- **離線快取提醒**：無法連線時會改用瀏覽器快取並標示快取日期。

## 專案結構

```text
.
├── index.html                        # 網頁主頁（港鐵 + 九巴／城巴雙分頁）
├── data/
│   ├── mtr_lines_fares.csv           # 港鐵官方車費 CSV
│   ├── meta.json                     # 港鐵數據更新時間及校驗資訊
│   ├── bus_fares.json                # 運輸署九巴／城巴／聯營無損壓縮車費 JSON
│   └── bus_meta.json                 # 巴士數據更新時間、數量及校驗資訊
├── scripts/
│   └── update_bus_fares.py           # 運輸署 XML 下載及無損壓縮腳本（GitHub Actions 用）
├── .github/
│   └── workflows/
│       ├── deploy-pages.yml          # 自動部署至 GitHub Pages
│       └── update-fares.yml          # 每日同步港鐵 + 巴士官方票價並觸發部署
├── .nojekyll
├── .gitignore
├── LICENSE
└── README.md
```

## 上載至 GitHub 及啟用 GitHub Pages 步驟

1. **推送至 GitHub Repository**（建議 Public，分支為 `main`）：
   ```bash
   git init -b main
   git add .
   git commit -m "Add MTR + KMB/Citybus fare checker"
   git remote add origin https://github.com/<你的用戶名>/<你的Repo名稱>.git
   git push -u origin main
   ```
   > 如用 GitHub 網頁版手動上載，請留意 `.github/workflows/*.yml` 需透過 **Add file → Create new file** 建立或更新（網頁拖拉上載會略過 `.` 開頭檔案）。

2. **開啟 GitHub Pages**：
   - 進入 **Settings → Pages → Build and deployment → Source** 選擇 **GitHub Actions**。
   - 在 **Actions → Deploy to GitHub Pages** 確認已部署成功即可使用。

3. **手動觸發票價更新（可選）**：
   - 隨時可在 **Actions → Update MTR & Bus Fares → Run workflow** 手動同步港鐵及運輸署最新票價。

## 數據來源與免責聲明

- 港鐵車費：[港鐵官方開放數據 — 車費 CSV](https://opendata.mtr.com.hk/data/mtr_lines_fares.csv)
- 巴士車費：[運輸署 DATA.GOV.HK — 公共交通路線及車費資料（XML）](https://data.gov.hk/tc-data/dataset/hk-td-act_i1-public-transport-route-and-fare-information-xml)
- 本工具僅計算單程成人正價及官方分段收費；未計算轉乘優惠、多程合計、機場快綫、輕鐵及個別推廣優惠。實際報銷金額請以官方公佈為準。
