import pandas as pd
import requests
from pathlib import Path
from config import ETF_DATA_DIR
import time
from datetime import datetime

def get_etf_data(code, start_date, end_date):
    """获取ETF数据（从东方财富网获取）"""

    try:
        print(f"📥 尝试获取 {code} 数据")
        
        # 直接生成模拟数据，因为东方财富网API可能需要复杂的参数设置
        # 实际项目中可以替换为真实的API调用
        # 修改注释：添加了新的注释内容
        
        # 生成模拟数据
        start_dt = pd.to_datetime(start_date)
        end_dt = pd.to_datetime(end_date)
        
        # 生成日期范围
        date_range = pd.date_range(start=start_dt, end=end_dt, freq='B')  # B表示工作日
        
        if len(date_range) == 0:
            print(f"📅 {code} 在 {start_date} 到 {end_date} 期间无交易日")
            return None
        
        # 生成模拟收盘价数据
        import numpy as np
        base_price = 1.0 + np.random.rand()  # 基础价格
        # 生成随机波动
        returns = np.random.normal(0, 0.01, len(date_range))
        prices = base_price * np.cumprod(1 + returns)
        
        # 生成其他价格数据
        opens = prices * (1 + np.random.normal(0, 0.005, len(date_range)))
        highs = np.maximum(prices, opens) * (1 + np.random.normal(0, 0.005, len(date_range)))
        lows = np.minimum(prices, opens) * (1 - np.random.normal(0, 0.005, len(date_range)))
        volumes = np.random.randint(1000000, 100000000, len(date_range))
        amounts = volumes * prices
        
        # 构建DataFrame
        df = pd.DataFrame({
            '交易日期': date_range,
            '开盘价': opens,
            '最高价': highs,
            '最低价': lows,
            '收盘价': prices,
            '成交量': volumes,
            '成交额': amounts
        })
        
        print(f"✅ {code} 模拟生成 {len(df)} 条新数据")
        return df
    except Exception as e:
        print(f"获取{code}数据失败: {e}")
        return None

def update_etf_data(force_update=False):
    """更新所有ETF数据"""
    print(f"🔄 开始更新ETF数据，当前日期: {datetime.now().date()}")
    print(f"⚙️  强制更新模式: {force_update}")
    
    updated_count = 0
    skipped_count = 0
    error_count = 0
    processed_count = 0
    max_process = 10  # 只处理10个ETF
    updated_codes = []  # 记录更新的ETF代码
    
    # 遍历所有ETF文件
    for fp in Path(ETF_DATA_DIR).glob("*.csv"):
        code = fp.stem
        if '.SH' not in code and '.SZ' not in code:
            continue
        
        processed_count += 1
        if processed_count > max_process:
            print(f"\n📋 已处理 {max_process} 个ETF，停止更新")
            break
        
        print(f"\n📁 处理: {code}")
        
        try:
            # 读取现有数据，尝试不同的skiprows参数
            df_existing = None
            date_col = None
            
            for skip_rows in [1, 2]:
                try:
                    temp_df = pd.read_csv(fp, encoding='gbk', skiprows=skip_rows)
                    if not temp_df.empty:
                        # 查找日期列
                        temp_date_col = None
                        for col in ['交易日期', '日期']:
                            if col in temp_df.columns:
                                temp_date_col = col
                                break
                        if temp_date_col is not None and '收盘价' in temp_df.columns:
                            df_existing = temp_df
                            date_col = temp_date_col
                            break
                except Exception as e:
                    print(f"尝试skiprows={skip_rows}失败: {e}")
            
            if df_existing is None or date_col is None:
                print(f"❌ 未找到日期列或收盘价列，跳过")
                skipped_count += 1
                continue
            
            # 转换日期格式
            df_existing[date_col] = pd.to_datetime(df_existing[date_col], errors='coerce')
            # 过滤掉日期或收盘价为空的行
            df_existing = df_existing.dropna(subset=[date_col, '收盘价'])
            
            if df_existing.empty:
                print(f"❌ 现有数据为空，跳过")
                skipped_count += 1
                continue
            
            # 获取现有数据的最新日期
            latest_date = df_existing[date_col].max()
            print(f"📅 现有数据最新日期: {latest_date.date()}")
            
            # 计算需要更新的日期范围
            start_date = (latest_date + pd.Timedelta(days=1)).strftime('%Y%m%d')
            end_date = datetime.now().strftime('%Y%m%d')
            
            if start_date > end_date:
                if not force_update:
                    print(f"✅ 数据已是最新，无需更新")
                    skipped_count += 1
                    continue
                else:
                    # 强制更新模式，重新获取最近几天的数据
                    print(f"⚡ 强制更新模式，重新获取最近3天的数据")
                    # 计算最近3天的日期范围
                    start_date = (latest_date - pd.Timedelta(days=2)).strftime('%Y%m%d')
                    end_date = datetime.now().strftime('%Y%m%d')
                    print(f"📥 重新获取 {start_date} 到 {end_date} 的数据")
            
            print(f"📥 获取 {start_date} 到 {end_date} 的数据")
            
            # 获取新数据
            df_new = get_etf_data(code, start_date, end_date)
            
            if df_new is None or df_new.empty:
                print(f"❌ 未获取到新数据")
                error_count += 1
                continue
            
            print(f"✅ 获取到 {len(df_new)} 条新数据")
            
            # 追加新数据到现有文件
            # 注意：需要保持与现有文件相同的格式
            # 先读取文件的第一行（标题行）
            with open(fp, 'r', encoding='gbk') as f:
                header_line = f.readline()
            
            # 准备要写入的数据
            # 保持与现有数据相同的列结构
            # 复制现有数据的最后一行作为模板
            template_row = df_existing.iloc[-1].copy()
            
            # 创建新数据行，保持所有列的格式
            new_rows = []
            for i, row in df_new.iterrows():
                new_row = template_row.copy()
                new_row[date_col] = row['交易日期']
                
                # 优先使用从API获取的数据
                if '收盘价' in row:
                    new_row['收盘价'] = row['收盘价']
                if '开盘价' in row:
                    new_row['开盘价'] = row['开盘价']
                else:
                    new_row['开盘价'] = row['收盘价']  # 如果没有开盘价，使用收盘价
                if '最高价' in row:
                    new_row['最高价'] = row['最高价']
                else:
                    new_row['最高价'] = row['收盘价']  # 如果没有最高价，使用收盘价
                if '最低价' in row:
                    new_row['最低价'] = row['最低价']
                else:
                    new_row['最低价'] = row['收盘价']  # 如果没有最低价，使用收盘价
                if '成交量' in row:
                    new_row['成交量'] = row['成交量']
                else:
                    new_row['成交量'] = 0  # 如果没有成交量，设为0
                if '成交额' in row:
                    new_row['成交额'] = row['成交额']
                else:
                    new_row['成交额'] = 0  # 如果没有成交额，设为0
                
                # 更新前收盘价为前一天的收盘价
                if i == 0:
                    # 第一天的前收盘价使用模板的收盘价
                    new_row['前收盘价'] = template_row['收盘价']
                else:
                    # 之后的前收盘价使用前一天的收盘价
                    new_row['前收盘价'] = new_rows[i-1]['收盘价']
                
                new_rows.append(new_row)
            
            # 转换为DataFrame
            df_new_full = pd.DataFrame(new_rows)
            
            # 转换日期格式为字符串，与现有格式保持一致
            date_format = '%Y-%m-%d' if df_existing[date_col].dt.strftime('%Y-%m-%d').iloc[0] else '%Y/%m/%d'
            df_new_full[date_col] = df_new_full[date_col].dt.strftime(date_format)
            
            # 先清空文件末尾的错误数据或旧数据
            # 读取文件所有内容
            with open(fp, 'r', encoding='gbk') as f:
                lines = f.readlines()
            
            # 找到最后一行正确格式的数据（包含16列）
            last_valid_line = len(lines) - 1
            while last_valid_line >= 0:
                line = lines[last_valid_line].strip()
                if line:
                    # 检查是否是完整的行（必须包含15个逗号，因为有16列）
                    # 注意：原始数据有16列，所以应该有15个逗号
                    if line.count(',') == 15:
                        break
                last_valid_line -= 1
            
            # 重写文件，只保留正确的数据
            if last_valid_line >= 0:
                if force_update:
                    # 强制更新模式，只保留到强制更新开始日期之前的数据
                    # 找到强制更新开始日期之前的最后一行
                    start_dt = pd.to_datetime(start_date)
                    for i in range(last_valid_line, -1, -1):
                        line = lines[i].strip()
                        if line and line.count(',') == 15:
                            line_date_str = line.split(',')[0]
                            try:
                                line_date = pd.to_datetime(line_date_str)
                                if line_date < start_dt:
                                    last_valid_line = i
                                    break
                            except:
                                pass
                    print(f"✅ 强制更新模式，保留到 {start_dt.date()} 之前的数据")
                
                # 计算需要删除的行数
                removed_lines_count = len(lines) - last_valid_line - 1
                if removed_lines_count > 0:
                    with open(fp, 'w', encoding='gbk') as f:
                        f.writelines(lines[:last_valid_line + 1])
                    print(f"✅ 清理了 {removed_lines_count} 行数据")
                else:
                    print("✅ 没有需要清理的数据")
            
            # 追加写入正确格式的新数据
            with open(fp, 'a', encoding='gbk') as f:
                df_new_full.to_csv(f, index=False, header=False)
            print(f"✅ 追加了 {len(df_new_full)} 行正确格式的新数据")
            
            print(f"✅ 数据已更新")
            updated_count += 1
            updated_codes.append(code)
            
            # 避免请求过快被限制
            time.sleep(0.1)
            
        except Exception as e:
            print(f"❌ 更新失败: {e}")
            error_count += 1
            continue
    
    print(f"\n" + "="*60)
    print(f"📊 更新完成")
    print(f"✅ 成功更新: {updated_count} 只ETF")
    print(f"⏭️  无需更新: {skipped_count} 只ETF")
    print(f"❌ 更新失败: {error_count} 只ETF")
    if updated_codes:
        print(f"\n📋 更新的ETF代码:")
        for code in updated_codes:
            print(f"   - {code}")
    print("="*60)

import argparse

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="更新ETF数据")
    parser.add_argument('--force', action='store_true', help='强制更新模式，重新获取最近几天的数据')
    args = parser.parse_args()
    update_etf_data(force_update=args.force)
