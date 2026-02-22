# config.py
from pathlib import Path

# =====================
# 路径配置
# =====================
DATA_DIR = Path(r"D:\Quant2026\data")
PERIOD_OFFSET_PATH = DATA_DIR / "period_offset.csv"
ETF_DATA_DIR = DATA_DIR / "stock-etf-trading-data"

# 输出目录（自动创建）
RESULT_DIR = Path(__file__).parent / "result"
RESULT_DIR.mkdir(exist_ok=True, parents=True)

OUTPUT_WEEKLY = RESULT_DIR / "weekly_decision.csv"
OUTPUT_DAILY_HOLDING = RESULT_DIR / "daily_holding.csv"
OUTPUT_PERFORMANCE = RESULT_DIR / "strategy_performance.csv"
OUTPUT_SUMMARY = RESULT_DIR / "strategy_summary.csv"

# =====================
# 策略参数
# =====================
MOMENTUM_DAYS = 20        # 动量窗口
TOP_N = 3                 # 选前N只
SIGNAL_COLUMN = 'W_0'     # 信号列名
INITIAL_CAPITAL = 1_000_000  # 初始资金
