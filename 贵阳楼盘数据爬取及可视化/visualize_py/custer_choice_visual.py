import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LinearRegression
from sklearn.cluster import KMeans
from sklearn.impute import SimpleImputer
import os


def load_and_preprocess_data(Year, City):
    csv_path ='数据分析/数据清洗后/2025年贵阳楼盘合并数据.csv'

    # 读取数据并重命名列
    df = pd.read_csv(csv_path).rename(columns={
        '所在区': '区域',
        '所在地': '具体位置',
        '住宅或商用': '物业类型',
        '均价': '价格'
    })
    # 关键列筛选
    keep_cols = ['楼盘名称', '区域', '价格', '建筑面积', '物业类型', '标签1', '标签2', '标签3', '标签4']
    df = df[keep_cols].copy()
    # 合并标签列
    df['标签'] = df[['标签1', '标签2', '标签3', '标签4']].fillna('').apply(
        lambda x: ','.join(filter(None, x)), axis=1
    )
    df = df.drop(columns=['标签1', '标签2', '标签3', '标签4'])
    # 处理建筑面积（处理范围值如"97-170"）
    def parse_area(area_str):
        if isinstance(area_str, str) and '-' in area_str:
            parts = [float(x) for x in area_str.split('-')]
            return np.mean(parts)
        try:
            return float(area_str)
        except:
            return np.nan
    df['建筑面积'] = df['建筑面积'].apply(parse_area)
    # 物业类型标准化
    type_mapping = {
        '住宅': '住宅',
        '别墅': '别墅',
        '商住': '商住',
        '商铺': '商业',
        '写字楼': '商业',
        '专业市场': '商业'
    }
    df['物业类型'] = df['物业类型'].map(type_mapping).fillna('其他')

    # 处理价格列中的非数值内容
    def parse_price(price_str):
        if isinstance(price_str, str):
            if "待定" in price_str or "面议" in price_str:
                return np.nan
            # 尝试提取数字部分
            price_str = ''.join(filter(str.isdigit, price_str))
        try:
            return float(price_str)
        except:
            return np.nan
    df['价格'] = df['价格'].apply(parse_price)
    # 删除价格缺失的行
    initial_count = len(df)
    df = df.dropna(subset=['价格'])
    removed_count = initial_count - len(df)
    print(f"删除了 {removed_count} 条价格缺失或无效的记录")
    print(f"处理后的数据形状: {df.shape}")
    return df

def perform_feature_engineering(df):
    # 提取所有唯一标签
    all_tags = set()
    for tags in df['标签'].str.split(','):
        if isinstance(tags, list):
            all_tags.update([tag.strip() for tag in tags if tag.strip()])
    # 创建标签特征列
    for tag in all_tags:
        df[f'标签_{tag}'] = df['标签'].str.contains(tag).astype(int)
    # 创建机器学习特征集
    ml_features = df[['建筑面积']].copy()
    # 添加标签特征
    tag_cols = [col for col in df.columns if col.startswith('标签_')]
    ml_features = pd.concat([ml_features, df[tag_cols]], axis=1)
    # 添加区域虚拟变量
    ml_features = pd.concat([
        ml_features,
        pd.get_dummies(df['区域'], prefix='区域')
    ], axis=1)
    # 处理缺失值
    imputer = SimpleImputer(strategy='mean')
    ml_features[['建筑面积']] = imputer.fit_transform(ml_features[['建筑面积']])
    # 标准化数值特征
    scaler = StandardScaler()
    ml_features[['建筑面积']] = scaler.fit_transform(ml_features[['建筑面积']])
    print("特征工程完成！")
    print(f"特征集形状: {ml_features.shape}")

    return ml_features, tag_cols


def train_linear_regression(ml_features, df):

    # 准备数据
    X = ml_features
    y = df['价格']  # 保持为Series
    # 删除含有缺失值的行
    valid_idx = y.notna()
    X = X[valid_idx]
    y = y[valid_idx]
    # 建模
    model = LinearRegression()
    model.fit(X, y)
    # 特征重要性分析
    coef_df = pd.DataFrame({
        '特征': X.columns,
        '系数': model.coef_
    }).sort_values('系数', ascending=False)
    print("线性回归模型训练完成！")
    print("影响最大的5个特征:")
    print(coef_df.head(5))
    return model, coef_df


def perform_region_clustering(df,Year,City):

    # 区域分组统计
    region_stats = df.groupby('区域').agg(
        房源数=('楼盘名称', 'count'),
        均价=('价格', 'mean'),
        面积均值=('建筑面积', 'mean')
    ).reset_index()
    # 准备聚类数据
    cluster_data = region_stats[['均价', '房源数']].values
    # 肘部法则确定最佳聚类数
    inertia = []
    for k in range(1, 6):
        kmeans = KMeans(n_clusters=k, random_state=42)
        kmeans.fit(cluster_data)
        inertia.append(kmeans.inertia_)
    # 可视化肘部法则
    plt.figure(figsize=(10, 6))
    plt.plot(range(1, 6), inertia, 'o-', markersize=8)
    plt.xlabel('聚类数量', fontsize=12)
    plt.ylabel('SSE (簇内平方和)', fontsize=12)
    plt.title(f'{City}区域聚类最佳数量选择', fontsize=16)
    plt.grid(True, linestyle='--', alpha=0.7)
    elbow_path = os.path.join('数据分析/可视化结果/'+Year+'年'+City+'_聚类数量选择.png')
    plt.savefig(elbow_path, dpi=300)
    plt.close()

    # 选择聚类数量（使用肘部法则结果自动判断）
    diff = np.diff(inertia)
    best_k = np.argmax(diff) + 2  # +2因为diff长度比inertia少1，且k至少为2
    # 最终聚类
    kmeans = KMeans(n_clusters=best_k, random_state=42)
    region_stats['房价梯队'] = kmeans.fit_predict(cluster_data)
    # 可视化聚类结果
    plt.figure(figsize=(10, 6))
    colors = ['red', 'blue', 'green', 'purple', 'orange']
    for i in range(best_k):
        cluster_data = region_stats[region_stats['房价梯队'] == i]
        plt.scatter(
            cluster_data['房源数'],
            cluster_data['均价'],
            s=150,  # 点的大小
            c=colors[i],
            label=f'梯队 {i + 1}'
        )
        # 添加区域标签
        for _, row in cluster_data.iterrows():
            plt.annotate(
                row['区域'],
                (row['房源数'], row['均价']),
                textcoords="offset points",
                xytext=(0, 10),
                ha='center'
            )

    # 添加聚类中心
    centers = kmeans.cluster_centers_
    plt.scatter(
        centers[:, 1],
        centers[:, 0],
        s=200,
        marker='X',
        c='black',
        label='聚类中心'
    )
    plt.xlabel('房源数量', fontsize=12)
    plt.ylabel('平均价格', fontsize=12)
    plt.title(f'{City}区域房价梯队聚类分析', fontsize=16)
    plt.legend()
    plt.grid(True, linestyle='--', alpha=0.7)
    plt.tight_layout()
    cluster_path = os.path.join('数据分析/可视化结果/'+Year+'年'+City+'_区域聚类结果.png')
    plt.savefig(cluster_path, dpi=300)
    plt.close()
    print(f"区域聚类分析完成！图片已保存至: {elbow_path} 和 {cluster_path}")
    print(f"识别出 {best_k} 个房价梯队")
    return region_stats, kmeans, best_k

def real_estate_ml_analysis(Year, City):

    print(f"开始分析{City}房地产数据...")

    # 1. 数据加载与预处理
    df = load_and_preprocess_data(Year,City)
    if df is None:
        return None

    # 2. 特征工程
    ml_features, tag_cols = perform_feature_engineering(df)
    if ml_features is None:
        return None

    # 3. 线性回归分析
    model, coef_df = train_linear_regression(ml_features, df)
    if model is None:
        return None

    # 4. 区域聚类分析
    region_stats, kmeans, best_k = perform_region_clustering(df,Year,City)
    if region_stats is None:
        return None

    # 5. 结果汇总
    results = {
        '原始数据': df,
        '特征数据': ml_features,
        '线性回归模型': model,
        '特征重要性': coef_df,
        '区域统计': region_stats,
        '聚类模型': kmeans,
        '最佳聚类数': best_k,
        '标签特征': tag_cols
    }

    print("\n" + "=" * 50)
    print(f"{City}房地产数据分析完成！")
    print("=" * 50)

    return results

