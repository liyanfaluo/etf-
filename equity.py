# equity.py
import pandas as pd
import numpy as np
from pathlib import Path
from config import (
    PERIOD_OFFSET_PATH, OUTPUT_WEEKLY, OUTPUT_DAILY_HOLDING,
    OUTPUT_PERFORMANCE, OUTPUT_SUMMARY, SIGNAL_COLUMN, INITIAL_CAPITAL
)
from data_center import load_price_data
from select_stock import generate_weekly_decisions

def load_timing_signal():
    """加载 period_offset.csv 中的择时信号"""
    try:
        po_df = pd.read_csv(PERIOD_OFFSET_PATH, encoding='gbk', skiprows=1, sep=',')
    except Exception:
        po_df = pd.read_csv(PERIOD_OFFSET_PATH, encoding='utf-8', skiprows=1, sep=',')

    if '交易日期' not in po_df.columns:
        raise KeyError(f"列 '交易日期' 未找到！实际列: {list(po_df.columns[:5])}")

    po_df['交易日期'] = pd.to_datetime(po_df['交易日期'], errors='coerce')
    po_df = po_df.dropna(subset=['交易日期']).set_index('交易日期').sort_index()

    if SIGNAL_COLUMN not in po_df.columns:
        raise ValueError(f"信号列 '{SIGNAL_COLUMN}' 不存在！")

    po_df['timing_signal'] = (po_df[SIGNAL_COLUMN] > 0).astype(int)
    timing_map = po_df['timing_signal'].to_dict()
    print(f"✅ 加载 {len(timing_map)} 天信号")
    return timing_map

def generate_daily_holdings(weekly_df, price_df):
    """根据周度决策生成每日持仓"""
    daily_holdings = []
    for i, row in weekly_df.iterrows():
        start = row['调仓日']
        if i + 1 < len(weekly_df):
            end = weekly_df.iloc[i + 1]['调仓日'] - pd.Timedelta(days=1)
        else:
            end = price_df.index.max()

        mask = (price_df.index >= start) & (price_df.index <= end)
        trade_days = price_df.index[mask]

        for d in trade_days:
            daily_holdings.append({'日期': d, '持仓ETF': row['持仓ETF']})

    daily_holding_df = pd.DataFrame(daily_holdings).drop_duplicates(subset=['日期']).set_index('日期').sort_index()
    return daily_holding_df

def run_backtest():
    print("🔄 开始回测...")
    # 1. 加载数据
    timing_map = load_timing_signal()
    price_df = load_price_data()

    # 2. 生成周度决策
    weekly_df = generate_weekly_decisions(price_df, timing_map)
    weekly_df.to_csv(OUTPUT_WEEKLY, encoding='gbk', index=False)
    print(f"✅ 周度决策已保存至: {OUTPUT_WEEKLY}")

    # 3. 生成每日持仓
    daily_holding_df = generate_daily_holdings(weekly_df, price_df)
    daily_holding_df.to_csv(OUTPUT_DAILY_HOLDING, encoding='gbk')
    print(f"✅ 每日持仓已保存至: {OUTPUT_DAILY_HOLDING}")

    # 4. 计算净值
    net_value = INITIAL_CAPITAL
    nav_series = []
    start_date = daily_holding_df.index.min()
    end_date = price_df.index.max()
    dates_all = price_df.index[(price_df.index >= start_date) & (price_df.index <= end_date)]

    for date in dates_all:
        holding_str = daily_holding_df.loc[date, '持仓ETF'] if date in daily_holding_df.index else '空仓'
        holding_str = '空仓' if pd.isna(holding_str) else holding_str

        if holding_str == '空仓':
            daily_return = 0.0
        else:
            etfs = holding_str.split(',')
            try:
                today_price = price_df.loc[date, etfs]
                prev_idx = price_df.index.get_loc(date) - 1
                if prev_idx < 0:
                    daily_return = 0.0
                else:
                    prev_date = price_df.index[prev_idx]
                    prev_price = price_df.loc[prev_date, etfs]
                    returns = (today_price / prev_price - 1)
                    weights = np.ones(len(etfs)) / len(etfs)
                    daily_return = np.dot(weights, returns)
            except Exception:
                daily_return = 0.0

        net_value *= (1 + daily_return)
        nav_series.append({
            '日期': date,
            '净值': net_value,
            '日收益率': daily_return,
            '累计收益率': net_value / INITIAL_CAPITAL - 1,
            '持仓ETF': holding_str
        })

    perf_df = pd.DataFrame(nav_series)
    perf_df.to_csv(OUTPUT_PERFORMANCE, encoding='gbk', index=False)

    # 5. 打印摘要
    total_return = perf_df['累计收益率'].iloc[-1]
    annualized_return = (1 + total_return) ** (252 / len(perf_df)) - 1
    print("\n" + "=" * 50)
    print("📊 策略绩效摘要")
    print("=" * 50)
    print(f"回测区间: {perf_df['日期'].min().date()} ～ {perf_df['日期'].max().date()}")
    print(f"初始资金: {INITIAL_CAPITAL:,.0f}")
    print(f"最终净值: {perf_df['净值'].iloc[-1]:,.2f}")
    print(f"总收益率: {total_return:.2%}")
    print(f"年化收益率: {annualized_return:.2%}")
    print(f"交易日数: {len(perf_df)}")
    print("=" * 50)
    print(f"📄 绩效详情已保存至: {OUTPUT_PERFORMANCE}")

    # 6. 生成评价报告
    generate_summary_report(perf_df)

def generate_summary_report(perf_df):
    returns = perf_df['日收益率'].values
    net_values = perf_df['净值'].values
    dates = pd.to_datetime(perf_df['日期'])

    cumulative_nav = net_values[-1] / INITIAL_CAPITAL
    total_days = len(returns)
    annualized_return_pct = ((cumulative_nav) ** (252 / total_days) - 1) * 100

    def calculate_max_drawdown(net_values, dates):
        peak = net_values[0]
        max_dd = 0
        dd_start = dd_end = dates[0]
        current_dd_start = dates[0]
        in_dd = False
        for i in range(len(net_values)):
            nv = net_values[i]
            dt = dates[i]
            if nv > peak:
                peak = nv
                if in_dd:
                    dd_end = dt
                    in_dd = False
            else:
                dd = (nv - peak) / peak
                if dd < max_dd:
                    max_dd = dd
                    dd_end = dt
                    if not in_dd:
                        current_dd_start = dates[i-1] if i > 0 else dt
                        in_dd = True
                    dd_start = current_dd_start
        return max_dd, dd_start, dd_end

    max_dd, dd_start, dd_end = calculate_max_drawdown(net_values, dates)
    max_dd_pct = max_dd * 100
    calmar_ratio = annualized_return_pct / (-max_dd_pct) if max_dd_pct != 0 else float('inf')

    min_idx = int(np.argmin(net_values))
    recovery_return = 0
    recovery_time = 0
    recovered = False
    for i in range(min_idx + 1, len(net_values)):
        if net_values[i] >= net_values[min_idx]:
            recovery_return = (net_values[i] / net_values[min_idx] - 1) * 100
            recovery_time = i - min_idx
            recovered = True
            break
    if not recovered:
        recovery_return = (net_values[-1] / net_values[min_idx] - 1) * 100
        recovery_time = len(net_values) - min_idx

    profitable = returns > 0
    loss = returns < 0
    n_profit = np.sum(profitable)
    n_loss = np.sum(loss)
    n_total = len(returns)
    win_rate_with_zero = n_profit / n_total * 100
    win_rate_no_zero = n_profit / (n_profit + n_loss) * 100 if (n_profit + n_loss) > 0 else 0
    avg_return_pct = np.mean(returns) * 100
    avg_profit = np.mean(returns[profitable]) if n_profit > 0 else 0
    avg_loss = np.mean(returns[loss]) if n_loss > 0 else 0
    profit_loss_ratio = avg_profit / (-avg_loss) if avg_loss != 0 else float('inf')
    max_profit_pct = np.max(returns) * 100
    max_loss_pct = np.min(returns) * 100

    def max_consecutive(arr):
        max_count = count = 0
        for val in arr:
            if val:
                count += 1
                max_count = max(max_count, count)
            else:
                count = 0
        return max_count

    max_consec_profit = max_consecutive(profitable)
    max_consec_loss = max_consecutive(loss)
    std_return_pct = np.std(returns) * 100

    summary_data = [
        [",0"],
        ["累积净值", f"{cumulative_nav:.2f}"],
        ["年化收益", f"{annualized_return_pct:.2f}%"],
        ["最大回撤", f"{max_dd_pct:.2f}%"],
        ["最大回撤开始时间", str(dd_start)],
        ["最大回撤结束时间", str(dd_end)],
        ["年化收益/回撤比", f"{calmar_ratio:.2f}"],
        ["修复涨幅（均/最大）", f"{recovery_return:.2f}% / {recovery_return:.2f}%"],
        ["修复时间（均/最大）", f"{recovery_time:.1f} / {recovery_time:.1f}"],
        ["盈利周期数", f"{n_profit:.0f}"],
        ["亏损周期数", f"{n_loss:.0f}"],
        ["胜率（含0/去0）", f"{win_rate_with_zero:.2f}% / {win_rate_no_zero:.2f}%"],
        ["每周期平均收益", f"{avg_return_pct:.2f}%"],
        ["盈亏收益比", f"{profit_loss_ratio:.2f}"],
        ["单周期最大盈利", f"{max_profit_pct:.2f}%"],
        ["单周期大亏损", f"{max_loss_pct:.2f}%"],
        ["最大连续盈利周期数", f"{max_consec_profit:.0f}"],
        ["最大连续亏损周期数", f"{max_consec_loss:.0f}"],
        ["收益率标准差", f"{std_return_pct:.2f}%"]
    ]

    print("\n" + "="*50)
    print("📈 策略评价报告（控制台预览）")
    print("="*50)
    for item in summary_data:
        if len(item) == 2:
            print(f"{item[0]}: {item[1]}")
        else:
            print(item[0])
    print("="*50)

    summary_df = pd.DataFrame(summary_data)
    summary_df.to_csv(OUTPUT_SUMMARY, header=False, index=False, encoding='gbk')
    print(f"✅ 标准化策略评价报告已保存至: {OUTPUT_SUMMARY}")

if __name__ == "__main__":
    run_backtest()