# B 隊｜水質管理不加班神器 Starter Project

## 目前已經可以做什麼？
- 讀取 18 個模擬測站
- 顯示測站基本資料與月資料
- 提供最基本的資料檢視畫面

## 你要用 Codex 加上的功能
1. 資料品質檢查／整併
2. P75 情境標記
3. 透明規則評分
4. 可選：簡單模型＋Feature Importance（XAI）
5. 涵蓋率 Prototype
6. 候選點 What-if 模擬
7. 報告草稿＋HITL
8. KPI Demo

## 啟動
```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

## 重要
- 所有資料、權重、target 都是教學模擬。
- 本專案只產生「優先檢視／決策輔助」結果，不宣稱任何測站應撤除或新增。
