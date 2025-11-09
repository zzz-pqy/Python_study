import pandas as pd
import numpy as np
import re
import matplotlib.pyplot as plt
import seaborn as sns
from collections import Counter
import traceback
import os
from pathlib import Path
# 机器学习相关库
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.ensemble import RandomForestRegressor


def price_senlin(Year,City):
    def load_and_filter_data(csv_path, city_name):
        """加载数据并过滤标签为空的记录"""
        # 读取数据
        df = pd.read_csv(csv_path).rename(columns={'均价': '价格'})
        print(f"初始记录数: {len(df)}")

        # 直接过滤标签1为空或空字符串的记录
        filtered_df = df[df['标签1'].notna() & (df['标签1'] != '')&(df['标签1']!='空')].copy()
        print(f"过滤标签1为空记录后: {len(filtered_df)}")

        return filtered_df


    def process_structural_features(df):
        """处理建筑面积和户型特征"""

        # 建筑面积处理（仅处理数字和'-'）
        def parse_area(area_str):
            if pd.isna(area_str):
                return np.nan
            parts = []
            if isinstance(area_str, str):
                for x in area_str.split('-'):
                    try:
                        parts.append(float(x.strip()))
                    except ValueError:
                        continue  # 跳过非数字的部分
            return np.mean(parts) if parts else np.nan


        df['建筑面积'] = df['建筑面积'].apply(parse_area)


        # 处理户型
        def extract_room_info(room_str):
            if pd.isna(room_str):
                return np.nan, np.nan

            # 只提取"室"的数量
            room_match = re.search(r'(\d+)室', str(room_str))
            room_count = int(room_match.group(1)) if room_match else np.nan

            return room_count

        room_info = df['户型'].apply(extract_room_info)
        df['室数量'] = room_info

        return df



    def process_pricing_features(df):
        """处理价格和物业类型特征"""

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

        # 物业类型标准化
        type_mapping = {
            '住宅': '住宅', '普通住宅': '住宅', '公寓': '住宅',
            '别墅': '别墅', '独栋别墅': '别墅', '联排别墅': '别墅',
            '商住': '商住', 'LOFT': '商住', 'SOHO': '商住',
            '商铺': '商业', '写字楼': '商业', '商场': '商业',
            '其他': '其他'
        }
        df['物业类型'] = df['物业类型'].map(type_mapping).fillna('其他')

        # 关键列内存优化
        df['区域'] = df['区域'].astype('category')
        df['物业类型'] = df['物业类型'].astype('category')

        return df


    def process_and_filter_tags(df, min_frequency=5):
        """处理标签并过滤低频标签"""
        tag_cols = ['标签1', '标签2', '标签3', '标签4']

        # 合并标签
        df['标签'] = df[tag_cols].apply(
            lambda x: ','.join(tag for tag in x if pd.notna(tag) and tag != ''and tag !='空'),
            axis=1
        )

        # 分析标签频率
        tag_counter = Counter()
        for tags in df['标签'].str.split(','):
            if isinstance(tags, list):
                for tag in tags:
                    clean_tag = tag.strip()
                    if clean_tag:
                        tag_counter[clean_tag] += 1

        # 只保留高频标签（出现次数>min_frequency）
        valid_tags = [tag for tag, count in tag_counter.items() if count >= min_frequency]
        print(f"过滤后高频标签数量: {len(valid_tags)}")

        # 创建标签特征列
        for tag in valid_tags:
            col_name = f'标签_{tag[:10]}'
            df[col_name] = df['标签'].str.contains(tag).astype(np.int8)

        return df, valid_tags


    def analyze_price_distribution(df, city_name, output_dir):
        """分析并可视化价格分布"""
        plt.figure(figsize=(10, 6))
        sns.histplot(df['价格'], kde=True, bins=30, color='steelblue')#绘制直方图
        plt.title(f'{city_name}楼盘价格分布', fontsize=16)
        plt.xlabel('价格 (元/㎡)', fontsize=12)
        plt.ylabel('楼盘数量', fontsize=12)
        plt.grid(axis='y', linestyle='--', alpha=0.7)

        price_dist_path = os.path.join(output_dir, f'{city_name}_价格分布.png')
        plt.savefig(price_dist_path, dpi=300, bbox_inches='tight')
        plt.close()
        print(f"价格分布图已保存: {price_dist_path}")
        return price_dist_path


    def perform_feature_engineering(df, city_name, output_dir):
        """执行特征工程和特征重要性分析"""
        # 准备特征集
        ml_features = df[['建筑面积', '室数量']].copy()

        # 添加物业类型特征
        #新列名前缀（如"类型_公寓"）
        ml_features = pd.concat([
            ml_features,
            pd.get_dummies(df['物业类型'], prefix='类型', drop_first=True)
        ], axis=1)#`axis=1`表示沿着列方向进行合并（即水平合并）
        # 添加标签特征
        tag_cols = [col for col in df.columns if col.startswith('标签_')]
        ml_features = pd.concat([ml_features, df[tag_cols]], axis=1)

        # 添加区域特征
        region_avg_price = df.groupby('区域')['价格'].mean().to_dict()
        ml_features['区域均价'] = df['区域'].map(region_avg_price)

        # 处理缺失值 strategy='median': 使用中位数填充（对异常值稳健）
        imputer = SimpleImputer(strategy='median')
        num_cols = ['建筑面积', '室数量', '区域均价']
        ml_features[num_cols] = imputer.fit_transform(ml_features[num_cols])

        # 标准化数值特征
        #将数据转换为均值为0、标准差为1的标准正态分布
        scaler = StandardScaler()
        ml_features[num_cols] = scaler.fit_transform(ml_features[num_cols])

        # 特征重要性分析
        X = ml_features
        y = df['价格']
        valid_idx = y.notna() & ~X.isna().any(axis=1)#any(axis=1) 按行检查是否有任何缺失值
        X = X[valid_idx]
        y = y[valid_idx]

        rf = RandomForestRegressor(n_estimators=100, random_state=42)
        rf.fit(X, y)

        # 可视化特征重要性
        feat_importances = pd.Series(rf.feature_importances_, index=X.columns)
        top_features = feat_importances.nlargest(15)

        plt.figure(figsize=(12, 8))
        top_features.sort_values().plot(kind='barh', color='teal')
        plt.title(f'{city_name}_随机森林特征重要性 (Top 15)', fontsize=16)
        plt.xlabel('重要性得分', fontsize=12)
        plt.grid(axis='x', linestyle='--', alpha=0.7)

        feature_imp_path = os.path.join(output_dir, f'{city_name}_随机森林特征重要性.png')
        plt.savefig(feature_imp_path, dpi=300, bbox_inches='tight')
        plt.close()
        print(f"特征重要性图已保存: {feature_imp_path}")

        return feature_imp_path


    def real_estate_ml_analysis(csv_path, city_name="贵阳"):
        """房地产数据分析主函数"""
        print(f"开始 {city_name} 房地产数据分析...")
        # 获取当前脚本所在目录
        script_dir = Path(__file__).parent
        output_dir = script_dir.parent / '数据分析' / '可视化结果'
        os.makedirs(output_dir, exist_ok=True)
        try:
            # 1. 加载并过滤数据
            df = load_and_filter_data(csv_path, city_name)

            # 2. 处理特征
            df = process_structural_features(df)
            df = process_pricing_features(df)

            # 3. 处理标签
            df, valid_tags = process_and_filter_tags(df)
            print(f"有效标签: {valid_tags}")

            # 4. 删除原始标签列
            df = df.drop(columns=['标签1', '标签2', '标签3', '标签4'])

            # 5. 清理无效记录
            before_clean = len(df)
            df = df.dropna(subset=['价格', '区域'])
            after_clean = len(df)
            print(f"清理无效记录后: {after_clean}条 ({before_clean - after_clean}条被移除)")

            # 6. 价格分布分析
            price_dist_path = analyze_price_distribution(df, city_name, output_dir)

            # 7. 特征工程和分析
            feature_imp_path = perform_feature_engineering(df, city_name, output_dir)

            return {
                'price_dist_path': price_dist_path,
                'feature_importance_path': feature_imp_path
            }

        except Exception as e:
            error_msg = f"分析出错: {str(e)}\n{traceback.format_exc()}"
            print(error_msg)
            return {'error': error_msg}
        # 获取当前脚本所在目录
    script_dir = Path(__file__).parent

    # 构建绝对路径
    csv_file = script_dir.parent / '数据分析' / '数据清洗后' / '2025年贵阳楼盘合并数据.csv'


    # 转换为字符串
    csv_file = str(csv_file)
    results = real_estate_ml_analysis(csv_file, city_name="贵阳")
    print(results)

# if __name__=='__main__':
#     price_senlin(2025,'贵阳')
