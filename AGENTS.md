# Codex 專案規則

- 這是非資訊背景公務人員的教學 Prototype。
- 所有資料都是 SIMULATED；不得描述成正式監測結果。
- 不得把 Feature Importance 描述成因果關係。
- P75 只是示範性篩選門檻，不是正式專業標準。
- 不得輸出「應撤站」「確定冗餘」等結論；只能說「建議優先檢視／模擬結果」。
- 數值必須由程式計算；生成式 AI 只做解釋與報告草稿。
- 不可修改原始 demo CSV；如需衍生資料，輸出至 output/。
- 一次只完成任務卡要求功能。
- 每次修改後執行 `python -m py_compile app.py src/logic.py`。
- 核心邏輯改動後執行 `python tests/smoke_test.py`。
- 若使用模型，必須回報：target、features、train/test、指標、限制。
- 完成後用白話回答：吃什麼資料、怎麼算、AI在哪裡、人在哪裡。
