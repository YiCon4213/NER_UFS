from itertools import count

import psycopg2
from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter

# from geopy.geocoders import GoogleV3

#   Purpose:   基于百度api实现地理编码
#   Author:    Shirley Lan
#   Date:      2024-2-4
#   Languages: Python

import requests
import pandas as pd

# 你的百度地图API密钥
baidu_api_key = 'xxxxxx'

# 读取CSV文件
csv_file_path = './xxxx.csv'
df = pd.read_csv(csv_file_path)
print('yes')
print(df)


# 定义一个函数，用于调用百度地图API获取地址的经纬度信息
def get_location_coordinates(address):
    url = f'http://api.map.baidu.com/geocoding/v3/?address={address}&output=json&ak={baidu_api_key}'
    response = requests.get(url)

    try:
        result = response.json()
    except requests.exceptions.JSONDecodeError as e:
        print(f'JSON解析错误: {e}')
        print(f'API返回的内容: {response.text}')
        return None, None

    if result['status'] == 0:
        location = result['result']['location']
        latitude = location.get('lat', None)
        longitude = location.get('lng', None)
        return latitude, longitude
    else:
        print(f'获取地址信息失败，错误代码：{result["status"]}')
        return None, None


# 遍历地址列，并调用API获取经纬度信息
df['Latitude'] = ''
df['Longitude'] = ''
n = 1
for index, row in df.iterrows():
    address = row['address']
    latitude, longitude = get_location_coordinates(address)
    df.at[index, 'Latitude'] = latitude
    df.at[index, 'Longitude'] = longitude
    n = n + 1
    print(str(n))

# 将结果保存到新的excel文件
output_csv_file = './xxxxx.xlsx'
df.to_excel(output_csv_file)

print(f'经纬度信息已保存到 {output_csv_file}')


if __name__ == '__main__':
    # 初始化地理编码器，给它起个名字
    geolocator = Nominatim(user_agent="geo_test")
    # 调用数据库连接
    conn = psycopg2.connect(database="weibo", user="postgres", password="xxxxx", host="localhost", port="xxxx")
    # 数据库连接成功
    print("Postgre connection successful")
    # # 使用cursor()方法创建一个游标对象
    cur = conn.cursor()
    # 加个请求延迟，每秒最多 1 次请求
    geocode = RateLimiter(geolocator.geocode, min_delay_seconds=1)
    # 地址转经纬度
    # location = geolocator.geocode("北京市天安门")
    # print(f"地址：{location.address}")
    # print(f"经纬度：({location.latitude}， {location.longitude})")
    # 经纬度写到数据库里面然后写到
    cur.execute("SELECT id, dz  FROM gz_ws ")
    rows = cur.fetchall()
    count =0
    for row in rows:
        row_id, dz = row
        print(dz)
        count += 1
        print(count)
        try:

            # 更新数据库内容
            location = geolocator.geocode(dz)
            latitude = location.latitude
            longitude = location.longitude
            cur.execute("UPDATE gz_ws SET latitude = %s,longitude = %s  WHERE id = %s", (latitude, longitude, row_id))
            # 提交事务
            conn.commit()

            # 打印影响的行数
            print(f"已删除 {cur.rowcount} 行数据")
        except Exception as e:
            # 捕获并打印异常
            print(f"操作失败: {e}")
            # 如果出错则回滚事务
            conn.rollback()
        finally:
            # 关闭游标和连接
            cur.close()
            conn.close()



#谷歌地图逆地理编码
# from geopy.geocoders import GoogleV3
# 用 Google Maps API，需要提供 API 密钥
# geolocator = GoogleV3(api_key=“你的API密钥”)
# 地址转经纬度
# location = geolocator.geocode(“上海外滩”)
# print(f“地址：{location.address}”)
# print(f“经纬度：({location.latitude}， {location.longitude})”)