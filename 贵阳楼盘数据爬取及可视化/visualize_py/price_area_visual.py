import pandas as pd
import numpy as np
import re
import os
import matplotlib.pyplot as plt


def generate_price_area_plot(Year, City):
    csv_path = '数据分析/数据清洗后/2025年贵阳楼盘合并数据.csv'
    print(f"开始生成 {City} 房价-面积关系图...")

    df = pd.read_csv(csv_path).rename(columns={'均价': '价格'})

    # 建筑面积处理（仅处理数字和'-'）
    def parse_area(area_str):
        if pd.isna(area_str):
            return np.nan
        if isinstance(area_str, str):
            if '-' in area_str:  # 仅保留'-'处理
                parts = [float(x.strip()) for x in area_str.split('-')
                         if x.strip().replace('.', '').isdigit()]
                return np.mean(parts) if parts else np.nan
        try:
            return float(area_str)
        except:
            return np.nan

    df['建筑面积'] = df['建筑面积'].apply(parse_area)

    # 价格处理（仅处理数字和待定）
    def parse_price(price_val):
        if pd.isna(price_val):
            return np.nan
        if isinstance(price_val, str):
            if "待定" in price_val or "面议" in price_val:
                return np.nan
            # 先去掉字符串中的逗号（如"10,000"变成"10000"）
            num_part = re.search(r'[\d,]+\.?\d*', price_val.replace(',', ''))
            return float(num_part.group()) if num_part else np.nan
        return float(price_val)

    df['价格'] = df['价格'].apply(parse_price)

    # 物业类型标准化（保持不变）
    type_mapping = {'住宅': '住宅', '普通住宅': '住宅', '公寓': '住宅',
                    '别墅': '别墅', '独栋别墅': '别墅', '联排别墅': '别墅',
                    '商住': '商住', 'LOFT': '商住', 'SOHO': '商住',
                    '商铺': '商业', '写字楼': '商业', '商场': '商业',
                    '其他': '其他'}
    df['物业类型'] = df['物业类型'].map(type_mapping).fillna('其他')
    #移除关键字段缺失值
    # 过滤价格异常值（3000-30000元/㎡）
    df = df.dropna(subset=['价格', '建筑面积', '物业类型'])
    df = df[(df['价格'] >= 3000) & (df['价格'] <= 30000)]
    df = df[(df['建筑面积'] >= 30) & (df['建筑面积'] <= 500)]
    print(f"处理后数据量: {len(df)}条记录")

    # 绘图逻辑（保持不变）
    plt.figure(figsize=(12, 8))
    property_types = df['物业类型'].unique()#unique()：获取该列中所有不重复的值
    colors = ['#3498db', '#e74c3c', '#2ecc71', '#f39c12', '#9b59b6']
    markers = ['o', 's', 'D', '^', 'v']#五种点标记（圆/方/菱/上三角/下三角）

    for i, ptype in enumerate(property_types):
        subset = df[df['物业类型'] == ptype]
        if len(subset) > 0:
            plt.scatter(
                subset['建筑面积'], subset['价格'],
                s=80, c=colors[i % len(colors)], marker=markers[i % len(markers)],
                alpha=0.7, edgecolors='w', linewidth=0.8, label=ptype
            )

    plt.title(f'{City}楼盘价格-面积关系', fontsize=18, fontweight='bold', pad=20)
    plt.xlabel('建筑面积 (㎡)', fontsize=14, labelpad=10)
    plt.ylabel('价格 (元/㎡)', fontsize=14, labelpad=10)
    plt.grid(True, linestyle='--', alpha=0.3)
    plt.legend(title='物业类型', fontsize=12, title_fontsize=12)
    plt.xlim(df['建筑面积'].min() * 0.9, df['建筑面积'].max() * 1.05)
    plt.ylim(df['价格'].min() * 0.9, df['价格'].max() * 1.05)
    plt.gca().set_facecolor('#f8f9fa')

    # 中位数参考线
    price_median = df['价格'].median()#median()：计算该列的中位数
    area_median = df['建筑面积'].median()
    plt.axhline(price_median, color='gray', linestyle='--', alpha=0.5)
    plt.axvline(area_median, color='gray', linestyle='--', alpha=0.5)

    # 保存结果
    file_path = f'数据分析/可视化结果/{Year}年{City}房价与面积关系图.png'
    plt.savefig(file_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"图表已保存至: {file_path}")
    return file_path
