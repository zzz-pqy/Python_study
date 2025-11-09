import streamlit as st
import os
import pandas as pd
from pathlib import Path
import time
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
from visualize_py.price_area_visual import generate_price_area_plot
from visualize_py.price_senlinTZ_visual import price_senlin
from visualize_py.custer_choice_visual import real_estate_ml_analysis

# 其他导入保持不变...

# 设置当前工作目录为脚本所在目录
script_dir = Path(__file__).resolve().parent
os.chdir(script_dir)

# 创建必要的目录
DATA_DIR = Path("数据分析")
DATA_DIR.mkdir(exist_ok=True)
(DATA_DIR / "数据清洗前").mkdir(exist_ok=True, parents=True)
(DATA_DIR / "数据清洗后").mkdir(exist_ok=True, parents=True)
(DATA_DIR / "处理数据").mkdir(exist_ok=True, parents=True)
(DATA_DIR / "可视化结果").mkdir(exist_ok=True, parents=True)



# Windows系统使用微软雅黑
mpl.rcParams['font.sans-serif'] = ['Microsoft YaHei']
mpl.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题

#解析每一页的楼盘详细信息
def get_Property_info(response):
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

    # print(results)
    return results  # 返回包含所有楼盘信息的列表
#解析每一页的楼盘详细信息

#获得楼盘的原始数据
def crawl_pages(url,page_index,max_page):
    try_cnt=0
    Property_datas=[]
    while page_index<=max_page and try_cnt<=3:  #若当前起始页码小于总页数或者超时则退出
        new_url=f"{url}p{page_index}/"
        print('正在爬取第{0}页数据：{1}'.format(page_index, new_url))
        response = requests.get(new_url, headers={'User-Agent': get_ua()}, timeout=10)
        # print(response.text)
        if len(response.text)>3500:
            data_temp=[]
            data_temp=get_Property_info(response)
            # Property_datas.append(data_temp) 错误：会生成很多子列表，而不是合并成一个
            Property_datas.extend(data_temp)
            page_index+=1
        else:
            try_cnt += 1
        time.sleep(random.randint(3,5))
    df_Property_datas=pd.DataFrame(Property_datas)
    # print(df_Property_datas)


    print('爬取楼盘的总数量='+str(len(df_Property_datas)))
    return df_Property_datas
#获得楼盘的原始数据

#爬取数据

#爬取数据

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
    df2 = pd.read_csv(file2_path)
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

    # 数量标签格式设置
    def format_count_label(value):
        if value < 10:
            return f'\n{value}'  # 小数值换行显示
        return f'{value}'

    # 添加柱状图标签
    for bar in bars:
        height = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width() / 2,
                 height + 2,  # 垂直偏移
                 format_count_label(height),
                 ha='center',
                 va='bottom',
                 fontsize=10)

    # 轴参数配置
    ax1.set_ylim(0, max(df1['数量统计']) * 1.3)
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
    ax2.grid(axis='y', linestyle='--', alpha=0.4)
    ax2.set_xticks([])  # 隐藏x轴刻度

    # ------------------
    # 全局设置
    # ------------------
    plt.suptitle('贵阳各区房源数量与平均价格分析', y=0.95, fontsize=14)
    ax1.spines['top'].set_visible(False)
    ax2.spines['bottom'].set_visible(False)

    # 调整布局并保存
    plt.tight_layout()
    plt.savefig('数据分析/可视化结果/贵阳各区房源数量与平均价格分析.png', dpi=300, bbox_inches='tight')
    plt.show()
# 量价齐观—贵阳区域房市分析图谱

#简单数据清洗





#楼盘物业类型数据清洗
def Property_properties_Clean(Year,City):
    Origin_Data_Path = '数据分析/数据清洗前/' + Year + '年'+City+'楼盘数据' + '.csv'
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
    Origin_Data_Path = '数据分析/数据清洗前/' + Year + '年'+City+'楼盘数据' + '.csv'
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
    property_counts = df['物业类型'].value_counts()

    # 设置中文字体
    plt.rcParams['font.sans-serif'] = ['SimHei']
    plt.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题

    # 创建柱状图
    plt.figure(figsize=(10, 6))
    sns.barplot(
        x=property_counts.index,
        y=property_counts.values,
        palette="viridis"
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
def generate_property_tag_wordcloud(Year, City) -> WordCloud:
    Property_tags_Clean_Path = '数据分析/数据清洗后/' + Year+'年' + City + '楼盘标签统计' + '.csv'

    # 读取数据
    df = pd.read_csv(Property_tags_Clean_Path)

    # 提取所有标签列
    tag_columns = ['标签1', '标签2', '标签3', '标签4']
    all_tags = pd.Series(dtype=str)

    for col in tag_columns:
        if col in df.columns:
            all_tags = pd.concat([all_tags, df[col].dropna()])  # 合并所有标签列，去掉空值

    # 去除空字符串
    all_tags = all_tags[all_tags.str.strip() != '空']

    # 统计频率
    tag_counts = all_tags.value_counts().reset_index()
    tag_counts.columns = ['tag', 'count']

    # 转为元组列表
    tags = list(zip(tag_counts['tag'], tag_counts['count']))

    # 生成词云图
    c = (
        WordCloud()
        .add("", tags, word_size_range=[10, 60])
        .set_global_opts(
            title_opts=opts.TitleOpts(title=f"{Year}年{City}楼盘标签词云图")
        )
    )
    return c
#数据词云可视化


# 爬取数据（修改后）
def Get_Data(url, page_index, max_page, Year, City):
    """爬取数据并保存到CSV文件"""
    # 构建文件路径
    file_path = DATA_DIR / "数据清洗前" / f"{Year}年{City}楼盘数据.csv"
    file_path = file_path.resolve()

    print(f"数据将保存到: {file_path}")

    # 获取数据
    df_Property_datas = crawl_pages(url, page_index, max_page)
    max_Property = len(df_Property_datas)

    # 保存数据
    try:
        # 确保目录存在
        file_path.parent.mkdir(parents=True, exist_ok=True)

        # 如果文件已存在，尝试删除
        if file_path.exists():
            try:
                file_path.unlink()
                print(f"已删除旧文件: {file_path}")
                time.sleep(0.5)  # 等待文件系统更新
            except Exception as e:
                print(f"删除旧文件失败: {str(e)}")

        # 保存新文件
        df_Property_datas.to_csv(
            file_path,
            index=False,
            encoding='utf-8-sig',
            errors='ignore'
        )

        # 检查文件是否保存成功
        if not file_path.exists():
            raise FileNotFoundError("文件保存后未找到！")

        print(f"文件保存成功: {file_path}")
        file_size = file_path.stat().st_size
        print(f"文件大小: {file_size} 字节")

    except Exception as e:
        print(f"文件保存失败: {str(e)}")
        # 尝试保存到桌面作为备用
        desktop_path = Path.home() / "Desktop" / f"{Year}年{City}楼盘数据.csv"
        df_Property_datas.to_csv(desktop_path, index=False, encoding='utf-8-sig')
        print(f"已将数据保存到桌面: {desktop_path}")
        file_path = desktop_path

    return max_Property, str(file_path)


# 数据清洗函数（修改后）
def Clean_Data(Year, City):
    """执行数据清洗操作"""
    try:
        # 原始文件路径
        origin_path = DATA_DIR / "数据清洗前" / f"{Year}年{City}楼盘数据.csv"

        # 清洗后的文件路径
        local_price_Path = DATA_DIR / "数据清洗后" / f"{Year}年{City}区域房源及均价统计.csv"
        price_origion_path = DATA_DIR / "处理数据" / f"{Year}年{City}区域房源总数量及均价平均值统计.csv"
        origion_num_path = DATA_DIR / "处理数据" / f"{Year}年{City}区域房源总数量统计.csv"

        # 确保目录存在
        local_price_Path.parent.mkdir(parents=True, exist_ok=True)
        price_origion_path.parent.mkdir(parents=True, exist_ok=True)
        origion_num_path.parent.mkdir(parents=True, exist_ok=True)

        # 得到区域房源详细地址和均价统计
        notice1 = extract_price_columns(str(origin_path), str(local_price_Path))
        print(notice1)

        # 区域房源总数量及均价平均值统计
        notice2 = Clean_price_region(str(local_price_Path), str(price_origion_path))
        print(notice2)

        # 区域房源总数量统计
        notice3 = Clean_region_count(str(local_price_Path), str(origion_num_path))
        print(notice3)

        # 楼盘物业类型数据清洗
        Property_properties_Clean(Year, City)

        # 楼盘标签清洗
        Property_tags_Clean(Year, City)

        return True, "数据清洗完成"
    except Exception as e:
        return False, f"数据清洗失败: {str(e)}"


# 数据可视化函数（修改后）
def Visual_Data(Year, City):
    """执行数据可视化操作"""
    try:
        # 量价齐观—贵阳区域房市分析图谱
        region_price_visual()

        # 画出各区楼盘物业类型柱状图
        plot_property_properties_distribution(Year, City)

        # 数据词云可视化
        wordcloud = generate_property_tag_wordcloud(Year, City)
        wordcloud_path = DATA_DIR / "可视化结果" / f"{Year}{City}贵阳楼盘标签词云图.html"
        wordcloud.render(str(wordcloud_path))

        # 价格分布曲线和森林特征性
        price_senlin(Year, City)

        # 价格面积关系
        generate_price_area_plot(Year, City)

        # 聚类选择和区域聚类结果
        real_estate_ml_analysis(Year, City)

        return True, "数据可视化完成"
    except Exception as e:
        return False, f"数据可视化失败: {str(e)}"


# Streamlit主界面
def main():
    st.set_page_config(
        page_title="贵阳房地产数据分析平台",
        layout="wide",
        page_icon="🏠",
        initial_sidebar_state="expanded"
    )
    st.title("🏠 贵阳房地产数据分析平台")

    # 调试信息
    st.sidebar.subheader("系统信息")
    st.sidebar.write(f"脚本目录: {script_dir}")
    st.sidebar.write(f"当前工作目录: {os.getcwd()}")
    st.sidebar.write(f"数据目录: {DATA_DIR.resolve()}")

    # 初始化session state
    if 'crawled' not in st.session_state:
        st.session_state.crawled = False
    if 'cleaned' not in st.session_state:
        st.session_state.cleaned = False
    if 'visualized' not in st.session_state:
        st.session_state.visualized = False
    if 'saved_path' not in st.session_state:
        st.session_state.saved_path = ""

    # 侧边栏控制面板
    with st.sidebar:
        st.header("控制面板")
        Year = st.text_input("年份", "2025")
        City = st.text_input("城市", "贵阳")
        url = st.text_input("爬取URL", "https://gy.58.com/xinfang/loupan/all/")
        page_index = st.number_input("起始页码", 1, 100, 1)
        max_page = st.number_input("最大页码", 1, 100, 10)

        st.divider()

        # 爬取数据按钮
        if st.button("🚀 爬取数据", use_container_width=True):
            with st.spinner("数据爬取中，请稍候..."):
                try:
                    max_Property, saved_path = Get_Data(url, page_index, max_page, Year, City)
                    st.session_state.crawled = True
                    st.session_state.saved_path = saved_path

                    if Path(saved_path).exists():
                        file_size = Path(saved_path).stat().st_size
                        st.success(f"爬取完成! 共获取{max_Property}条数据")
                        st.info(f"文件位置: {saved_path}")
                        st.info(f"文件大小: {file_size} 字节")
                    else:
                        st.error(f"文件保存失败! 路径: {saved_path}")
                except Exception as e:
                    st.error(f"爬取过程中发生错误: {str(e)}")

        # 清洗数据按钮
        if st.button("🧹 清洗数据", use_container_width=True, disabled=not st.session_state.crawled):
            with st.spinner("数据清洗中..."):
                success, message = Clean_Data(Year, City)
                if success:
                    st.session_state.cleaned = True
                    st.success(message)
                else:
                    st.error(message)

        # 可视化按钮
        if st.button("📊 数据可视化", use_container_width=True, disabled=not st.session_state.cleaned):
            with st.spinner("生成可视化图表..."):
                success, message = Visual_Data(Year, City)
                if success:
                    st.session_state.visualized = True
                    st.success(message)
                else:
                    st.error(message)

    # 主显示区域
    if st.session_state.crawled:
        st.subheader("原始数据预览")
        try:
            if st.session_state.saved_path and Path(st.session_state.saved_path).exists():
                df = pd.read_csv(st.session_state.saved_path)
                st.dataframe(df.head())
            else:
                st.warning("未找到保存的文件或文件不存在")
        except Exception as e:
            st.warning(f"读取文件失败: {str(e)}")

    if st.session_state.cleaned:
        st.subheader("清洗后数据预览")
        try:
            file_path = DATA_DIR / "数据清洗后" / f"{Year}年{City}区域房源及均价统计.csv"
            if file_path.exists():
                df = pd.read_csv(file_path)
                st.dataframe(df.head())
            else:
                st.warning(f"清洗后数据文件未找到: {file_path}")
        except Exception as e:
            st.warning(f"读取清洗后数据失败: {str(e)}")

    # 在 main() 函数中找到可视化结果显示部分，修改为以下代码：
    if st.session_state.visualized:
        st.subheader("可视化结果")

        tabs = st.tabs(["量价分析", "物业分布", "标签词云", "价格特征"])

        with tabs[0]:
            st.header("贵阳各区房源数量与平均价格分析")
            img_path = DATA_DIR / "可视化结果" / "贵阳各区房源数量与平均价格分析.png"
            if img_path.exists():
                st.image(str(img_path))
            else:
                st.warning(f"图片未找到: {img_path}")

        with tabs[1]:
            st.header("楼盘物业类型分布")
            img_path = DATA_DIR / "可视化结果" / f"{Year}{City}物业类型分布.png"
            if img_path.exists():
                st.image(str(img_path))
            else:
                st.warning(f"图片未找到: {img_path}")

        with tabs[2]:
            st.header("楼盘标签词云")
            html_path = DATA_DIR / "可视化结果" / f"{Year}{City}贵阳楼盘标签词云图.html"
            if html_path.exists():
                with open(html_path, "r", encoding="utf-8") as f:
                    html_content = f.read()
                st.components.v1.html(html_content, height=500)
            else:
                st.warning(f"词云文件未找到: {html_path}")

        with tabs[3]:
            st.header("价格分布曲线")
            # 使用您提供的文件名格式
            img_path = DATA_DIR / "可视化结果" / f"{City}_价格分布.png"
            if img_path.exists():
                st.image(str(img_path))
            else:
                st.warning(f"图片未找到: {img_path}")

            st.header("随机森林特征重要性")
            img_path = DATA_DIR / "可视化结果" / f"{City}_随机森林特征重要性.png"
            if img_path.exists():
                st.image(str(img_path))
            else:
                st.warning(f"图片未找到: {img_path}")

            st.header("价格面积关系图")
            # 使用您提供的文件名格式
            img_path = DATA_DIR / "可视化结果" / f"{Year}年{City}房价与面积关系图.png"
            if img_path.exists():
                st.image(str(img_path))
            else:
                st.warning(f"图片未找到: {img_path}")


if __name__ == '__main__':
    main()