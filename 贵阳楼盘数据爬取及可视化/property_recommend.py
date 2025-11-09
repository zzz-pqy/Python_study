import os
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.svm import SVC
from sklearn.neural_network import MLPClassifier
from sklearn.metrics import accuracy_score


def preprocess_property_data(df):
    """
    预处理楼盘数据
    """
    # 处理缺失值 - 使用ffill()替代fillna(method='ffill')
    df = df.replace('空', np.nan)
    df = df.ffill()
    # 排除"售价待定"和非数值型均价记录
    df = df[df['均价'].astype(str) != '售价待定']
    df['均价'] = pd.to_numeric(df['均价'], errors='coerce')
    df = df.dropna(subset=['均价'])
    # 处理建筑面积范围(示例: "97-170" → 取平均值)
    def process_area(area_str):
        if isinstance(area_str, str):
            if '-' in area_str:
                parts = area_str.split('-')
                try:
                    return sum(float(i) for i in parts) / len(parts)
                except:
                    return None
            try:
                return float(area_str)
            except:
                return None
        return area_str

    df['平均面积'] = df['建筑面积'].apply(process_area)

    # 处理是否在售(转换为二进制)
    df['在售状态'] = df['是否在售'].apply(lambda x: 1 if x == '在售' else 0)

    # 处理标签特征(将多个标签转换为二进制特征)
    tags = ['车位充足', '双卫生间', '双阳台', '主卧套房', '轨交房', '大阳台',
            '一房一价', '高绿化率', '装修交付', '学校', '购物中心', '双厨房', '全景飘窗']

    for tag in tags:
        df[tag] = 0  # 初始化为0

    for index, row in df.iterrows():
        for tag in tags:
            if tag in [str(row['标签1']), str(row['标签2']), str(row['标签3']), str(row['标签4'])]:
                df.at[index, tag] = 1

    # 添加推荐标签(这里需要您定义如何确定推荐标签，暂时设为随机值作为示例)
    # 实际应用中应该根据专家规则或历史数据设置
    df['推荐标签'] = 0  # 初始化为不推荐
    # 示例规则：均价低于区域平均且有三个以上优质标签
    district_avg_price = df.groupby('区域')['均价'].mean()
    df['低于区域均价'] = df.apply(lambda row: 1 if row['均价'] < district_avg_price[row['区域']] else 0, axis=1)
    premium_tags = ['双阳台', '主卧套房', '轨交房', '学校', '车位充足']
    df['优质标签数'] = df[premium_tags].sum(axis=1)
    df.loc[(df['低于区域均价'] == 1) & (df['优质标签数'] >= 3), '推荐标签'] = 1

    return df


def train_and_recommend_properties(data):
    """
    训练模型并推荐楼盘
    """
    # 定义特征和标签
    features = ['平均面积', '在售状态', '车位充足', '双卫生间', '双阳台', '主卧套房',
                '轨交房', '大阳台', '均价', '优质标签数']
    target = '推荐标签'

    # 移除缺失值
    data = data.dropna(subset=features + [target])

    # 划分训练集和验证集
    X = data[features]
    y = data[target]
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    # 初始化模型
    models = {
        '决策树': DecisionTreeClassifier(),
        'KNN': KNeighborsClassifier(),
        'SVM': SVC(kernel='linear', probability=True),
        'MLP': MLPClassifier(hidden_layer_sizes=(10, 20), activation='relu', max_iter=500)
    }

    # 训练和评估模型
    results = {}
    for name, model in models.items():
        model.fit(X_train, y_train)
        pred = model.predict(X_test)
        accuracy = accuracy_score(y_test, pred)
        results[name] = accuracy
        print(f'{name} 训练完毕，准确率: {accuracy:.2f}')

    # 按准确率排序
    sorted_results = sorted(results.items(), key=lambda x: x[1], reverse=True)
    print('模型准确率排序:', sorted_results)

    # 使用最佳模型进行推荐
    best_model_name = sorted_results[0][0]
    best_model = models[best_model_name]

    # 预测所有楼盘
    data['预测推荐概率'] = best_model.predict_proba(X)[:, 1]  # 获取推荐概率
    data['预测推荐'] = best_model.predict(X)

    return data, best_model_name


def apply_custom_rules(df):
    """
    应用自定义规则增强推荐结果
    """
    # 计算区域平均价
    district_avg_price = df.groupby('区域')['均价'].mean()
    df['低于区域均价'] = df.apply(lambda row: 1 if row['均价'] < district_avg_price[row['区域']] else 0, axis=1)

    # 优质标签计数
    premium_tags = ['双阳台', '主卧套房', '轨交房', '学校', '车位充足']
    df['优质标签数'] = df[premium_tags].sum(axis=1)

    # 综合推荐
    recommended = df[
        ((df['预测推荐'] == 1) & (df['优质标签数'] >= 3)) |
        ((df['低于区域均价'] == 1) & (df['优质标签数'] >= 4))
        ]

    return recommended


def Recoomend_house():
    # 设置年份和城市
    Year = "2025"
    City = "贵阳"

    # 创建必要的目录
    os.makedirs('数据分析/数据清洗前', exist_ok=True)
    os.makedirs('数据分析/处理数据', exist_ok=True)

    # 加载数据
    data_path = os.path.join('数据分析/数据清洗前/58同城2025年贵阳楼盘数据.csv')
    try:
        property_data = pd.read_csv(data_path)
        print(f"成功加载数据: {data_path}")
    except Exception as e:
        print(f"无法加载数据: {e}")
        return

    # 数据预处理
    processed_data = preprocess_property_data(property_data)

    # 训练模型并推荐
    recommended_data, best_model = train_and_recommend_properties(processed_data)

    # 应用自定义规则
    final_recommendations = apply_custom_rules(recommended_data)

    # 保存结果
    output_path = os.path.join('数据分析/处理数据', f'{Year}年{City}推荐楼盘.csv')
    final_recommendations.to_csv(output_path, index=False, encoding='utf-8-sig')
    print(f"推荐结果已保存到: {output_path}")
    print(f"共推荐 {len(final_recommendations)} 个优质楼盘")
    print(f"最佳模型: {best_model}")

    # 保存所有处理后的数据
    processed_output_path = os.path.join('数据分析/处理数据', f'{Year}年{City}楼盘数据_处理后.csv')
    recommended_data.to_csv(processed_output_path, index=False, encoding='utf-8-sig')
    print(f"所有处理后的数据已保存到: {processed_output_path}")


