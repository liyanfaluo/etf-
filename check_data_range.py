import pandas as pd
from pathlib import Path
from config import ETF_DATA_DIR

def check_file_range(file_path):
    """检查单个文件的数据范围"""
    try:
        df = pd.read_csv(file_path, encoding='gbk', skiprows=1)
        date_col = None
        for col in ['交易日期', '日期']:
            if col in df.columns:
                date_col = col
                break
        if date_col is None:
            return None, None
        df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
        df = df.dropna(subset=[date_col])
        if df.empty:
            return None, None
        return df[date_col].min().date(), df[date_col].max().date()
    except Exception:
        return None, None

def main():
    """检查所有文件的数据范围"""
    print("检查所有ETF文件的数据范围...")
    
    min_dates = []
    max_dates = []
    problematic_files = []
    
    for i, fp in enumerate(Path(ETF_DATA_DIR).glob("*.csv")):
        code = fp.stem
        if '.SH' not in code and '.SZ' not in code:
            continue
        
        if i % 100 == 0:
            print(f"处理第 {i} 个文件: {code}")
        
        min_date, max_date = check_file_range(fp)
        if min_date and max_date:
            min_dates.append(min_date)
            max_dates.append(max_date)
        else:
            problematic_files.append(code)
    
    print(f"\n" + "="*60)
    print(f"📊 数据范围检查结果")
    print(f"="*60)
    print(f"检查文件数: {len(min_dates)}")
    print(f"问题文件数: {len(problematic_files)}")
    if min_dates:
        print(f"整体最小日期: {min(min_dates)}")
        print(f"整体最大日期: {max(max_dates)}")
        print(f"最新日期出现次数: {max_dates.count(max(max_dates))}")
    if problematic_files:
        print(f"问题文件示例: {problematic_files[:5]}")
    print(f"="*60)

if __name__ == "__main__":
    main()
