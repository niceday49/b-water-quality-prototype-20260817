import math
import pandas as pd


def p75(series: pd.Series) -> float:
    return float(series.quantile(0.75))


def month_range(monthly: pd.DataFrame) -> tuple[str, str]:
    months = pd.to_datetime(monthly['month'], format='%Y-%m')
    return months.min().strftime('%Y-%m'), months.max().strftime('%Y-%m')


def completeness_table(stations: pd.DataFrame, threshold: float = 80.0) -> pd.DataFrame:
    out = stations[['station_id', 'station_name', 'data_completeness_pct']].copy()
    out['review_status'] = out['data_completeness_pct'].apply(
        lambda value: '需人工確認' if float(value) < threshold else '未達示範標示條件'
    )
    return out.sort_values('station_id')


def numeric_ranges(monthly: pd.DataFrame) -> pd.DataFrame:
    labels = {
        'bod_mg_l': 'BOD',
        'ss_mg_l': 'SS',
        'rainfall_mm': 'rainfall',
    }
    rows = []
    for field, label in labels.items():
        series = pd.to_numeric(monthly[field], errors='coerce')
        rows.append({
            'item': label,
            'field': field,
            'min': float(series.min()),
            'max': float(series.max()),
            'range': float(series.max() - series.min()),
        })
    return pd.DataFrame(rows)


def rainfall_context_table(monthly: pd.DataFrame) -> tuple[float, pd.DataFrame]:
    rainfall = pd.to_numeric(monthly['rainfall_mm'], errors='coerce')
    threshold = p75(rainfall.dropna())
    out = monthly[['station_id', 'month', 'rainfall_mm']].copy()
    out['rainfall_p75'] = round(threshold, 1)
    out['rainfall_context'] = rainfall.apply(
        lambda value: '降雨資料缺值，需人工確認'
        if pd.isna(value)
        else (
            '高降雨情境，需人工確認'
            if float(value) >= threshold
            else '一般降雨情境'
        )
    )
    return threshold, out.sort_values(['station_id', 'month'])


def station_priority_table(stations: pd.DataFrame, monthly: pd.DataFrame) -> pd.DataFrame:
    source_threshold = p75(pd.to_numeric(stations['pollution_sources_3km'], errors='coerce'))
    rainfall_threshold = p75(pd.to_numeric(monthly['rainfall_mm'], errors='coerce').dropna())

    monthly_work = monthly[['station_id', 'rainfall_mm', 'anomaly_flag_demo']].copy()
    monthly_work['rainfall_numeric'] = pd.to_numeric(monthly_work['rainfall_mm'], errors='coerce')
    monthly_work['is_high_rainfall'] = monthly_work['rainfall_numeric'] >= rainfall_threshold
    monthly_work['demo_mark_count'] = pd.to_numeric(
        monthly_work['anomaly_flag_demo'],
        errors='coerce',
    ).fillna(0)

    monthly_summary = monthly_work.groupby('station_id', as_index=False).agg(
        high_rainfall_months=('is_high_rainfall', 'sum'),
        demo_mark_count=('demo_mark_count', 'sum'),
    )
    high_rainfall_count_threshold = p75(monthly_summary['high_rainfall_months'])

    out = stations[[
        'station_id',
        'station_name',
        'pollution_sources_3km',
        'data_completeness_pct',
    ]].merge(monthly_summary, on='station_id', how='left')
    out['high_rainfall_months'] = out['high_rainfall_months'].fillna(0).astype(int)
    out['demo_mark_count'] = out['demo_mark_count'].fillna(0).astype(int)

    out['source_points'] = (
        (pd.to_numeric(out['pollution_sources_3km'], errors='coerce') > source_threshold).astype(int) * 2
    )
    out['demo_mark_points'] = (out['demo_mark_count'] > 0).astype(int) * 2
    out['completeness_points'] = (
        (pd.to_numeric(out['data_completeness_pct'], errors='coerce') < 80).astype(int)
    )
    out['rainfall_points'] = (
        (out['high_rainfall_months'] > high_rainfall_count_threshold).astype(int)
    )
    out['total_score'] = (
        out['source_points'] +
        out['demo_mark_points'] +
        out['completeness_points'] +
        out['rainfall_points']
    )
    out['score_sources'] = out.apply(
        lambda row: (
            f"周邊來源數 +{row['source_points']}；"
            f"示範標記次數 +{row['demo_mark_points']}；"
            f"資料完整率 +{row['completeness_points']}；"
            f"高降雨情境 +{row['rainfall_points']}"
        ),
        axis=1,
    )
    out['priority_label'] = out['total_score'].apply(
        lambda score: '建議優先檢視'
        if score >= 4
        else ('維持觀察' if score >= 2 else '目前無特別提示')
    )

    return out[[
        'station_id',
        'station_name',
        'total_score',
        'score_sources',
        'priority_label',
        'high_rainfall_months',
    ]].sort_values(['total_score', 'station_id'], ascending=[False, True])


def anomaly_rate(monthly: pd.DataFrame) -> pd.DataFrame:
    out = monthly.groupby('station_id', as_index=False)['anomaly_flag_demo'].mean()
    return out.rename(columns={'anomaly_flag_demo':'anomaly_rate_demo'})


def minmax(series: pd.Series) -> pd.Series:
    lo, hi = float(series.min()), float(series.max())
    if hi == lo:
        return pd.Series([50.0]*len(series), index=series.index)
    return (series-lo)/(hi-lo)*100


def rule_score(stations: pd.DataFrame, monthly: pd.DataFrame) -> pd.DataFrame:
    """教學版透明評分；不是正式最佳化模型。"""
    rates = anomaly_rate(monthly)
    df = stations.merge(rates, on='station_id', how='left')
    df['pollution_score'] = minmax(df['pollution_sources_3km'])
    df['anomaly_score'] = minmax(df['anomaly_rate_demo'].fillna(0))
    # 教學簡化：資料完整度越高越能支持分析，直接作為 quality score
    df['quality_score'] = df['data_completeness_pct'].clip(0,100)
    # 空間獨特性留給任務卡新增；起始值 50 讓專案可跑
    df['spatial_uniqueness_score'] = 50.0
    df['priority_score_demo'] = (
        0.30*df['pollution_score'] +
        0.30*df['anomaly_score'] +
        0.20*df['spatial_uniqueness_score'] +
        0.20*df['quality_score']
    ).round(1)
    return df.sort_values('priority_score_demo', ascending=False)


def haversine_km(lat1, lon1, lat2, lon2):
    R=6371.0
    p1,p2=math.radians(lat1),math.radians(lat2)
    dp=math.radians(lat2-lat1); dl=math.radians(lon2-lon1)
    a=math.sin(dp/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(a))


def covered_fraction(points: pd.DataFrame, stations: pd.DataFrame, radius_km: float=3.0) -> float:
    """將 points 視為需被監測涵蓋的教學網格點；回傳有任一站在半徑內的比例。"""
    covered=0
    for _, p in points.iterrows():
        ok=False
        for _, s in stations.iterrows():
            if haversine_km(float(p.lat),float(p.lon),float(s.lat),float(s.lon)) <= radius_km:
                ok=True; break
        covered += int(ok)
    return covered/len(points) if len(points) else 0.0


def coverage_table(points: pd.DataFrame, stations: pd.DataFrame, radius_km: float = 3.0) -> pd.DataFrame:
    out = points[['point_id', 'lat', 'lon', 'risk_level_demo']].copy()
    covered_values = []
    for _, point in out.iterrows():
        covered = False
        for _, station in stations.iterrows():
            if haversine_km(float(point.lat), float(point.lon), float(station.lat), float(station.lon)) <= radius_km:
                covered = True
                break
        covered_values.append(covered)
    out['is_covered'] = covered_values
    out['coverage_status'] = out['is_covered'].apply(lambda value: '已涵蓋' if value else '未涵蓋')
    return out.sort_values('point_id')


def coverage_simulation(
    points: pd.DataFrame,
    stations: pd.DataFrame,
    candidates: pd.DataFrame,
    candidate_id: str,
    radius_km: float = 3.0,
) -> dict:
    before = coverage_table(points, stations, radius_km)
    selected = candidates.loc[candidates['candidate_id'] == candidate_id].iloc[0]
    candidate_station = pd.DataFrame([{
        'station_id': selected['candidate_id'],
        'station_name': selected['candidate_name'],
        'lat': selected['lat'],
        'lon': selected['lon'],
    }])
    after_stations = pd.concat([stations[['station_id', 'station_name', 'lat', 'lon']], candidate_station], ignore_index=True)
    after = coverage_table(points, after_stations, radius_km)

    before_count = int(before['is_covered'].sum())
    after_count = int(after['is_covered'].sum())
    total = len(points)
    newly_covered = after.loc[after['is_covered'] & ~before['is_covered'], ['point_id', 'risk_level_demo']]
    high_uncovered = before.loc[
        (~before['is_covered']) & (before['risk_level_demo'] == '高'),
        ['point_id', 'lat', 'lon', 'risk_level_demo', 'coverage_status'],
    ]

    return {
        'candidate_name': selected['candidate_name'],
        'before_rate': before_count / total if total else 0.0,
        'after_rate': after_count / total if total else 0.0,
        'uncovered_count': total - before_count,
        'newly_covered_count': int(len(newly_covered)),
        'high_uncovered_points': high_uncovered.sort_values('point_id'),
    }


def decision_report_draft(
    station_count: int,
    monthly_count: int,
    start_month: str,
    end_month: str,
    rainfall_p75: float,
    priority: pd.DataFrame,
    simulation: dict,
    radius_km: float,
) -> str:
    top_rows = priority.head(3)
    top_summary = '；'.join(
        f"{row.station_id}：{row.total_score}分，{row.priority_label}"
        for row in top_rows.itertuples(index=False)
    )
    high_review_count = int((priority['priority_label'] == '建議優先檢視').sum())

    return f"""AI 決策報告草稿

本報告為 Prototype 草稿，僅供人工覆核與討論，不代表正式行政判定。

一、分析範圍
來源：資料品質儀表板
本次讀取測站數：{station_count}
本次讀取月資料筆數：{monthly_count}
月份範圍：{start_month} 至 {end_month}

二、資料品質摘要
來源：資料品質儀表板
目前頁面顯示每個測站的資料完整率，80% 為 Prototype 示範門檻，不代表正式業務標準。

三、P75 降雨情境摘要
來源：P75 降雨情境提示區
全域 P75 rainfall：{rainfall_p75:.1f} mm
rainfall 大於或等於此數值的月資料，於頁面標示為「高降雨情境，需人工確認」；低於此數值者標示為「一般降雨情境」。

四、優先檢視提示摘要
來源：測站優先檢視提示區
提示標籤為「建議優先檢視」的測站數：{high_review_count}
目前排序前 3 筆：{top_summary}
此區分數依 Prototype 示範規則計算，不代表正式業務評分標準。

五、涵蓋率與候選站模擬摘要
來源：涵蓋率與候選站模擬區
Prototype 涵蓋半徑：{radius_km} km
候選站名稱：{simulation['candidate_name']}
Before 涵蓋率：{simulation['before_rate']:.1%}
After 涵蓋率：{simulation['after_rate']:.1%}
未涵蓋格點數：{simulation['uncovered_count']}
高風險但未涵蓋格點數：{len(simulation['high_uncovered_points'])}
模擬後新增涵蓋格點數：{simulation['newly_covered_count']}
此模擬僅供人工評估，不代表正式布點建議。

六、分析限制
來源：四個功能區共同限制
1. 目前資料標示為 SIMULATED，僅供 Prototype 展示。
2. 80% 與 P75 皆為 Prototype 示範門檻，不代表正式業務標準。
3. 涵蓋半徑採任務卡的 Prototype 設定，正式定義仍待確認。
4. 本草稿只整理系統已計算結果，不提供正式行政判定。

七、人工覆核欄位
覆核人：
覆核日期：
覆核意見：
是否採納：
後續處理：
"""
