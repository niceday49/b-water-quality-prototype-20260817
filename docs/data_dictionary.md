# 資料字典

## stations_demo.csv
- station_id / station_name：模擬測站識別
- lat / lon：模擬座標
- river_zone：上／中／下游教學分類
- data_completeness_pct：資料完整率（模擬）
- pollution_sources_3km：3km 內污染源數量（模擬）
- sewer_connection_pct：下水道接管率（模擬）
- elevation_m：高程（模擬）

## station_monthly_demo.csv
- month：月份
- rainfall_mm：降雨量（模擬）
- bod_mg_l / ss_mg_l：水質指標（模擬）
- anomaly_flag_demo：教材故意建立的 target；1=教學異常標記，0=非異常

## candidate_sites_demo.csv
- 模擬新增測站候選位置，用於 What-if 涵蓋率比較。
