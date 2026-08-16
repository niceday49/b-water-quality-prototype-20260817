from pathlib import Path
import importlib
import pandas as pd
import streamlit as st
import src.logic as logic

logic = importlib.reload(logic)

ROOT=Path(__file__).parent
stations=pd.read_csv(ROOT/'data/demo/stations_demo.csv')
monthly=pd.read_csv(ROOT/'data/demo/station_monthly_demo.csv')
coverage_grid=pd.read_csv(ROOT/'data/demo/coverage_grid_demo.csv')
candidates=pd.read_csv(ROOT/'data/demo/candidate_sites_demo.csv')

st.set_page_config(page_title='水質資料品質概況 Prototype', layout='wide')
st.title('水質資料品質概況｜最小 Web Prototype')
st.info('目前讀取的是 SIMULATED 教學示範資料，不代表正式監測資料。')
st.caption('本頁只做資料品質概況檢視，不做測站好壞或調整建議。')

start_month, end_month = logic.month_range(monthly)

st.subheader('資料概況')
c1,c2,c3=st.columns(3)
c1.metric('測站數',len(stations))
c2.metric('月資料筆數',len(monthly))
c3.metric('月份範圍',f'{start_month} 至 {end_month}')

st.subheader('每個測站的資料完整率')
st.warning('80% 是 Prototype 示範門檻，不代表正式業務標準。')
st.dataframe(
    logic.completeness_table(stations),
    use_container_width=True,
    hide_index=True,
    column_config={
        'station_id': '測站代碼',
        'station_name': '測站名稱',
        'data_completeness_pct': '資料完整率（%）',
        'review_status': '暫時標示',
    },
)

st.subheader('主要數值欄位基本範圍')
st.dataframe(
    logic.numeric_ranges(monthly),
    use_container_width=True,
    hide_index=True,
    column_config={
        'item': '項目',
        'field': '原始欄位',
        'min': '最小值',
        'max': '最大值',
        'range': '基本範圍',
    },
)

rainfall_p75, rainfall_context = logic.rainfall_context_table(monthly)

st.subheader('P75 降雨情境提示區')
st.warning('P75 為 Prototype 示範門檻，不代表正式業務標準。')
st.metric('全域 P75 rainfall', f'{rainfall_p75:.1f} mm')
st.dataframe(
    rainfall_context,
    use_container_width=True,
    hide_index=True,
    column_config={
        'station_id': '測站代碼',
        'month': '月份',
        'rainfall_mm': 'rainfall',
        'rainfall_p75': '全域 P75 rainfall',
        'rainfall_context': '情境標示',
    },
)

st.subheader('測站優先檢視提示區')
st.warning('此為 Prototype 示範規則，不代表正式業務評分標準。')
st.dataframe(
    logic.station_priority_table(stations, monthly),
    use_container_width=True,
    hide_index=True,
    column_config={
        'station_id': '測站代碼',
        'station_name': '測站名稱',
        'total_score': '總分',
        'score_sources': '分數來源',
        'priority_label': '提示標籤',
        'high_rainfall_months': '高降雨情境月份數',
    },
)

st.subheader('涵蓋率與候選站模擬區')
st.info('本區為 Prototype 模擬。此模擬僅供人工評估，不代表正式布點建議。')
st.caption('涵蓋定義採用任務卡 06 的 Prototype 設定：格點距離任一測站在選定半徑內，即視為已涵蓋。')

radius_km = st.slider('Prototype 涵蓋半徑（km）', min_value=1.0, max_value=10.0, value=3.0, step=0.5)
candidate_options = {
    f"{row.candidate_id}｜{row.candidate_name}": row.candidate_id
    for row in candidates.itertuples(index=False)
}
selected_label = st.selectbox('選擇一個候選站', list(candidate_options.keys()))
simulation = logic.coverage_simulation(
    coverage_grid,
    stations,
    candidates,
    candidate_options[selected_label],
    radius_km,
)

c4,c5,c6=st.columns(3)
c4.metric('目前示範區域涵蓋率', f"{simulation['before_rate']:.1%}")
c5.metric('未涵蓋格點數', simulation['uncovered_count'])
c6.metric('高風險但未涵蓋格點', len(simulation['high_uncovered_points']))

st.dataframe(
    pd.DataFrame([{
        'candidate_name': simulation['candidate_name'],
        'before_rate': f"{simulation['before_rate']:.1%}",
        'after_rate': f"{simulation['after_rate']:.1%}",
        'newly_covered_count': simulation['newly_covered_count'],
    }]),
    use_container_width=True,
    hide_index=True,
    column_config={
        'candidate_name': '候選站名稱',
        'before_rate': 'Before 涵蓋率',
        'after_rate': 'After 涵蓋率',
        'newly_covered_count': '模擬後新增涵蓋格點數',
    },
)

st.write('高風險但未涵蓋格點')
st.dataframe(
    simulation['high_uncovered_points'],
    use_container_width=True,
    hide_index=True,
    column_config={
        'point_id': '格點代碼',
        'lat': '緯度',
        'lon': '經度',
        'risk_level_demo': '示範風險等級',
        'coverage_status': '涵蓋狀態',
    },
)

st.subheader('AI 決策報告草稿')
st.info('本報告為 Prototype 草稿，僅供人工覆核與討論，不代表正式行政判定。')
report_priority = logic.station_priority_table(stations, monthly)
report_text = logic.decision_report_draft(
    station_count=len(stations),
    monthly_count=len(monthly),
    start_month=start_month,
    end_month=end_month,
    rainfall_p75=rainfall_p75,
    priority=report_priority,
    simulation=simulation,
    radius_km=radius_km,
)
st.text_area('可供人工覆核的報告草稿', report_text, height=620)
