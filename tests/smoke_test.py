from pathlib import Path
import sys
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.logic import completeness_table, coverage_simulation, decision_report_draft, month_range, numeric_ranges, p75, anomaly_rate, rainfall_context_table, rule_score, station_priority_table

root=Path(__file__).resolve().parents[1]
stations=pd.read_csv(root/'data/demo/stations_demo.csv')
monthly=pd.read_csv(root/'data/demo/station_monthly_demo.csv')
coverage_grid=pd.read_csv(root/'data/demo/coverage_grid_demo.csv')
candidates=pd.read_csv(root/'data/demo/candidate_sites_demo.csv')
assert len(stations)==18
assert len(monthly)==216
assert month_range(monthly)==('2025-01','2025-12')
completeness=completeness_table(stations)
assert len(completeness)==18
assert completeness['data_completeness_pct'].between(0,100).all()
assert (
    completeness.loc[completeness['data_completeness_pct'] < 80, 'review_status']
    == '需人工確認'
).all()
ranges=numeric_ranges(monthly)
assert set(ranges['field'])=={'bod_mg_l','ss_mg_l','rainfall_mm'}
assert (ranges['max'] >= ranges['min']).all()
assert p75(monthly['rainfall_mm']) > 0
rainfall_p75, rainfall_context=rainfall_context_table(monthly)
assert rainfall_p75 > 0
assert len(rainfall_context)==216
assert (
    rainfall_context.loc[
        pd.to_numeric(rainfall_context['rainfall_mm'], errors='coerce') >= rainfall_p75,
        'rainfall_context'
    ] == '高降雨情境，需人工確認'
).all()
assert (
    rainfall_context.loc[
        pd.to_numeric(rainfall_context['rainfall_mm'], errors='coerce') < rainfall_p75,
        'rainfall_context'
    ] == '一般降雨情境'
).all()
priority=station_priority_table(stations, monthly)
assert len(priority)==18
assert priority['total_score'].between(0,6).all()
assert priority['total_score'].is_monotonic_decreasing
assert priority['score_sources'].str.contains('周邊來源數').all()
assert priority['score_sources'].str.contains('示範標記次數').all()
assert priority['score_sources'].str.contains('資料完整率').all()
assert priority['score_sources'].str.contains('高降雨情境').all()
simulation=coverage_simulation(coverage_grid, stations, candidates, 'C01', 3.0)
assert 0 <= simulation['before_rate'] <= 1
assert 0 <= simulation['after_rate'] <= 1
assert simulation['after_rate'] >= simulation['before_rate']
assert simulation['uncovered_count'] >= 0
assert simulation['newly_covered_count'] >= 0
assert set(simulation['high_uncovered_points']['risk_level_demo'].unique()).issubset({'高'})
report=decision_report_draft(
    station_count=len(stations),
    monthly_count=len(monthly),
    start_month='2025-01',
    end_month='2025-12',
    rainfall_p75=rainfall_p75,
    priority=priority,
    simulation=simulation,
    radius_km=3.0,
)
assert '來源：資料品質儀表板' in report
assert '來源：P75 降雨情境提示區' in report
assert '來源：測站優先檢視提示區' in report
assert '來源：涵蓋率與候選站模擬區' in report
assert '分析限制' in report
assert '覆核人' in report
assert '覆核日期' in report
assert '覆核意見' in report
assert '是否採納' in report
assert '後續處理' in report
rates=anomaly_rate(monthly)
assert len(rates)==18
score=rule_score(stations,monthly)
assert score['priority_score_demo'].between(0,100).all()
print('B隊 smoke test PASS')
