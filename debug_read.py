import pandas as pd

def debug_read(file_path):
    """详细调试文件读取过程"""
    print(f"\n调试文件: {file_path}")
    
    # 1. 读取文件
    print("1. 读取文件...")
    try:
        df = pd.read_csv(file_path, encoding='gbk', skiprows=1)
        print(f"   读取成功，行数: {len(df)}")
        print(f"   列名: {list(df.columns)}")
    except Exception as e:
        print(f"   读取失败: {e}")
        return
    
    # 2. 检查日期列
    print("\n2. 检查日期列...")
    date_col = None
    for col in ['交易日期', '日期']:
        if col in df.columns:
            date_col = col
            print(f"   找到日期列: {col}")
            break
    if date_col is None:
        print("   未找到日期列")
        return
    
    # 3. 检查收盘价列
    print("\n3. 检查收盘价列...")
    if '收盘价' not in df.columns:
        print("   未找到收盘价列")
        return
    print("   找到收盘价列")
    
    # 4. 转换日期格式
    print("\n4. 转换日期格式...")
    try:
        df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
        print(f"   转换后非空日期数: {df[date_col].notna().sum()}")
        print(f"   转换后空日期数: {df[date_col].isna().sum()}")
    except Exception as e:
        print(f"   转换失败: {e}")
        return
    
    # 5. 查看日期范围
    print("\n5. 查看日期范围...")
    df_valid = df.dropna(subset=[date_col, '收盘价'])
    print(f"   有效数据行数: {len(df_valid)}")
    if not df_valid.empty:
        print(f"   最小日期: {df_valid[date_col].min().date()}")
        print(f"   最大日期: {df_valid[date_col].max().date()}")
    
    # 6. 查看最近几行数据
    print("\n6. 查看最近10行数据...")
    print(df_valid.tail(10))
    
    # 7. 检查目标日期范围
    print("\n7. 检查目标日期范围 (2026-01-31 到 2026-02-18)...")
    target_start = pd.Timestamp('2026-01-31')
    target_end = pd.Timestamp('2026-02-18')
    target_data = df_valid[(df_valid[date_col] >= target_start) & (df_valid[date_col] <= target_end)]
    print(f"   目标日期范围内数据行数: {len(target_data)}")
    if not target_data.empty:
        print("   目标日期范围内的数据:")
        print(target_data)
    else:
        print("   目标日期范围内无数据")
        # 检查是否有接近的日期
        print("   检查接近目标日期的记录:")
        near_data = df_valid[df_valid[date_col] >= pd.Timestamp('2026-01-20')]
        print(near_data)

if __name__ == "__main__":
    file_path = "D:\\Quant2026\\data\\stock-etf-trading-data\\510050.SH.csv"
    debug_read(file_path)
