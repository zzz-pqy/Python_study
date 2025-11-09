import matplotlib as mpl
import pandas as pd
from pyecharts.charts import WordCloud
from pyecharts import options as opts
from header_tools.get_ua import get_ua
import requests
import re
import time
import random
from collections import OrderedDict
from bs4 import BeautifulSoup
import matplotlib.pyplot as plt
import seaborn as sns
import property_recommend
from visualize_py.price_area_visual import generate_price_area_plot
from visualize_py.price_senlinTZ_visual import price_senlin


# Windows系统使用微软雅黑
mpl.rcParams['font.sans-serif'] = ['Microsoft YaHei']
mpl.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题



#贵阳区域房源总数量及均价平均值统计,去掉售价待定的列
def Clean_price_region(old_path,new_path):
    try:
        # 读取原始CSV文件
        df = pd.read_csv(old_path, usecols=['区域', '均价'])

        # 删除售价待定行
        df = df[df['均价'] != '售价待定']

        df['均价'] = pd.to_numeric(df['均价'], errors='coerce')  # 强制转换，无效值转为 NaN
        df = df.dropna(subset=['均价'])  # 删除 NaN 行

        # 计算每个区的统计指标
        result = df.groupby('区域', as_index=False).agg(
            数量统计=('区域', 'count'),
            均价平均值=('均价', 'mean')
        ).round({'均价平均值': 2})  # 保留两位小数

        # 写入新CSV文件
        result.to_csv(new_path, index=False)
        return f"新文件已生成：{new_path}"
    except KeyError as e:
        return f"错误：列名 {e} 不存在于原始文件"
    except Exception as e:
        return f"未知错误：{str(e)}"
#贵阳区域房源总数量及均价平均值统计,去掉售价待定的列

#得到贵阳区域房源详细地址和均价统计
def extract_price_columns(input_file, output_file):
    """提取指定列并生成新CSV文件"""
    try:
        # 读取时直接选择需要的列
        df = pd.read_csv(input_file, usecols=['楼盘名称', '区域', '具体位置', '均价'])

        # 保持列顺序
        selected_cols = df[['楼盘名称', '区域', '具体位置', '均价']]
        # 写入新文件（无索引列）
        selected_cols.to_csv(output_file, index=False)
        return f"新文件已生成：{output_file}"
    except KeyError as e:
        return f"错误：列名 {e} 不存在于原始文件"
    except Exception as e:
        return f"未知错误：{str(e)}"
#得到贵阳区域房源详细地址和均价统计

#得到贵阳区域房源总数量统计，包括售价待定的列
def Clean_region_count(old_path,new_path):
    try:
        # 读取原始CSV文件
        df = pd.read_csv(old_path, usecols=['区域'])

        # 计算每个区的统计指标
        result = df.groupby('区域', as_index=False).agg(
            数量统计=('区域', 'count'),
        )
        # 写入新CSV文件
        result.to_csv(new_path, index=False)
        return f"新文件已生成：{new_path}"
    except KeyError as e:
        return f"错误：列名 {e} 不存在于原始文件"
    except Exception as e:
        return f"未知错误：{str(e)}"
#得到贵阳区域房源总数量统计，包括售价待定的列

# 量价齐观—贵阳区域房市分析图谱
def region_price_visual():
    # 文件路径配置
    file1_path = '数据分析/处理数据/2025年贵阳区域房源总数量统计.csv'
    file2_path = '数据分析/处理数据/2025年贵阳区域房源总数量及均价平均值统计.csv'

    # 数据读取与预处理
    df1 = pd.read_csv(file1_path).sort_values('数量统计', ascending=False)  # 按数量排序
    df2 = pd.read_csv(file2_path).sort_values('数量统计', ascending=False)
    regions = df1['区域'].tolist()

    # 创建双图布局
    fig, (ax2, ax1) = plt.subplots(2, 1, figsize=(12, 9),
                                   gridspec_kw={
                                       'height_ratios': [1, 2],
                                       'hspace': 0.35
                                   })

    # ------------------
    # 柱状图（下方子图）
    # ------------------
    bars = ax1.bar(
        df1['区域'],
        df1['数量统计'],
        color='#6baed6',
        alpha=0.8,
        width=0.6
    )


    # 添加柱状图标签
    for bar in bars:
        height = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width() / 2,
                 height + 2,  # 垂直偏移
                 height,
                 ha='center',
                 va='bottom',
                 fontsize=10)

    # 轴参数配置
    ax1.set_ylim(0, max(df1['数量统计']) * 1.3) #上下界
    ax1.set_ylabel('房源数量（套）', fontsize=11)
    ax1.tick_params(axis='y', labelsize=9)
    ax1.set_xticklabels(regions, rotation=45, ha='right', fontsize=10)

    # ------------------
    # 折线图（上方子图）
    # ------------------
    line = ax2.plot(
        df2['区域'],
        df2['均价平均值'],
        color='#e6550d',
        marker='o',
        markersize=8,
        linewidth=2.5,
        markeredgecolor='white'
    )

    # 价格标签格式
    def format_price_label(value):
        return f'{value:.2f}'  # 强制保留两位小数

    # 添加折线图标签
    for i, price in enumerate(df2['均价平均值']):
        ax2.text(i,
                 price + 50,  # 避免贴线
                 format_price_label(price),
                 ha='center',
                 va='bottom',
                 fontsize=10,
                 color='#e6550d')

    # 轴参数配置
    ax2.set_ylim(min(df2['均价平均值']) * 0.8, max(df2['均价平均值']) * 1.1)
    ax2.set_ylabel('均价（元）', fontsize=11)
    ax2.tick_params(axis='y', labelsize=9)
    ax2.grid(axis='y', linestyle='--', alpha=0.4)# 添加横向虚线网格
    ax2.set_xticks([])  # 隐藏x轴刻度

    # ------------------
    # 全局设置
    # ------------------
    plt.suptitle('贵阳各区房源数量与平均价格分析', y=0.95, fontsize=14)

    ax1.spines['top'].set_visible(False)  # 隐藏柱状图顶部边框
    ax2.spines['bottom'].set_visible(False)  # 隐藏折线图底部边框

    # 调整布局并保存
    plt.tight_layout()
    plt.savefig('数据分析/可视化结果/贵阳各区房源数量与平均价格分析.png', dpi=300, bbox_inches='tight')
    plt.show()
# 量价齐观—贵阳区域房市分析图谱


def merge_and_deduplicate(file1_path, file2_path, file3_path, output_path):
    # 定义标准列顺序
    standard_columns = [
        '楼盘名称', '区域', '具体位置', '户型', '建筑面积',
        '是否在售', '物业类型', '标签1', '标签2', '标签3', '标签4', '均价'
    ]

    # 读取文件1（直接使用标准列）
    df1 = pd.read_csv(file1_path)

    # 读取文件2（需要调整列顺序）
    df2 = pd.read_csv(file2_path)

    # 调整列顺序
    df2 = df2[standard_columns]

    # 读取文件3（直接使用标准列）
    df3 = pd.read_csv(file3_path)

    # 合并三个DataFrame
    merged_df = pd.concat([df1, df2, df3], ignore_index=True)#拼接并且去掉旧索引

    # 清洗区域列：去除末尾的'区'/'县'/'市'
    def clean_region(region):
        if isinstance(region, str) and region.endswith(('区', '县', '市')):
            return region[:-1]  # 去除最后一个字符
        return region

    merged_df['区域'] = merged_df['区域'].apply(clean_region)

    # 删除楼盘名称和区域都相同的重复行（保留第一次出现的）
    deduplicated_df = merged_df.drop_duplicates(subset=['楼盘名称','具体位置'], keep='first')

    # 保存到新文件
    deduplicated_df.to_csv(output_path, index=False, encoding='utf-8-sig')
    print(f"文件已保存至: {output_path}")


#简单数据清洗
def Clean_Data(Year,City):
    origin_path1 = '数据分析/数据清洗前/58同城'+Year+'年'+City+'楼盘数据.csv'
    origin_path2 = '数据分析/数据清洗前/安居客'+Year+'年'+City+'楼盘数据.csv'
    origin_path3 = '数据分析/数据清洗前/2025年贵阳贝壳楼盘数据.csv'

    final_Path='数据分析/数据清洗后/2025年贵阳楼盘合并数据.csv'
    local_price_Path = '数据分析/数据清洗后/' + Year + '年' + City + '区域房源及均价统计.csv'
    price_origion_path = '数据分析/处理数据/' + Year + '年' + City + '区域房源总数量及均价平均值统计.csv'
    origion_num_path = '数据分析/处理数据/' + Year + '年' + City + '区域房源总数量统计.csv'

    #合并成为一个csv总文件
    merge_and_deduplicate(origin_path1, origin_path2, origin_path3,final_Path )

    #得到贵阳区域房源详细地址和均价统计
    notice1=extract_price_columns(final_Path,local_price_Path)
    print(notice1)

    #贵阳区域房源总数量及均价平均值统计,去掉售价待定的列
    notice2=Clean_price_region(final_Path,price_origion_path)
    print(notice2)

    #得到贵阳区域房源总数量统计，包括售价待定的列
    notice3=Clean_region_count(local_price_Path,origion_num_path)
    print(notice3)

    # 楼盘物业类型数据清洗
    Property_properties_Clean(Year,City)

    #楼盘标签清洗
    Property_tags_Clean(Year, City)


#数据清洗


#数据可视化
def Visual_Data(Year,City):
    # 量价齐观—贵阳区域房市分析图谱
    region_price_visual()

    # 画出各区楼盘物业类型柱状图
    plot_property_properties_distribution(Year,City)

    # 数据词云可视化
    wordcloud = generate_property_tag_wordcloud(Year, City)
    wordcloud.render('数据分析/可视化结果/' + Year + City + '贵阳楼盘标签词云图.html')

    #价格分布曲线和森林特征性
    price_senlin(Year,City)
    #价格分布曲线和森林特征性

    #价格面积关系
    generate_price_area_plot(Year,City)  #价格面积关系
#数据可视化


#楼盘物业类型数据清洗
def Property_properties_Clean(Year,City):
    Origin_Data_Path='数据分析/数据清洗后/2025年贵阳楼盘合并数据.csv'
    Property_properties_Clean_Path = '数据分析/数据清洗后/' + Year+'年' + City + '楼盘物业类型统计' + '.csv'

    # 读取原始CSV文件
    df = pd.read_csv(Origin_Data_Path)
    # 选择需要的列
    selected_columns = ['楼盘名称', '区域', '具体位置', '物业类型']
    new_df = df[selected_columns].copy()
    # 重命名列
    new_df.columns = ['楼盘名称', '区域', '具体位置', '物业类型']
    # 保存到新文件
    new_df.to_csv(Property_properties_Clean_Path, index=False, encoding='utf-8-sig')
    print(f"数据清洗完成，已保存到: {Property_properties_Clean_Path}")
    return True
#楼盘物业类型数据清洗

#楼盘标签清洗
def Property_tags_Clean(Year, City):
    Origin_Data_Path='数据分析/数据清洗后/2025年贵阳楼盘合并数据.csv'
    Property_tags_Clean_Path = '数据分析/数据清洗后/' + Year +'年'+ City + '楼盘标签统计' + '.csv'

    # 读取原始CSV文件
    df = pd.read_csv(Origin_Data_Path)
    # 选择需要的列
    selected_columns = ['楼盘名称', '区域', '具体位置', '标签1', '标签2', '标签3', '标签4']
    new_df = df[selected_columns].copy()
    # 保存到新文件
    new_df.to_csv(Property_tags_Clean_Path, index=False, encoding='utf-8-sig')
    print(f"数据清洗完成，已保存到: {Property_tags_Clean_Path}")
    return True
#楼盘标签清洗

#画出各区楼盘物业类型柱状图
def plot_property_properties_distribution(Year, City):
    # 读取清洗后的数据
    file_path = '数据分析/数据清洗后/' + Year+'年' + City + '楼盘物业类型统计' + '.csv'
    df = pd.read_csv(file_path, encoding='utf-8-sig')

    # 统计物业类型数量
    property_counts = df['物业类型'].value_counts()#返回的Series默认是按照计数值从大到小降序排列的


    # 创建柱状图
    plt.figure(figsize=(10, 6))
    sns.barplot(
        x=property_counts.index,
        y=property_counts.values,
        palette="viridis"   #使用viridis颜色方案（蓝-绿-黄的渐变）
    )

    # 添加图表标签
    plt.title(f'{Year}年{City}楼盘物业类型分布', fontsize=15)
    plt.xlabel('物业类型')
    plt.ylabel('数量')
    plt.xticks(rotation=45)  # 旋转x轴标签

    # 在每个柱子上显示数值
    for i, count in enumerate(property_counts.values):
        plt.text(i, count + 0.5, str(count), ha='center')

    # 调整布局并保存图片
    plt.tight_layout()
    plt.savefig(f'数据分析/可视化结果/{Year}{City}物业类型分布.png', dpi=300)
    plt.show()
#画出各区楼盘数量柱状图

#数据词云可视化
def generate_property_tag_wordcloud(Year, City) -> WordCloud:#-> WordCloud 表示函数返回类型是 WordCloud 对象
    Property_tags_Clean_Path = '数据分析/数据清洗后/' + Year+'年' + City + '楼盘标签统计' + '.csv'

    # 读取数据
    df = pd.read_csv(Property_tags_Clean_Path)

    # 提取所有标签列
    tag_columns = ['标签1', '标签2', '标签3', '标签4']

    #创建一个空的 pandas Series（看作是 Excel 表格中的一列），用于存储所有标签
    all_tags = pd.Series(dtype=str)

    for col in tag_columns:
        if col in df.columns:
            all_tags = pd.concat([all_tags, df[col].dropna()])  # 合并所有标签列，去掉空值

    # 去除空字符串
    all_tags = all_tags[all_tags.str.strip() != '空']

    # 统计频率
    tag_counts = all_tags.value_counts().reset_index()#将结果转换为 DataFrame（原索引变列）
    tag_counts.columns = ['tag', 'count']

    # 转为元组列表
    tags = list(zip(tag_counts['tag'], tag_counts['count']))    #zip将标签和次数配对，格式如 [('地铁房', 120), ('学区房', 95), ...]

    # 生成词云图
    c = (
        WordCloud()
        .add("", tags, word_size_range=[10, 70])
        .set_global_opts(
            title_opts=opts.TitleOpts(title=f"{Year}年{City}楼盘标签词云图")
        )
    )
    return c
#数据词云可视化

def get_Property_info_fangke(response):
    soup = BeautifulSoup(response.text, 'html.parser')
    all_infos = soup.find_all('div', class_='resblock-desc-wrapper')  # 获取所有楼盘信息块
    results = []  # 存储所有楼盘信息

    for index in range(len(all_infos)):  # 遍历所有楼盘
        fangke_detail_info = OrderedDict()#生成有序字典，保存相关信息
        soup_div = all_infos[index]
        # 提取楼盘名称，物业类型，是否在售
        fangke_detail_info['楼盘名称'] = soup_div.find('a', class_='name').get_text(strip=True)

        resblock_div = soup.find('div', class_='resblock-name')

        fangke_detail_info["楼盘名称"]='未知'
        fangke_detail_info["物业类型"]='未知'
        fangke_detail_info["是否在售"]='未知'

        if resblock_div:
            # 提取楼盘名称
            name_a = resblock_div.find('a', class_='name')
            if name_a:
                fangke_detail_info["楼盘名称"] = name_a.get_text(strip=True)

            # 提取在售信息
            status_span = resblock_div.find('span', class_='resblock-type')
            if status_span:
                fangke_detail_info["是否在售"] = status_span.get_text(strip=True)

            # 提取物业类型：找到没有class的span
            type_span = resblock_div.find('span', class_=False)  # 没有class的span
            if type_span:
                fangke_detail_info["物业类型"] = type_span.get_text(strip=True)

        # 提取区域和具体位置
        address_span = soup_div.find('a', class_='resblock-location')
        district_text = address_span.get_text(strip=True)
        address_parts = [part.strip() for part in district_text.split('/')]
        fangke_detail_info['区域'] = address_parts[0] if address_parts[0] else "未知"
        fangke_detail_info['具体位置']=address_parts[2] if address_parts[2] else "未知"


        # 提取户型信息
        room_tag = soup_div.find('a', class_='resblock-room')
        layout = "未知"
        area = "未知"
        if room_tag:
            # 提取户型信息
            layout_span = room_tag.find('span', string='户型：')
            if layout_span:
                next_span = layout_span.find_next_sibling('span')
                if next_span and not next_span.get('class'):  # 确保不是带class的span
                    layout = next_span.get_text(strip=True)

            # 提取建筑面积信息
            area_span = room_tag.find('span', class_='area')
            if area_span:
                area_text = area_span.get_text(strip=True)
                # 移除"建面"前缀和"㎡"后缀
                area_text = area_text.replace('建面', '').replace('㎡', '').strip()
                area = area_text if area_text else "未知"
            fangke_detail_info['户型'] = layout
            fangke_detail_info['建筑面积'] = area

        # 提取标签信息
        tags_div = soup_div.find('div', class_='resblock-tag')
        tags = []
        if tags_div:
            tags = [span.get_text(strip=True) for span in tags_div.find_all('span')]
        for i in range(4):
            fangke_detail_info[f'标签{i + 1}']=tags[i] if tags[i] else ''

        # 提取价格信息
        price_div = soup_div.find('div', class_='resblock-price')
        price = "未知"
        if price_div:
            price_span = price_div.find('span', class_='number')
            if price_span:
                price = price_span.get_text(strip=True)
        fangke_detail_info['均价']=price


        results.append(fangke_detail_info)

    print(results)
    return results  # 返回包含所有楼盘信息的列表

def get_Property_info_anjuke(response):
    soup = BeautifulSoup(response.text, 'html.parser')
    all_infos = soup.find_all('div', class_='infos')  # 获取所有楼盘信息块
    price_infos = soup.find_all('a', class_='favor-pos')
    results = []  # 存储所有楼盘信息

    for index in range(len(all_infos)):  # 遍历所有楼盘
        rank_detail_info = OrderedDict()#生成有序字典，保存相关信息
        soup_div = all_infos[index]
        soup_a = price_infos[index]
        # 提取楼盘名称
        rank_detail_info['楼盘名称'] = soup_div.find('span', class_='items-name').get_text(strip=True)

        # 提取区域信息
        address_span = soup.find('span', class_='list-map')
        district_raw = address_span.get_text(strip=True)
        district_clean = district_raw.replace('[', '').replace(']', '').replace('\xa0', ' ').strip()
        rank_detail_info['区域'] = district_clean.split()[0] if district_clean else "未知"

        # 提取具体位置信息
        location_raw = address_span.get_text(strip=True)
        location_clean = location_raw.split(']')[-1].replace('\xa0', ' ').strip()
        rank_detail_info['具体位置'] = location_clean if location_clean else "未知"

        # 提取户型信息
        huxing_div = soup_div.find('a', class_='huxing')
        if huxing_div:
            huxing_spans = [
                span.get_text(strip=True)
                for span in huxing_div.find_all('span')
                if span.get_text(strip=True) and '㎡' not in span.get_text()
            ]
            rank_detail_info['户型'] = ' '.join(huxing_spans) if huxing_spans else "未知"
            # 提取建筑面积
            building_area = huxing_div.find('span', class_='building-area')
            area_match = re.search(r'(\d+\.?\d*-\d+\.?\d*)', building_area.get_text(strip=True))
            rank_detail_info['建筑面积'] = area_match.group(1) if area_match else "未知"
        else:
            rank_detail_info['户型'] = "未知"
            rank_detail_info['建筑面积'] = "未知"


        tag_panel = soup_div.find('div', class_='tag-panel')

        #提取是否在售
        status_icon = tag_panel.find('i', class_='status-icon onsale')
        rank_detail_info['是否在售'] = status_icon.get_text(strip=True) if status_icon else "未知"

        #提取商用还是住宅
        status_icon_wuyetp =tag_panel.find('i', class_='status-icon wuyetp')
        rank_detail_info['物业类型'] = status_icon_wuyetp.get_text(strip=True) if status_icon_wuyetp else "未知"

        # 提取标签
        tags = [
            tag.get_text(strip=True)
            for tag in tag_panel.find_all('span', class_='tag')
        ]
        for i in range(4):
            rank_detail_info[f'标签{i + 1}'] = tags[i] if i < len(tags) else '空'

        #提取价格
        price_p = soup_a.find('p', class_='price')
        if price_p:
            price = price_p.find('span')
            rank_detail_info['均价'] = price.get_text(strip=True) if price else "未知"
        else:
            rank_detail_info['均价'] = "售价待定"

        results.append(rank_detail_info)

    print(results)
    return results  # 返回包含所有楼盘信息的列表

def get_Property_info_58(response):
    soup = BeautifulSoup(response.text, 'html.parser')
    all_infos = soup.find_all('div', class_='infos')  # 获取所有楼盘信息块
    price_infos =soup.find_all('a', class_='favor-pos')
    results = []  # 存储所有楼盘信息

    for index in range(len(all_infos)):  # 遍历所有楼盘
        rank_detail_info = OrderedDict()#生成有序字典，保存相关信息
        soup_div = all_infos[index]
        soup_a = price_infos[index]
        # 提取楼盘名称
        rank_detail_info['楼盘名称'] = soup_div.find('span', class_='items-name').get_text(strip=True)

        # 提取区域
        address_span = soup_div.find('span', class_='list-map')
        district_raw = address_span.get_text(strip=True)
        district_clean = district_raw.replace('[', '').replace(']', '').replace('\xa0', ' ').strip()
        rank_detail_info['区域'] = district_clean.split()[0] if district_clean else "未知"

        # 提取具体位置
        address_link = soup_div.find('a', class_='address')
        location_raw = address_link.get_text(strip=True)
        location_clean = location_raw.split(']')[-1].replace('\xa0', ' ').strip()
        rank_detail_info['具体位置'] = location_clean if location_clean else "未知"

        # 提取户型信息
        huxing_div = soup_div.find('a', class_='huxing')
        if huxing_div:
            huxing_spans = [
                span.get_text(strip=True)
                for span in huxing_div.find_all('span')
                if span.get_text(strip=True) and '㎡' not in span.get_text()
            ]
            rank_detail_info['户型'] = ' '.join(huxing_spans) if huxing_spans else "未知"
            # 提取建筑面积
            building_area = huxing_div.find('span', class_='building-area')
            area_match = re.search(r'(\d+\.?\d*-\d+\.?\d*)', building_area.get_text(strip=True))
            rank_detail_info['建筑面积'] = area_match.group(1) if area_match else "未知"
        else:
            rank_detail_info['户型'] = "未知"
            rank_detail_info['建筑面积'] = "未知"


        tag_panel = soup_div.find('div', class_='tag-panel')

        #提取是否在售
        status_icon = tag_panel.find('i', class_='status-icon onsale')
        rank_detail_info['是否在售'] = status_icon.get_text(strip=True) if status_icon else "未知"

        #提取商用还是住宅
        status_icon_wuyetp =tag_panel.find('i', class_='status-icon wuyetp')
        rank_detail_info['物业类型'] = status_icon_wuyetp.get_text(strip=True) if status_icon_wuyetp else "未知"

        # 提取标签
        tags = [
            tag.get_text(strip=True)
            for tag in tag_panel.find_all('span', class_='tag')
        ]
        for i in range(4):
            rank_detail_info[f'标签{i + 1}'] = tags[i] if i < len(tags) else '空'

        price_p = soup_a.find('p', class_='price')
        if price_p:
            price = price_p.find('span')
            rank_detail_info['均价'] = price.get_text(strip=True) if price else "未知"
        else:
            rank_detail_info['均价'] = "售价待定"

        results.append(rank_detail_info)

    print(results)
    return results  # 返回包含所有楼盘信息的列表


def crawl_pages(url,page_index,max_page,headers):
    try_cnt=0
    Property_datas=[]
    while page_index<=max_page and try_cnt<=3:  #若当前起始页码小于总页数或者超时则退出
        new_url=f"{url}p{page_index}/"
        if 'fang.ke' in url:
            new_url=f"{url}pg{page_index}/"
        print('正在爬取第{0}页数据：{1}'.format(page_index, new_url))
        response = requests.get(new_url, headers={'User-Agent': get_ua()}, timeout=10)
        # print(response.text)
        if len(response.text)>3000:
            data_temp=[]
            if '58' in new_url:
                data_temp=get_Property_info_58(response)
            if 'anjuke' in new_url:
                data_temp=get_Property_info_anjuke(response)
            if 'fang.ke' in new_url:
                data_temp=get_Property_info_fangke(response)

            # Property_datas.append(data_temp) 错误：会生成很多子列表，而不是合并成一个
            Property_datas.extend(data_temp)
            page_index+=1
        else:
            try_cnt += 1
        time.sleep(random.randint(3,5))
    df_Property_datas=pd.DataFrame(Property_datas)

    print('爬取楼盘的总数量='+str(len(df_Property_datas)))
    return df_Property_datas


def Get_Data(url,page_index,max_page,Year,City,headers,webs):
    property_Origin_Data_Path = '数据分析/数据清洗前/' +webs+ Year + '年' +City+'楼盘数据'+ '.csv'

    #获取楼盘详细信息
    # 得到DataFrame保存处理后的数据
    df_Property_datas=crawl_pages(url,page_index,max_page,headers)
    #获取楼盘详细信息

    max_Property=len(df_Property_datas)

    #保存爬取的数据
    df_Property_datas.to_csv(property_Origin_Data_Path,index=False, encoding='utf-8-sig', errors='ignore' )
    # 跳过无法编码的字符# 支持中文兼容# 不保存行索引

    print("数据爬取完成！")
    return max_Property

def get_header(webs):
    if webs=='贝壳':
        headers_beike = {
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
            "Accept-Encoding": "gzip, deflate, br, zstd",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Cache-Control": "max-age=0",
            "Connection": "keep-alive",
            "Cookie": "select_city=520100; digv_extends=%7B%22utmTrackId%22%3A%22%22%7D; lianjia_ssid=c7c1c9fc-1a1f-492f-a3c1-644b7aa22bcf; lianjia_uuid=8875889a-d4a4-46c5-a46a-92e7089e9551; crosSdkDT2019DeviceId=-akr0z2--p7z7kn-rxn4ksi6hjxzta4-ao4ncrt3i; digData=%7B%22key%22%3A%22loupan_index%22%7D; _ga=GA1.2.1261259515.1748756239; _gid=GA1.2.560772020.1748756239; login_ucid=2000000485985587; lianjia_token=2.001362b3a846f0537702cf9a9968ff9de9; lianjia_token_secure=2.001362b3a846f0537702cf9a9968ff9de9; security_ticket=jvNJ2dVIcEOpzLDd79M0U8FQbYya+n1yORgOyJ7qG6EhQFuKEdl1Cfxr2tn0D6PYGvCMHmJ4AKTvCOa/BAFiyJYDCTcvhnK1hGo4miuye/GI1MDA6SjYo+gna6Y2D/+3nFCXZ05Cr9blZQvAFWNl5dAuWSmzYkzPMWzJDrew7pk=; ftkrc_=a48b5066-75ad-41cb-83f6-a81f9f4da1c8; lfrc_=e894b1ca-0023-4372-86d4-f0d0c1f0dc42; ke_uuid=1021a7ebccb11ed508c863bfac1db650; lj_newh_session=eyJpdiI6IkVicmRzOWl4T0Y1aWNMYjJJUUF5MWc9PSIsInZhbHVlIjoiZGtNR1VPTG53ZW56ZzFkSW83M0xwSlJxb3VGNTByUGpsSmc2QUxLYndhejYxZzBtUVBjQ3o0dUJNM3dMV1VURkp3SnlKMWJXbWFWZjZsMVhiTERqYUE9PSIsIm1hYyI6ImZhMTBhOGE0YzE3MjJjNmFmNzFkMDRkMDU4NDM5MTVjMThhZDQ4ZGQwYWZiMjRmMzZhMjg4ODQ0ZTMxMjlmNTAifQ%3D%3D",
            "Host": "gy.fang.ke.com",
            "Sec-Ch-Ua": '"Chromium";v="136", "Google Chrome";v="136", "Not.A/Brand";v="99"',
            "Sec-Ch-Ua-Mobile": "?0",
            "Sec-Ch-Ua-Platform": '"Windows"',
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "same-origin",
            "Sec-Fetch-User": "?1",
            "Upgrade-Insecure-Requests": "1",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36"
        }
        return headers_beike
    if webs=='安居客':
        # 安居客headers
        headers = {
            'Host': 'oyster.58.com',
            'Accept': '*/*',
            'Accept-Encoding': 'gzip, deflate, br, zstd',
            'Accept-Language': 'zh-CN,zh;q=0.9',
            'Cache-Control': 'max-age=0',
            'Connection': 'keep-alive',
            'Origin': 'https://gy.fang.anjuke.com',
            'Referer': 'https://gy.fang.anjuke.com/',
            'Sec-Ch-Ua': '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
            'Sec-Ch-Ua-Mobile': '?0',
            'Sec-Ch-Ua-Platform': '"Windows"',
            'Sec-Fetch-Dest': 'empty',
            'Sec-Fetch-Mode': 'cors',
            'Sec-Fetch-Site': 'cross-site',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36'
        }
        return headers
    return {'User-Agent': get_ua()}

def get_all_data(Year,City1):
    url_beike='https://gy.fang.ke.com/loupan/'
    url_anjuke='https://gy.fang.anjuke.com/loupan/all/'
    url_58='https://gy.58.com/xinfang/loupan/all/'
    count=0

    max_number=Get_Data(url_58,1,10,Year,City1,get_header('1'),webs='58同城')
    print(f'{url_58}：共爬取数据量：{max_number}')
    count+=max_number
    max_number=Get_Data(url_anjuke,1,9,Year,City1,get_header('安居客'),webs='安居客')
    print(f'{url_anjuke}：共爬取数据量：{max_number}')
    count+=max_number
    max_number = Get_Data(url_beike, 1, 29, Year, City1, get_header('贝壳'), webs='贝壳')
    print(f'{url_beike}：共爬取数据量：{max_number}')
    count += max_number
    return count
if __name__ == '__main__':
    Year='2025'
    City='贵阳'

    #爬取楼盘数据
    #get_all_data(Year,City)
    # 爬取楼盘数据

    #简单的数据清洗
    #Clean_Data(Year,City)
    #简单的数据清洗

    #数据可视化
    #Visual_Data(Year,City)
    #数据可视

    #楼盘推荐
    property_recommend.Recoomend_house()
    #楼盘推荐