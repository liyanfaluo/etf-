# select_stock.py
import pandas as pd
import numpy as np
from config import MOMENTUM_DAYS, TOP_N


def get_weekly_rebalance_dates(price_df, timing_map):
    """找出每周最后一个交易日，且在信号范围内"""
    weekly_last = []
    current_week = None
    prev_date = None
    for date in price_df.index:
        iso = date.isocalendar()
        wk = (iso[0], iso[1])
        if wk != current_week:
            if prev_date is not None:
                weekly_last.append(prev_date)
            current_week = wk
        prev_date = date
    if prev_date is not None:
        weekly_last.append(prev_date)

    rebalance_dates = [d for d in weekly_last if d in timing_map]
    return rebalance_dates


def generate_weekly_decisions(price_df, timing_map):
    """生成周度调仓决策，过滤上市不足 MOMENTUM_DAYS 的ETF"""
    rebalance_dates = get_weekly_rebalance_dates(price_df, timing_map)
    print(f"📅 共 {len(rebalance_dates)} 个调仓日")

    # 计算每只ETF上市日期
    etf_first_day = {}
    for code in price_df.columns:
        first_valid = price_df[code].first_valid_index()
        etf_first_day[code] = first_valid if pd.notna(first_valid) else pd.Timestamp('1900-01-01')

    # 创建日期到索引的映射字典，提高查找效率
    date_to_idx = {date: idx for idx, date in enumerate(price_df.index)}
    weekly_records = []

    for date in rebalance_dates:
        signal_val = timing_map[date]
        if signal_val <= 0:
            selected_etfs = []
        else:
            current_idx = date_to_idx.get(date)
            if current_idx is None:
                selected_etfs = []
            else:
                eligible_etfs = []
                for code in price_df.columns:
                    first_day = etf_first_day[code]
                    if pd.isna(first_day):
                        continue
                    first_idx = date_to_idx.get(first_day)
                    if first_idx is not None and current_idx - first_idx >= MOMENTUM_DAYS:
                        eligible_etfs.append(code)

                if not eligible_etfs:
                    selected_etfs = []
                else:
                    prices_upto = price_df.loc[:date, eligible_etfs]
                    if len(prices_upto) >= MOMENTUM_DAYS + 1:
                        returns = prices_upto.iloc[-1] / prices_upto.iloc[-(MOMENTUM_DAYS + 1)] - 1
                        returns = returns.replace([np.inf, -np.inf], pd.NA).dropna()
                        if len(returns) > 0:
                            selected_etfs = returns.nlargest(TOP_N).index.tolist()
                        else:
                            selected_etfs = []
                    else:
                        selected_etfs = []

        weekly_records.append({
            '调仓日': date,
            'W_0信号': int(signal_val),
            '持仓ETF': ','.join(selected_etfs) if selected_etfs else '空仓'
        })

    weekly_df = pd.DataFrame(weekly_records)
    return weekly_df