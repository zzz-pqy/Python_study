import pandas as pd
from pyecharts.charts import WordCloud

from header_tools.get_ua import get_ua
import requests
import re
import time
import random
import numpy as np
from collections import OrderedDict
from bs4 import BeautifulSoup
import csv
#pyecharts 是echart的一种
from pyecharts import options as opts
#from pyecharts.charts import WordCloud,\
#    Page, Bar,Grid, Line,Page
import webbrowser as web
from sklearn.model_selection import train_test_split
from sklearn import tree
from sklearn.neighbors import KNeighborsRegressor,KNeighborsClassifier
from sklearn.svm import SVC
from sklearn import neural_network
from sklearn.metrics import accuracy_score


#解析基金的详细收益数据
def resolve_rank_info(data):
    rank_pages_data=[]#存放处理好的字典数据
    data=data.replace("[","").replace("]","").replace("\"","")

    for data_row in data.split(','):
        rank_info=OrderedDict()
        row_arr=data_row.split('|')

        if len(row_arr) > 16:  #
            # 获得每个星级的评分
            rank_info['基金代码'] = 'd' + row_arr[0]
            rank_info['基金名称'] = row_arr[1]
            rank_info['截止日期'] = row_arr[3]
            rank_info['单位净值'] = row_arr[4]
            rank_info['日增长率'] = row_arr[5]
            rank_info['近1周'] = row_arr[6]
            rank_info['近1月'] = row_arr[7]
            rank_info['近3月'] = row_arr[8]
            rank_info['近6月'] = row_arr[9]
            rank_info['近1年'] = row_arr[10]
            rank_info['近2年'] = row_arr[11]
            rank_info['近3年'] = row_arr[12]
            rank_info['今年来'] = row_arr[13]
            rank_info['成立来'] = row_arr[14]
            rank_info['起购金额'] = row_arr[-5]
            rank_info['原手续费'] = row_arr[-4]
            rank_info['现手续费'] = row_arr[-3]
            # 保存当前rank信息
            rank_pages_data.append(rank_info)
    return rank_pages_data
#解析基金的详细收益数据


#获得基金的原始数据
def get_rank_data(url,page_index,max_page,fund_type):
    #根据当前起始页面获取当前所有页面的基金数据
    try_cnt=1#尝试的次数
    rank_data=[]

    while page_index<max_page and try_cnt<3:#若当前起始页码小于总页数或者超时则退出
        #根据每页的数据条数确定起始下标
        new_url = url + '?ft=' + fund_type + '&sc=1n&st=desc&pi=' + str(page_index) + '&pn=100&fl=0&isab=1'
        print('正在爬取第{0}页数据：{1}'.format(page_index, new_url))
        response=requests.get(new_url,headers={'User-Agent':get_ua()},timeout=10)
        if len(response.text)>100:#如果成功爬取数据
            # 匹配数据并解析
            res_data = re.findall("\[{1}\S+\]{1}", response.text)[0]  # 获取data中的数据
            # 解析单页数据
            rank_pages_data=resolve_rank_info(res_data)
            rank_data.extend(rank_page_data for rank_page_data in rank_pages_data)
        else:
            try_cnt+=1
        page_index+=1
        #随机休眠1-3秒
        time.sleep(random.randint(3,5))

    df_rank_data=pd.DataFrame(rank_data)#将rank_data转换为dataframe对象

    print('爬取基金的总数量='+str(len(df_rank_data)))
    return df_rank_data
#获得基金的原始数据

#解析每个基金的详细信息
def resolve_rank_detail_info(fund_code,response):
    rank_detail_info=OrderedDict()#生成有序字典，保存相关信息
    soup=BeautifulSoup(response.text,'html.parser')
    rank_detail_info['基金代码']='d'+fund_code
    soup_div=soup.find_all('div',class_='bs_gl')[0]
    rank_detail_info['成立日期']=soup_div.find_all('label')[0].find_all('span')[0].get_text()
    rank_detail_info['基金经理']=soup_div.find_all('label')[1].find_all('a')[0].get_text()
    rank_detail_info['类型'] = soup_div.find_all('label')[2].find_all('span')[0].get_text()
    rank_detail_info['管理人'] = soup_div.find_all('label')[3].find_all('a')[0].get_text()
    rank_detail_info['资产规模'] = soup_div.find_all('label')[4].find_all('span')[0].get_text().replace("\r\n", "").replace(
        " ", "")
    return rank_detail_info
#解析每个基金的详细信息

#解析基金十大持仓数据
def resolve_position_info(fund_code,text):
    fund_position_data=[]#存储持仓信息“字典”
    res_data = re.findall(r'\"(.*)\"', text)[0]  # 获取标签的主题
    soup=BeautifulSoup(res_data,'html.parser')
    #print(soup.text)
    #最新季度和以往季度的class等信息不一样，要根据soup里面的内容，通过debug的模式，将其拷贝到txt文档里面查找
    # #最新季度
    # updata_data=soup.find_all('label',class_='right lab2 xq505')[0].find_all('font')[0].get_text()#注意顺序
    # soup_tbody = soup.find_all('table', class_='w782 comm tzxq')[0].find_all('tbody')[0]  # 获取tbody
    # # 最新季度

    #以往季度
    updata_data = soup.find_all('label', class_='right lab2 xq505')[0].find_all('font')[0].get_text()  # 注意顺序获取截止日期
    soup_tbody = soup.find_all('table', class_='w782 comm tzxq')[0].find_all('tbody')[0]  # 获取tbody
    #以往季度

    for soup_tr in soup_tbody.find_all('tr'):
        position_info=OrderedDict()
        position_info['基金代码'] = 'd' + fund_code
        # #最新季度
        # position_info['基金截至日期']=soup.find_all('font',class_='px12')[0].get_text()
        # position_info['持仓排序'] = soup_tr.find_all('td')[0].get_text()
        # position_info['持仓股票代码'] = 'd' + soup_tr.find_all('td')[1].find_all('a')[0].get_text()
        # position_info['持仓股票名称'] = soup_tr.find_all('td')[2].find_all('a')[0].get_text()
        # position_info['持仓股票最新价'] = soup_tr.find_all('td')[3].find_all('span')[0].get_text()
        # position_info['持仓股票涨跌幅'] = soup_tr.find_all('td')[4].find_all('span')[0].get_text()
        # position_info['持仓股票占比'] = soup_tr.find_all('td')[6].get_text()
        # position_info['持仓股票持股数'] = soup_tr.find_all('td')[7].get_text()
        # position_info['持仓股票持股市值'] = soup_tr.find_all('td')[8].get_text().replace(",", "")
        # # 最新季度

        # 前一季度
        position_info['基金截止日期'] = soup.find_all('font',class_='px12')[0].get_text()  # 为了新、旧季度的最大持仓文件的字段数量一致，后面好处理
        position_info['持仓排序'] = soup_tr.find_all('td')[0].get_text()  # 为了新、旧季度的最大持仓文件的字段数量一致，后面好处理
        position_info['持仓股票代码'] = 'd' + soup_tr.find_all('td')[1].find_all('a')[0].get_text()  ###
        position_info['持仓股票名称'] = soup_tr.find_all('td')[2].find_all('a')[0].get_text()  ###
        position_info['持仓股票最新价'] = 0  # 为了新、旧季度的最大持仓文件的字段数量一致，后面好处理
        position_info['持仓股票涨跌幅'] = 0  # 为了新、旧季度的最大持仓文件的字段数量一致，后面好处理
        position_info['持仓股票占比'] = soup_tr.find_all('td')[6].get_text()  ###
        position_info['持仓股票持股数'] = soup_tr.find_all('td')[7].get_text()  ####
        position_info['持仓股票持股市值'] = soup_tr.find_all('td')[8].get_text().replace(",", "")  #####
        #前一季度
        position_info['更新日期']=updata_data
        fund_position_data.append(position_info)
    return fund_position_data
#解析基金十大持仓数据

#尝试爬取失败的数据
def try_craw_info(fund_code,try_cnt):
    #尝试重新爬取上一轮未成功爬取的基金
    if try_cnt>3:
        return None,None
    try:
        #爬取页面，获得该基金的详细数据
        position_title_url = "http://fundf10.eastmoney.com/ccmx_" + str(fund_code[1:]) + ".html"
        print('第 {0} 次尝试，正在爬取基金 {1} 的详细数据中...'.format(try_cnt, fund_code[1:]))
        response_title = requests.get(url=position_title_url, headers={'User-Agent': get_ua()}, timeout=10)
        #爬取页面，获取该基金的持仓数据
        position_data_url = "http://fundf10.eastmoney.com/FundArchivesDatas.aspx?type=jjcc&code=" + \
                            str(fund_code[1:]) + "&topline=10&year=&month=&rt=" + str(random.uniform(0, 1))
        print('第 {0} 次尝试，正在爬取基金 {1} 的持仓情况中...'.format(try_cnt, fund_code[1:]))
        response_data = requests.get(url=position_data_url, headers={'User-Agent': get_ua()}, timeout=10)
        #解析基金的数据以及持仓数据
        rank_detail_info=resolve_rank_detail_info(fund_code[1:],response_title)
        fund_position_data=resolve_position_info(fund_code[1:],response_data.text)
        time.sleep(random.randint(2,4))
    except:
        time.sleep(random.randint(2*try_cnt,4*try_cnt))
        print("{0}基金数据爬取失败，请注意！".format(str(fund_code[1:])))
        rank_detail_info,fund_position_data=try_craw_info(fund_code,try_cnt+1)#递归调用
    return rank_detail_info,fund_position_data
#尝试爬取失败的数据

#获取基金详细的持仓数据
def get_position_data(data,rank):
    "筛选TOP基金数据"
    data=data.replace('',np.NaN,regex=True)
    data_notna=data.dropna(subset=['近1年'])#去除近1年的空值行，也即近1年收益率为空的基金
    data_notna=data_notna.reset_index(drop=True)#把原有的索引列去除，重置index
    data_notna['近1年']=data_notna['近1年'].astype(float)#为了按照收益率进行排序，所以将字符转换为数值
    data_sort=data_notna.sort_values(by='近1年',ascending=False)#按照降序进行排序
    data_sort.reset_index(inplace=True)#重置索引使其连续，并作用在前面的数据上
    data_rank=data_sort.iloc[0:rank-1,:]

    #爬取每个基金的数据
    rank_detail_data=[]#保存所有基金的字典（基金代码，成立日期，基金经理，类型，管理人，资产规模）
    position_data=[]#保存所有持仓的字典（基金代码，基金截至日期，持仓数据，持仓股票代码）

    error_funds_list=[]#保存错误信息
    count=1

    for row_index,data_row in data_rank.iterrows():
        fund_code=str(data_row['基金代码'])
        try:
            #爬取页面，获取该基金的详细数据
            position_title_url = "http://fundf10.eastmoney.com/ccmx_" + str(fund_code[1:]) + ".html"
            print('基金地址：' + position_title_url)
            # row_index索引从0开始取，故+1
            print('正在爬取第 {0}/{1} 个基金 {2} 的详细数据中...'.format(row_index + 1, len(data_rank), fund_code[1:]))
            response_title = requests.get(url=position_title_url, headers={'User-Agent': get_ua()}, timeout=10)

            # 解析基金的详细数据
            rank_detail_info=resolve_rank_detail_info(fund_code[1:],response_title)
            rank_detail_data.append(rank_detail_info)

            #爬取页面，获取该基金的持仓数据
            position_data_url = "http://fundf10.eastmoney.com/FundArchivesDatas.aspx?type=jjcc&code=" + \
            str(fund_code[1:]) + "&topline=10&year=2024&month=&rt=" + str(random.uniform(0, 1))
            print('正在爬取第 {0}/{1} 个基金 {2} 的持仓情况中...'.format(row_index + 1, len(data_rank), fund_code[1:]))
            # 解析基金的持仓情况
            print('持仓数据地址:'+position_data_url)
            response_data = requests.get(url=position_data_url, headers={'User-Agent': get_ua()}, timeout=10)
            fund_positions_data = resolve_position_info(fund_code[1:], response_data.text)
            # 保存数据
            position_data.extend(fund_position_data for fund_position_data in fund_positions_data)  # 追加写入获取到的多个持仓信息
            #break;
        except:
            error_funds_list.append(fund_code)#将爬取失败的基金代码加入错误列表
            print("{0}的持仓数据爬取失败，稍后再试！".format(str(fund_code[1:])))
            #进行休眠
            time.sleep(random.randint(2,4))
            #break;
        # 爬取失败的进行重试
    for fund_info in error_funds_list:
        rank_detail_data_try, position_data_try = try_craw_info(fund_info, 1)
        if rank_detail_data_try != None:
            # 保存数据
            rank_detail_data.append(rank_detail_data_try)
            position_data.extend(fund_position_data for fund_position_data in position_data_try)
    df_rank_detail_data = pd.DataFrame(rank_detail_data)  # 保存基金详细信息
    df_position_data = pd.DataFrame(position_data)  # 保存基金持仓信息

    return df_rank_detail_data, df_position_data
#获取基金详细的持仓数据

#爬取数据
def Get_Data(url,page_index,max_page,fund_type,max_rank,Year,Quarterly):
    Rate_return_Origin_Data_Path = '基金数据分析/数据清洗前/' + Year + '年' + fund_type + '型基金近一年高收益率基金的收益详情-' + '.csv'
    Position_Top_Origin_Data_Path = '基金数据分析/数据清洗前/' + Year + '年' + fund_type + '型基金近一年高收益率基金的前十大持仓-' + Quarterly + '.csv'

    #获得详细的季度、年的收益情况
    df_rank_data=get_rank_data(url,page_index,max_page,fund_type)
    # 获得详细的季度、年的收益情况

    #得到TOP的基金数据
    max_rank=300 if int(len(df_rank_data)/100)>3 else 100
    # 得到TOP的基金数据

    #获得基金详细信息和持仓数据
    df_rank_detail_data,df_position_data=get_position_data(df_rank_data,max_rank)
    # 获得基金详细信息和持仓数据

    #合并收益数据和持仓详情数据
    df_rank_data=df_rank_data.merge(df_rank_detail_data,on='基金代码',how='outer')

    df_rank_data=df_rank_data.fillna('--')
    #

    #保存爬取的数据
    df_rank_data.to_csv(str(Rate_return_Origin_Data_Path),encoding='utf_8_sig',index=False)
    df_position_data.to_csv(str(Position_Top_Origin_Data_Path),encoding='utf_8_sig',index=False)

    print("数据爬取完成！")

    return max_rank
#爬取数据

#数据清洗
def Clean_Data(Year,fund_type,max_rank,Quarterly,Rate_return_top_number):
    Rate_Return_Top_number_Path='基金数据分析/数据清洗后/'+Year+'年'+fund_type+'近一年偏股型收益率'+Quarterly+'.csv'
    Position_Top_Origin_Data_Path = '基金数据分析/数据清洗前/' + Year + '年' + fund_type + '型基金近一年高收益率基金的' + '前十大持仓-' + Quarterly + '.csv'
    Position_Top_Clean_Data_Path = '基金数据分析/数据清洗后/' + Year + '年' + fund_type + '型基金近一年高收益率基金的' + '前十大持仓-' + Quarterly + '.csv'
    Rate_Return_Origin_Data_Path = '基金数据分析/数据清洗前/' + Year + '年' + fund_type + '型基金近一年高收益率基金的收益详情-' + '.csv'
    Rate_Return_Clean_Data_Path = '基金数据分析/数据清洗后/' + Year + '年' + fund_type + '型基金近一年高收益率基金的收益详情-' + '.csv'
    Rate_Return_Top_Data_Path = '基金数据分析/数据清洗后/' + Year + '年' + '近一年偏股型收益率Top' + '.csv'

    df_gp=pd.read_csv(Position_Top_Origin_Data_Path)
    df_gp.head()#试试改行注释掉
    df_gp.to_csv(Position_Top_Clean_Data_Path,sep=',',index=False,header=True,encoding='utf_8_sig')

    #因为要分析近一年来股票型基金手艺，故将近一年收益率为空的删除
    df=pd.read_csv(Rate_Return_Origin_Data_Path)
    df1=df.dropna(axis=0,subset=['近1年'])#为什么可以直接用方法

    #将资产规模中数字提出
    df1['size']=df1['资产规模'].apply(lambda  x:x.split('亿')[0])#xx亿，0：xx
    df1.head(Rate_return_top_number)

    df_gp=df1.drop(index=[5,6])
    df_gp.to_csv(Rate_Return_Clean_Data_Path,sep=',',index=False,header=True,encoding='utf_8_sig')

    df_gp10=df_gp.head(Rate_return_top_number)
    df_gp10.to_csv(Rate_Return_Top_Data_Path, sep=',', index=False, header=True, encoding='utf_8_sig')
#数据清洗

#数据处理
def Data_Process_mutil_Quarterly(Year1,Year2,Position_Area):
    wd1=Data_Process_Single_Quarterly(Year1,Quarterly4,Position_Area)
    wd2=Data_Process_Single_Quarterly(Year2,Quarterly1,Position_Area)

    #合并季度之间持有重股票的基金总数

    Quarterly1_Stock_name_and_Position_number=pd.read_csv('基金数据分析/处理数据/'+Year1+'年'+Quarterly4+'重仓前10大股票基金持有家数统计.csv')
    Quarterly2_Stock_name_and_Position_number=pd.read_csv('基金数据分析/处理数据/'+Year2+'年'+Quarterly1+'重仓前10大股票基金持有家数统计.csv')

    Compare_Quarterlys_Position_number=pd.DataFrame(columns=['股票名称',Quarterly4+'基金持有家数',Quarterly1+'基金持有家数'])

    Compare_Quarterlys_Position_number.to_csv('基金数据分析/处理数据/' + '连续二季度股票持有的基金持有家数' + Position_Area + '-' + Quarterly4 + '与' + Quarterly1 + '.csv',encoding='utf-8-sig', index=False)

    #合并季度之间持有重股票的基金总数

    Quarterly1_Stock_name=[]
    Quarterly2_Stock_name=[]

    for i in range(len(Quarterly1_Stock_name_and_Position_number)):
        Quarterly1_Stock_name.append(Quarterly1_Stock_name_and_Position_number.iloc[i,0])
    for i in range(len(Quarterly2_Stock_name_and_Position_number)):
        Quarterly2_Stock_name.append(Quarterly2_Stock_name_and_Position_number.iloc[i,0])

    #连续季度的股票名称取并集
    Compare_Quarterlys_Position_number_Stock_name=Quarterly1_Stock_name+Quarterly2_Stock_name

    #去掉重复股票名称
    Compare_Quarterlys_Position_number_Stock_name=np.unique(Compare_Quarterlys_Position_number_Stock_name)

    for i in range(len(Compare_Quarterlys_Position_number_Stock_name)):
        Compare_Quarterlys_Position_number.loc[Compare_Quarterlys_Position_number.shape[0]+1]={
            '股票名称':Compare_Quarterlys_Position_number_Stock_name[i],Quarterly4+'基金持有家数':0,Quarterly1+'基金持有家数':0
        }

    for i in range(len(Compare_Quarterlys_Position_number)):
        for k in range(len(Quarterly1_Stock_name_and_Position_number)):
            if(Compare_Quarterlys_Position_number.iloc[i,0]==Quarterly1_Stock_name_and_Position_number.iloc[k,0]):
                Compare_Quarterlys_Position_number.iloc[i,1]=Quarterly1_Stock_name_and_Position_number.iloc[k,1]
                Compare_Quarterlys_Position_number.iloc[i,2]=Quarterly1_Stock_name_and_Position_number.iloc[k,2]
                break
    #i,k不是局部变量吗？？？
    i,k=0,0
    for i in range(len(Compare_Quarterlys_Position_number)):
        for k in range(len(Quarterly2_Stock_name_and_Position_number)):
            if(Compare_Quarterlys_Position_number.iloc[i,0]==Quarterly2_Stock_name_and_Position_number.iloc[k,0]):
                Compare_Quarterlys_Position_number.iloc[i,1]=Quarterly1_Stock_name_and_Position_number.iloc[k,1]
                Compare_Quarterlys_Position_number.iloc[i,2]=Quarterly2_Stock_name_and_Position_number.iloc[k,1]
                break

    #写合并连续季度基金总数的csv文件
    Compare_Quarterlys_Position_number.sort_values(Quarterly1+'基金持有家数',inplace=True)
    Compare_Quarterlys_Position_number.to_csv(
        '基金数据分析/处理数据/' + '连续二季度股票持有的基金持有家数' + Position_Area + '-' + Quarterly4 + '与' + Quarterly1 + '.csv',
        encoding='utf-8-sig', index=False)
    # 建立连续季度合并之间的csv文件
    # 合并季度之间持有重仓股票的基金总数

    # 合并季度之间的各个基金持仓股票持股总市值
    Quarterly2_Stock_name_and_market_value = pd.read_csv(
        '基金数据分析/处理数据/' + Year1 + '年' + Quarterly4 + '各个基金持仓股票持股总市值.csv')
    Quarterly3_Stock_name_and_market_value = pd.read_csv(
        '基金数据分析/处理数据/' + Year2 + '年' + Quarterly1 + '各个基金持仓股票持股总市值.csv')

    Compare_Quarterlys_market_value = pd.DataFrame(
        columns=['股票名称', Quarterly4 + '各个基金持仓股票持股总市值', Quarterly1 + '各个基金持仓股票持股总市值'])

    Quarterly2_Stock_name = []
    for i in range(len(Quarterly2_Stock_name_and_market_value)):
        Quarterly2_Stock_name.append(Quarterly2_Stock_name_and_market_value.iloc[i, 0])
    Quarterly3_Stock_name = []
    for i in range(len(Quarterly3_Stock_name_and_market_value)):
        Quarterly3_Stock_name.append(Quarterly3_Stock_name_and_market_value.iloc[i, 0])

    # 相邻季度的股票名称取并集
    # 删除列表中重复的元素
    Quarterly2_Stock_name_set = Deleter(Quarterly2_Stock_name)
    Quarterly3_Stock_name_set = Deleter(Quarterly3_Stock_name)
    # 删除列表中重复的元素

    Compare_Quarterlys_market_value_Stock_name = Deleter(
        Quarterly2_Stock_name_set + Quarterly3_Stock_name_set)
    # 写相邻季度比较文件的“股票名称”字段
    for i in range(len(Compare_Quarterlys_market_value_Stock_name)):
        Compare_Quarterlys_market_value.loc[Compare_Quarterlys_market_value.shape[0] + 1] = {
            '股票名称': Compare_Quarterlys_market_value_Stock_name[i], Quarterly4 + '各个基金持仓股票持股总市值': 0,
            Quarterly1 + '各个基金持仓股票持股总市值': 0}

    for i in range(len(Compare_Quarterlys_market_value)):
        for j in range(len(Quarterly2_Stock_name_and_market_value)):
            if (Compare_Quarterlys_market_value.iloc[i, 0] == Quarterly2_Stock_name_and_market_value.iloc[j, 0]):
                Compare_Quarterlys_market_value.iloc[i, 1] = round(
                    Quarterly2_Stock_name_and_market_value.iloc[j, 1])
                break
        j = 0
        for j in range(len(Quarterly3_Stock_name_and_market_value)):
            if (Compare_Quarterlys_market_value.iloc[i, 0] == Quarterly3_Stock_name_and_market_value.iloc[j, 0]):
                Compare_Quarterlys_market_value.iloc[i, 2] = round(
                    Quarterly3_Stock_name_and_market_value.iloc[j, 1])
                break

    # 建立季度之间比较数据的csv文件
    Compare_Quarterlys_market_value.sort_values(Quarterly4 + '各个基金持仓股票持股总市值',
                                                inplace=True)  # 按照第一季度各个基金持仓股票持股总市值
    Compare_Quarterlys_market_value.to_csv(
        '基金数据分析/处理数据/' + '连续二季度各个基金持仓股票持股总市值' + Position_Area + '-' + Quarterly4 + '与' + Quarterly1 + '.csv',
        encoding='utf-8-sig', index=False)
    # 合并季度之间的各个基金持仓股票持股总市值

    return wd1,wd2
#数据处理

def Data_Process_Single_Quarterly(Year,Quarterly,Position_Area):
    Position_Top_Clean_Data_Path = '基金数据分析/数据清洗后/' + Year + '年' + fund_type + '型基金近一年高收益率基金的' + '前十大持仓-' + Quarterly + '.csv'
    Rate_Return_Top_Data_Path = '基金数据分析/数据清洗后/' + Year + '年' + '近一年偏股型收益率Top' + '.csv'

    #获取基金代码(排名前几名的)
    Fund_code=[]
    with open(Rate_Return_Top_Data_Path,encoding='utf-8') as f:#为什么不是utf_8_sig
        #创建一个阅读器，将f传给csv_reader
        reader=csv.reader(f)#字段0不需要
        header_row=next(reader)#让指针指向下一行

        for row in reader:
            Fund_code.append(row[0])
    f.close()

    Stock_name=[]
    Stock_name_and_Position_number=[]

    with open(Position_Top_Clean_Data_Path,encoding='utf-8') as f:
        reader=csv.reader(f)
        header_row=next(reader)

        for row in reader:
            if(row[0] in Fund_code):
                Stock_name.append(row[4])
    f.close()

    #删除列表中重复的元素
    Stock_name_set=Deleter(Stock_name)

    Stock_cloud=[]#进行可视化
    Finally_Stock_name=[]

    for item in Stock_name_set:
        #有问题：Stock_cloud.append(item,Stock_name.count(item))
        Stock_cloud_element = []
        Stock_cloud_element.append(item)
        Stock_cloud_element.append(Stock_name.count(item))
        Stock_cloud.append(Stock_cloud_element)

        temp={'股票名称':str(item),'基金持有家数':Stock_name.count(item)}
        Stock_name_and_Position_number.append(temp)

        Finally_Stock_name.append(item)#为了按季度写各个基金持仓前10大股票总的市值
    wd = wordcloud_base(Stock_cloud, Rate_return_top_number,Position_Area, Year, Quarterly)
    wd.render('基金数据分析/可视化结果/' + Year + '年' + '收益率前' + str(Rate_return_top_number)
                  + '大基金的' + Position_Area + '持仓-' + Quarterly + '.html')
    web.open_new_tab('基金数据分析\可视化结果\\' + Year + '年' + '收益率前' + str(Rate_return_top_number)
                      + '大基金的' + Position_Area + '持仓-' + Quarterly + '.html')
        # 按季度获取股票的持有家数及其词云

    #按季度计算基金持仓前10大股票的总市值
    Stock_market_value=[]
    Position_Top_Clean_Data=pd.read_csv(Position_Top_Clean_Data_Path)#收益率排名靠前的10大持仓
    for i in range(len(Finally_Stock_name)):
        Stock_market_value_temp=0
        for j in range(len(Position_Top_Clean_Data)):
            if(Finally_Stock_name[i]==Position_Top_Clean_Data.iloc[j,4]):
                #源代码：Stock_market_value_temp=Stock_market_value_temp+float(str(Position_Top_Clean_Data_Path.iloc[j,9]).replace((',','')))
                Stock_market_value_temp=Stock_market_value_temp+float(str(Position_Top_Clean_Data.iloc[j,9]).replace(',',''))
                # 字段名不一致：header中定义的列名是'各个基金持仓股票持股总市值'（注意中间有总 字），但实际数据
                # Stock_market_value中的字典键名是 '各个基金持仓股票持股市值'（缺少总字），导致字段不匹配。
                # DictWriter的严格校验机制：csv.DictWriter要求数据的字典键必须完全匹配fieldnames中的列名，否则会抛出此错误。
                temp={'股票名称':Finally_Stock_name[i],'各个基金持仓股票持股总市值':Stock_market_value_temp}
                #源代码 temp={'股票名称':Finally_Stock_name[i],'各个基金持仓股票持股市值':Stock_market_value_temp}
        #if Stock_market_value_temp!=0:这句为什么删了
        Stock_market_value.append(temp)
    #按季度计算基金持仓前10大股票的总市值

    # 获取收益率
    Rate_return_top_data = pd.read_csv(Rate_Return_Top_Data_Path)  # 收率靠前的基金
    Rate_return_top_and_front_data = Rate_return_top_data.head(40)  # 进一步的减小范围
    Rate_return_top_and_front_data_only = []
    for i in range(len(Rate_return_top_and_front_data)):
        temp = {'基金名称': Rate_return_top_and_front_data.iloc[i, 1],
                '收益率': Rate_return_top_and_front_data.iloc[i, 9]}
        Rate_return_top_and_front_data_only.append(temp)
    # 获取收益率

    #按季度写10大重仓股票的基金数量
    header=['股票名称','基金持有家数']
    #没有文件将自动创建
    with open('基金数据分析/处理数据/'+Year+'年'+Quarterly+'重仓前10大股票基金持有家数统计.csv','w',newline='',encoding='utf-8-sig') as f:
        write=csv.DictWriter(f,fieldnames=header)
        write.writeheader() #写入列名
        write.writerows(Stock_name_and_Position_number)   #逐行写入
    f.close()
    #按季度写10大重仓股票的基金数量

    # 按季度写十大重仓股票的持仓市值
    header = ['股票名称', '各个基金持仓股票持股总市值']  # 数据列名
    with open('基金数据分析/处理数据/' + Year + '年' + Quarterly + '各个基金持仓股票持股总市值.csv', 'w',
              newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=header)  # 提前预览列名，当下面代码写入数据时，会将其一一对应。
        writer.writeheader()  # 写入列名
        writer.writerows(Stock_market_value)
    f.close()
    # 按季度写十大重仓股票的持仓市值

    # 按季度写收益排名200名的基金
    header = ['基金名称', '收益率']  # 数据列名
    with open('基金数据分析/处理数据/' + Year + '年' + Quarterly + '基金收益率前200.csv', 'w',
              newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=header)  # 提前预览列名，当下面代码写入数据时，会将其一一对应。
        writer.writeheader()  # 写入列名
        writer.writerows(Rate_return_top_and_front_data_only)
    f.close()
    # 按季度写收益排名200名的基金
    return wd

#删除列表中重复的元素
def Deleter(list):
    temp_list=[]
    for one in list:
        if one not in temp_list:
            temp_list.append(one)
    return temp_list
# 删除列表中重复的元素

#数据词云可视化
def wordcloud_base(words,Rate_return_top_number,Position_Area,Year,Quarterly) -> WordCloud:
    c = (
        WordCloud()
        .add("", words, word_size_range=[10,60])
        .set_global_opts(title_opts=opts.TitleOpts(title=Year+"年收益率前"+str(Rate_return_top_number)+'大基金的'+Position_Area+'持仓-'+Quarterly))
    )
    return c
#数据词云可视化


#添加标签
def Get_Stock_Label():
        import akshare as ak

        #获取股票历史数据
        Stock_Data = pd.read_csv('基金数据分析/处理数据/' + '股票对应的基金持有家数和总市值.csv')
        Stock_Data[Quarterly4+'股票的流通市值']='0'
        Stock_Data[Quarterly1 + '股票的流通市值'] = '0'
        Stock_Data['标签']=0#添加标签列

        #取出股票代码
        Top_Position_Quarterly4 = pd.read_csv(
            '基金数据分析/数据清洗后/' + Year1 + '年' + fund_type + '型基金近一年高收益率基金的' + '前十大持仓-' + Quarterly4 + '.csv')
        Top_Position_Quarterly1 = pd.read_csv(
            '基金数据分析/数据清洗后/' + Year2 + '年' + fund_type + '型基金近一年高收益率基金的' + '前十大持仓-' + Quarterly1 + '.csv')

        for i in range(len(Stock_Data)):
            Flag =False
            Stock_code=[]
            for j in range(len(Top_Position_Quarterly4)):
                if Stock_Data.iloc[i,0]==Top_Position_Quarterly4.iloc[j,4]:
                    Stock_code=Top_Position_Quarterly4.iloc[j,3][1:]
                    if (Stock_code[0:1]=='6'):
                        Stock_code='sh'+Stock_code
                    if (Stock_code[0:1]=='00'):
                        Stock_code='sz'+Stock_code
                    Flag=True
                    break;
                if Stock_Data.iloc[i,0]==Top_Position_Quarterly1.iloc[j,4]:
                    Stock_code=Top_Position_Quarterly1.iloc[j,3][1:]
                    if (Stock_code[0:1]=='6'):
                        Stock_code='sh'+Stock_code
                    if (Stock_code[0:1]=='00'):
                        Stock_code='sz'+Stock_code
                    Flag=True
                    break;
            if ((Flag == True) and ((str(Stock_code[2:3]) == '6') or (str(Stock_code[2:4]) == '00')) and (
                    len(Stock_code) == 8)):  # 找到对应的股票代码
                try:
                    History_data = ak.stock_zh_a_daily(symbol=str(Stock_code), start_date='20240805',
                                                       end_date='20241005', adjust='qfq')

                    # print(History_data)
                except:
                    print("部分股票的价格数据未爬取！")

                if (len(History_data) > 141):  # 这个值设置要小心
                    Price1 = History_data.iloc[0, 4]
                    Outstanding_share1 = History_data.iloc[0, 6]
                    Stock_Data.iloc[i, 5] = round(Price1 * Outstanding_share1 * 0.00000001)  # 股票流通市值

                    Price2 = History_data.iloc[58, 4]
                    Outstanding_share2 = History_data.iloc[58, 6]
                    Stock_Data.iloc[i, 6] = round(Price2 * Outstanding_share2 * 0.00000001)  # 股票流通市值

                    begin_price = History_data.iloc[118, 4]
                    end_price = History_data.iloc[141, 4]  # 第二季度开始的20个交易日的情况

                    if (float(end_price) >= 1.2 * float(begin_price)):
                        Stock_Data.iloc[i, 7] = 1  # 优
                    if ((float(end_price) >= (1.1 * float(begin_price))) and (
                            float(end_price) < (1.2 * float(begin_price)))):
                        Stock_Data.iloc[i, 7] = 2  # 良
                    if ((float(end_price) >= (0.85 * float(begin_price))) and (
                            float(end_price) < (1.1 * float(begin_price)))):
                        Stock_Data.iloc[i, 7] = 3  # 中
                    if (float(end_price) < (0.85 * float(begin_price))):
                        Stock_Data.iloc[i, 7] = 4  # 差

        Stock_Data_new = pd.DataFrame(
            columns=['股票名称', Quarterly4 + '基金持有家数', Quarterly1 + '基金持有家数',
                     Quarterly4 + '各个基金持仓股票持股总市值', Quarterly1 + '各个基金持仓股票持股总市值',
                     Quarterly4 + '股票流通市值', Quarterly1 + '股票流通市值', '标签'])
        for i in range(len(Stock_Data)):
            if (Stock_Data.iloc[i, 7] != '0'):  # 其实Stock_Data.iloc[i, 7] =='0'意味着Stock_Data.iloc[i, 8] =='0'，两者等价
                Stock_Data_new.loc[Stock_Data_new.shape[0] + 1] = {
                    '股票名称': Stock_Data.iloc[i, 0],
                    Quarterly4 + '基金持有家数': Stock_Data.iloc[i, 1],
                    Quarterly1 + '基金持有家数': Stock_Data.iloc[i, 2],
                    Quarterly4 + '各个基金持仓股票持股总市值': Stock_Data.iloc[i, 3],
                    Quarterly1 + '各个基金持仓股票持股总市值': Stock_Data.iloc[i, 4],
                    Quarterly4 + '股票流通市值': Stock_Data.iloc[i, 5],
                    Quarterly1 + '股票流通市值': Stock_Data.iloc[i, 6],
                    '标签': Stock_Data.iloc[i, 7]}
        Stock_Data_new.to_csv('基金数据分析/处理数据/' + '股票对应的基金持有家数和总市值和股票市值及标签.csv',
                              encoding='utf-8-sig', index=False)
        print("标注完毕！")
# 添加标签


#融合基金持仓和股票市值，并进行标签化，为下一步的训练提供数据
def Merge_Position_and_market(Position_Area,Quarterly1,Quarterly4):
    Compare_Quarterlys_market_value_Stock_name = pd.read_csv('基金数据分析/处理数据/' + '连续二季度各个基金持仓股票持股总市值' + Position_Area + '-' + Quarterly4 + '与' + Quarterly1+ '.csv')
    Compare_Quarterlys_Position_number= pd.read_csv('基金数据分析/处理数据/' + '连续二季度股票持有的基金持有家数' + Position_Area + '-' + Quarterly4 + '与' + Quarterly1+'.csv')

    Merge_Position_and_market_value=[]
    for i in range(len(Compare_Quarterlys_Position_number)):
        for j in range(len(Compare_Quarterlys_market_value_Stock_name)):
            if(Compare_Quarterlys_Position_number.iloc[i,0]==Compare_Quarterlys_market_value_Stock_name.iloc[j,0]):#股票名称相等
                temp = {'股票名称': Compare_Quarterlys_Position_number.iloc[i, 0],
                        Quarterly4 + '基金持有家数': Compare_Quarterlys_Position_number.iloc[i, 1],
                        Quarterly1 + '基金持有家数': Compare_Quarterlys_Position_number.iloc[i, 2],
                        Quarterly4 + '各个基金持仓股票持股总市值': Compare_Quarterlys_market_value_Stock_name.iloc[j, 1],
                        Quarterly1 + '各个基金持仓股票持股总市值': Compare_Quarterlys_market_value_Stock_name.iloc[j, 2],
                        }
                Merge_Position_and_market_value.append(temp)
            break

    #持有股票的基金数量及对于的市值
        header = ['股票名称', Quarterly4 + '基金持有家数',
                  Quarterly1 + '基金持有家数', Quarterly4 + '各个基金持仓股票持股总市值',
                  Quarterly1 + '各个基金持仓股票持股总市值']  # 数据列名
        with open('基金数据分析/处理数据/' + '股票对应的基金持有家数和总市值.csv', 'w', newline='',
                  encoding='utf-8-sig') as f:
            writer = csv.DictWriter(f, fieldnames=header)  # 提前预览列名，当下面代码写入数据时，会将其一一对应。
            writer.writeheader()  # 写入列名
            writer.writerows(Merge_Position_and_market_value)
        f.close()
    # 持有股票的基金数量及对应的市值

    #添加标签
    Get_Stock_Label()
    # 添加标签

# 融合基金持仓和股票市值，并进行标签化，为下一步的训练提供数据

def Recommend_Stock_ML(Front_Quarterly,Back_Quarterly):
    Train_data=[]
    Train_target=[]
    Recommend_Stock_name=[]
    Train_Data = pd.read_csv('基金数据分析/处理数据/' + '股票对应的基金持有家数和总市值和股票市值及标签.csv')

    #划分训练集和验证集
    for i in range(len(Train_Data)):
        Feature_teamp=[Train_Data.iloc[i,1],Train_Data.iloc[i,2],Train_Data.iloc[i,3],Train_Data.iloc[i,4],Train_Data.iloc[i,5],Train_Data.iloc[i,6]]
        Labels_temp=Train_Data.iloc[i,7]

        Train_data.append(Feature_teamp)
        Train_target.append(Labels_temp)

    Train_X, Vertify_X, Train_Y, Vertify_Y = train_test_split(
        Train_data, Train_target, test_size=0.2, random_state=5
    )

    #决策树
    Tree =tree.DecisionTreeClassifier()
    clf_Tree=Tree.fit(Train_X,Train_Y)
    Predict_Result_Tree=clf_Tree.predict(Vertify_X)
    print('决策树训练完毕')
    #决策树

    # KNN方法
    KNN = KNeighborsClassifier()
    clf_KNN = KNN.fit(Train_X, Train_Y)
    Predict_Result_KNN = clf_KNN.predict(Vertify_X)
    print('KNN方法训练完毕！')
    # KNN方法

    # SVM方法
    SVM = SVC(kernel='linear')
    clf_SVM = SVM.fit(Train_X, Train_Y)
    Predict_Result_SVM = clf_SVM.predict(Vertify_X)
    print('SVM方法训练完毕！')
    # SVM方法

    # CNN方法
    mlp = neural_network.MLPClassifier(hidden_layer_sizes=(10, 20),
                                       # 隐藏层,（10,20）指的是隐藏层层数+每层单元数,（10,20）:测试准确率 0.6470588235294118,该值相对较好，当然这个与数据划分方式也有关系,也就是说结果会发生变化
                                       activation='relu',  # 激活函数
                                       solver='adam',
                                       alpha=0.0001,  # 正则化项系数
                                       batch_size='auto',
                                       learning_rate='constant',  # 学习率
                                       learning_rate_init=0.001,
                                       power_t=0.5,
                                       max_iter=200,  # 迭代次数
                                       tol=1e-4)
    clf_CNN = mlp.fit(Train_X, Train_Y)
    Predict_Result_CNN = clf_CNN.predict(Vertify_X)
    print('CNN方法训练完毕！')
    # CNN方法

    Predict_accuracy_score_all={
        'True':float(accuracy_score(Vertify_Y,Predict_Result_Tree)),
        'KNN':float(accuracy_score(Vertify_Y,Predict_Result_KNN)),
        'SVM':float(accuracy_score(Vertify_Y,Predict_Result_KNN)),
        'CNN':float(accuracy_score(Vertify_Y,Predict_Result_KNN))
    }

    Predict_accuracy_score_all_sort = sorted(Predict_accuracy_score_all.items(), key=lambda x: x[1],
                                             reverse=True)  # 按测试准确率排序，从小到大
    print('测试准确率排序', Predict_accuracy_score_all_sort)

    # 测试集和训练集一致
    Test_Data = pd.read_csv('基金数据分析/处理数据/' + '股票对应的基金持有家数和总市值和股票市值及标签.csv')
    for i in range(len(Test_Data)):
        Test_temp = [[Test_Data.iloc[i, 1], Test_Data.iloc[i, 2], Test_Data.iloc[i, 3],
                      Test_Data.iloc[i, 4], Test_Data.iloc[i, 5], Test_Data.iloc[i, 6]]]
        # 准确率前三的方法进行预测
        Predict_accuracy_score_temp = []
        for k in range(3):
            if Predict_accuracy_score_all_sort[k][0] == 'Tree':
                Predict_accuracy_score_temp.append(clf_Tree.predict(Test_temp))
            if Predict_accuracy_score_all_sort[k][0] == 'KNN':
                Predict_accuracy_score_temp.append(clf_KNN.predict(Test_temp))
            if Predict_accuracy_score_all_sort[k][0] == 'SVM':
                Predict_accuracy_score_temp.append(clf_SVM.predict(Test_temp))
            if Predict_accuracy_score_all_sort[k][0] == 'CNN':
                Predict_accuracy_score_temp.append(clf_CNN.predict(Test_temp))
        print(Predict_accuracy_score_temp[0][0], Predict_accuracy_score_temp[1][0], Predict_accuracy_score_temp[2][0])

        if (((str(Predict_accuracy_score_temp[0][0]) == '1'))
                and (((str(Predict_accuracy_score_temp[1][0]) == '1'))
                     and ((str(Predict_accuracy_score_temp[2][0]) == '1')))
                # and (Verify_Data.iloc[i, 4] <= Verify_Data.iloc[i, 5] <= Verify_Data.iloc[i, 6])):
                # if ((str(Predict_accuracy_score_temp[1][0]) == '1') and (str(Predict_accuracy_score_temp[2][0]) == '1')):
                # 自己的规则:季度之间资金量连续增加，同时第三季度的基金数最小（筹码集中），微笑曲线，右边部分更光滑，且第一季度基金持有数量10家以上
                or (((Test_Data.iloc[i, 1] >= Test_Data.iloc[i, 3]) or (
                        Test_Data.iloc[i, 2] >= Test_Data.iloc[i, 3]))
                    and ((Test_Data.iloc[i, 4] <= Test_Data.iloc[i, 5] <= Test_Data.iloc[i, 6]) and (
                                Test_Data.iloc[i, 1] >= 10)))):
            temp = {'股票名称': Test_Data.iloc[i, 0],
                    Quarterly1 + '基金持有家数': Test_Data.iloc[i, 1],
                    Quarterly4 + '基金持有家数': Test_Data.iloc[i, 2],
                    Quarterly1 + '各个基金持仓股票持股总市值': Test_Data.iloc[i, 3],
                    Quarterly4 + '各个基金持仓股票持股总市值': Test_Data.iloc[i, 4],
                    Quarterly1 + '股票流通市值': Test_Data.iloc[i, 5],
                    Quarterly4 + '股票流通市值': Test_Data.iloc[i, 6],
                    '标签': Test_Data.iloc[i, 7]}
            Recommend_Stock_name.append(temp)
    print('利用机器学习与底部微笑方法推荐' + str(len(Recommend_Stock_name)) + '支股票!')
    # 写推荐文件文件及持有基金家数和市值
    header = ['股票名称', Quarterly1 + '基金持有家数', Quarterly4 + '基金持有家数',
              Quarterly1 + '各个基金持仓股票持股总市值', Quarterly4 + '各个基金持仓股票持股总市值',
              Quarterly1 + '股票流通市值', Quarterly4 + '股票流通市值', '标签']  # 数据列名
    with open('基金数据分析/处理数据/' + '最新推荐股票.csv', 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=header)  # 提前预览列名，当下面代码写入数据时，会将其一一对应。
        writer.writeheader()  # 写入列名
        writer.writerows(Recommend_Stock_name)
    # 划分训练集和验证集





#主函数
if __name__=='__main__':

    url = 'https://fundapi.eastmoney.com/fundtradenew.aspx'
    Year1='2024';Year2='2025';
    Quarterly1="第一季度";Quarterly4="第四季度"
    Front_Quarterly='第一季度';Back_Quarterly='第四季度'
    page_index=1;Rate_return_top_number=200;#收益率排名前200的基金
    max_page=2;max_rank=300;
    fund_type='gp';
    Position_Area='重仓股票前10名';
    #max_rank=Get_Data(url,page_index,max_page,fund_type,max_rank,Year1,Quarterly4)
    #max_rank = Get_Data(url, page_index, max_page, fund_type, max_rank, Year2, Quarterly1)#爬取数据是按照季度进行爬取，因为每个季度的网址不一致，所以分开调用

    #简单的数据清洗
    #Clean_Data(Year1,fund_type,max_rank,Quarterly4,Rate_return_top_number)
    #Clean_Data(Year2,fund_type,max_rank,Quarterly1,Rate_return_top_number)
    ##简单的数据清洗

    ##处理数据
    #wd1,wd2=Data_Process_mutil_Quarterly(Year1,Year2,Position_Area)
    ##处理数据

    #融合基金持仓和股票市值，并进行标签化，为下一步的训练提供数据
    #Merge_Position_and_market(Position_Area,Quarterly1,Quarterly4)
    # 融合基金持仓和股票市值，并进行标签化，为下一步的训练提供数据

    #推荐股票
    #Recommend_Stock_ML(Front_Quarterly,Back_Quarterly)
    #推荐股票




#主函数
