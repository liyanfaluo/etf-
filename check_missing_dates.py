import pandas as pd
from pathlib import Path
from config import ETF_DATA_DIR

def check_date_range(file_path, start_date, end_date):
    """检查文件是否包含指定日期范围内的数据"""
    try:
        df = pd.read_csv(file_path, encoding='gbk', skiprows=1)
        date_col = None
        for col in ['交易日期', '日期']:
            if col in df.columns:
                date_col = col
                break
        if date_col is None:
            return False
        df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
        df = df.dropna(subset=[date_col])
        
        # 检查是否包含指定日期范围内的任何数据
        date_range = pd.date_range(start=start_date, end=end_date, freq='B')
        return not df[df[date_col].isin(date_range)].empty
    except Exception:
        return False

def main():
    """检查哪些ETF缺少2026-01-31到2026-02-18的数据"""
    print("检查ETF是否包含2026-01-31到2026-02-18的数据...")
    
    start_date = '2026-01-31'
    end_date = '2026-02-18'
    
    missing_files = []
    
    for i, fp in enumerate(Path(ETF_DATA_DIR).glob("*.csv")):
        code = fp.stem
        if '.SH' not in code and '.SZ' not in code:
            continue
        
        if i % 100 == 0:
            print(f"处理第 {i} 个文件: {code}")
        
        has_data = check_date_range(fp, start_date, end_date)
        if not has_data:
            missing_files.append(code)
    
    print(f"\n" + "="*60)
    print(f"📊 检查结果")
    print(f"="*60)
    print(f"检查文件数: {i+1}")
    print(f"缺少数据的文件数: {len(missing_files)}")
    if missing_files:
        print(f"缺少数据的文件示例: {missing_files[:10]}")
    else:
        print(f"✅ 所有文件都包含指定日期范围的数据")
    print(f"="*60)

if __name__ == "__main__":
    main()
