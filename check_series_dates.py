import pandas as pd
from pathlib import Path
from config import ETF_DATA_DIR

def read_etf_close(file_path):
    """读取单个ETF收盘价"""
    try:
        df = pd.read_csv(file_path, encoding='gbk', skiprows=1)
        if df.empty:
            return None
        date_col = None
        for col in ['交易日期', '日期']:
            if col in df.columns:
                date_col = col
                break
        if date_col is None or '收盘价' not in df.columns:
            return None
        df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
        df = df.dropna(subset=[date_col, '收盘价'])
        return df.set_index(date_col)['收盘价']
    except Exception as e:
        print(f"读取{file_path}失败: {e}")
        return None

def main():
    """检查每个文件的read_etf_close结果"""
    print("检查每个文件的read_etf_close结果...")
    
    target_start = pd.Timestamp('2026-01-31')
    target_end = pd.Timestamp('2026-02-18')
    
    missing_dates_files = []
    
    for i, fp in enumerate(Path(ETF_DATA_DIR).glob("*.csv")):
        code = fp.stem
        if '.SH' not in code and '.SZ' not in code:
            continue
        
        if i % 100 == 0:
            print(f"处理第 {i} 个文件: {code}")
        
        series = read_etf_close(fp)
        if series is not None:
            # 检查是否包含目标日期范围内的任何日期
            has_target_dates = not series[(series.index >= target_start) & (series.index <= target_end)].empty
            if not has_target_dates:
                missing_dates_files.append(code)
                print(f"⚠️  {code} 缺少目标日期范围内的数据")
    
    print(f"\n" + "="*60)
    print(f"📊 检查结果")
    print(f"="*60)
    print(f"检查文件数: {i+1}")
    print(f"缺少目标日期数据的文件数: {len(missing_dates_files)}")
    if missing_dates_files:
        print(f"缺少数据的文件示例: {missing_dates_files[:10]}")
    else:
        print(f"✅ 所有文件的Series都包含目标日期范围的数据")
    print(f"="*60)

if __name__ == "__main__":
    main()
