# data_center.py
import pandas as pd
from pathlib import Path
from config import ETF_DATA_DIR


def read_etf_close(file_path):
    """读取单个ETF收盘价"""
    try:
        # 尝试不同的skiprows参数，处理不同格式的文件
        for skip_rows in [1, 2]:
            df = pd.read_csv(file_path, encoding='gbk', skiprows=skip_rows)
            if not df.empty:
                date_col = None
                for col in ['交易日期', '日期']:
                    if col in df.columns:
                        date_col = col
                        break
                if date_col is not None and '收盘价' in df.columns:
                    df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
                    df = df.dropna(subset=[date_col, '收盘价'])
                    if not df.empty:
                        return df.set_index(date_col)['收盘价']
        # 如果所有尝试都失败，返回None
        return None
    except Exception:
        return None


def load_price_data():
    """加载所有ETF收盘价，返回 price_df (index: date, columns: code)"""
    all_prices = {}
    for fp in Path(ETF_DATA_DIR).glob("*.csv"):
        code = fp.stem
        if '.SH' in code or '.SZ' in code:
            ps = read_etf_close(fp)
            if ps is not None and not ps.empty:
                all_prices[code] = ps

    price_df = pd.DataFrame(all_prices).sort_index()

    # 前向填充处理缺失（模拟停牌时价格不变）
    price_df = price_df.ffill()

    # 可选：标记涨跌停或停牌（此处暂不实现，因ETF极少涨跌停）
    # 你可在此扩展：添加 is_limit_up, is_suspended 等列

    print(f"✅ 加载 {price_df.shape[1]} 只ETF，时间范围: {price_df.index.min().date()} ～ {price_df.index.max().date()}")
    print(f"📊 数据缺失率（填充后）: {(price_df.isna().sum().sum() / price_df.size):.4%}")

    return price_df