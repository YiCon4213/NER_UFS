import psycopg2
import json
import os
from psycopg2 import sql
# import pymysql
from datetime import datetime
# 1广州冲走gz_cz
# 2广州积水gz_js
# 3广州进水gz_jins
# 4广州排水gz_ps
# 5广州水浸gz_sj
# 6广州水涨gz_sz————
# 7广州水淹gz_sy————
# 8广州水灾gz_szai
# 9广州淹水gz_ys
# 10广州趟水gz_ts
# 11广州内涝gz_nl
# 12广州暴雨gz_by
# 13广州大雨gz_dy
# 14广州强降雨gz_qjy
# 15广州强降水gz_qjs
# 16广州台风gz_tf



# 遍历指定目录，收集所有以 .json 和 .jsonl 结尾的文件路径，返回一个列表。
def list_json_files(dir_path):
    file_list = []
    for fname in os.listdir(dir_path):
        # 获取文件的完整路径
        full_path = os.path.join(dir_path, fname)
        # 确保是文件（而不是子目录），并且后缀为 .json 或 .jsonl
        if os.path.isfile(full_path) and (fname.endswith('.json') or fname.endswith('.jsonl')):
            file_list.append(full_path)
    return file_list

# 创建表格（如果表不存在的话）
def create_table(connection, merged_table):
    with connection.cursor() as cursor:
        cursor.execute(sql.SQL("""
            CREATE TABLE IF NOT EXISTS public.{mt}
            (
                id bigint NOT NULL,
                content text COLLATE pg_catalog."default",
                created_at date,
                "username " text COLLATE pg_catalog."default",
                timee date,
                emd double precision,
                video text COLLATE pg_catalog."default",
                pic_urls json,
                type integer,
                loc_list text[] COLLATE pg_catalog."default",
                org_list text[] COLLATE pg_catalog."default",
                kjlist text[] COLLATE pg_catalog."default",
                CONSTRAINT {key} PRIMARY KEY (id)
            )
        """).format(mt=sql.Identifier(merged_table),
                    key=sql.Identifier(merged_table+"_pkey")))
        connection.commit()

# 读取JSON文件并插入数据
def process_json_file(file_path, connection,merged_table):
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            # 逐行解析JSON数据
            post_data = json.loads(line.strip())
            # 从json中提取需要的数据，这里并没有将可能有的地点信息提取出来
            try:
                post_id = int(post_data["_id"])
                created_at = datetime.strptime(post_data["created_at"], "%Y-%m-%d %H:%M:%S")
                content = post_data["content"]
                pic_urls = json.dumps(post_data.get("pic_urls", []))  # 将图片链接列表转换为JSON字符串
                user = post_data.get("user", None)
                user_nick_name = user["nick_name"]
                video = post_data.get("video", None)
            except KeyError as e:
                print(f"缺少字段: {e}, 跳过当前记录")
                continue
                # 插入数据到数据库
                # insert_data(connection, post_id, created_at, content, pic_urls, user_nick_name, video,merged_table)
            with connection.cursor() as cursor:
                cursor.execute(
                    sql.SQL("SELECT 1 FROM {mt} WHERE id = %s LIMIT 1")
                    .format(mt=sql.Identifier(merged_table)),
                    (post_id,)
                )
                if cursor.fetchone():
                    print(f"记录已存在，跳过ID: {post_id}")
                    continue  # 如果存在，则跳过插入
                cursor.execute(
                    sql.SQL("""
                        INSERT INTO {mt}
                         (id, content, created_at, "username ",pic_urls,video)
                        VALUES (%s, %s, %s, %s, %s, %s)
                """).format(mt=sql.Identifier(merged_table)),
                    (post_id, content, created_at, user_nick_name, pic_urls, video)
                )
                connection.commit()
                print(f"已插入 ID: {post_id}")


if __name__ == '__main__':
    # 1.构建文件名列表
    target_dir = "F:/b_g/bert_bilstm_crf/YGAdata"
    json_files = list_json_files(target_dir)
    print(f"在目录 {target_dir} 中找到以下 JSON/JSONL 文件：")
    for fpath in json_files:
        print("  -", fpath)
    # 2.调用数据库连接
    conn = psycopg2.connect(database="weibo",user="postgres",password="xxxxx",host="localhost",port="xxxx")

    print("Postgre connection successful")
    # 3. 遍历列表，对每个文件做后续处理
    for file_path in json_files:
        # 创建表格
        merged_table = os.path.splitext(os.path.basename(file_path))[0]
        print(f"正在处理文件: {file_path}, 对应的表名为: {merged_table}")
        create_table(conn,merged_table)
        process_json_file(file_path, conn,merged_table)
    # 关闭数据库连接
    conn.close()














#
# # import pandas as pd
# from collections import defaultdict
# import os
# import re
# # import jieba
# import codecs
# # import pandas as pd
# import psycopg2
# import json
# # import pymysql
# from datetime import datetime
# # 1广州冲走gz_cz
# # 2广州积水
#
# # def connect_db():
# #     connection = psycopg2.connect(
# #         host='localhost',
# #         user='your_username',
# #         password='your_password',
# #         database='weibo_db',
# #         charset='utf8mb4'
# #     )
# #     return connection
#
# # 创建表格（如果表不存在的话）
# def create_table(connection):
#     with connection.cursor() as cursor:
#         cursor.execute("""
#             CREATE TABLE IF NOT EXISTS public.gz_cz
#             (
#                 id bigint NOT NULL,
#                 content text COLLATE pg_catalog."default",
#                 created_at date,
#                 "username " text COLLATE pg_catalog."default",
#                 timee date,
#                 emd double precision,
#                 video text COLLATE pg_catalog."default",
#                 pic_urls json,
#                 loc_list text[] COLLATE pg_catalog."default",
#                 org_list text[] COLLATE pg_catalog."default",
#                 kjlist text[] COLLATE pg_catalog."default",
#                 CONSTRAINT gz_cz_pkey PRIMARY KEY (id)
#             )
#         """)
#         connection.commit()
#
# # 读取JSON文件并插入数据
# def process_json_file(file_path, connection):
#     with open(file_path, 'r', encoding='utf-8') as f:
#         for line in f:
#             # 逐行解析JSON数据
#             post_data = json.loads(line.strip())
#             # 提取数据
#             try:
#                 post_id = int(post_data["_id"])
#                 # mblogid = post_data["mblogid"]
#                 created_at = datetime.strptime(post_data["created_at"], "%Y-%m-%d %H:%M:%S")
#                 # geo = post_data["geo"]
#                 # ip_location = post_data["ip_location"]
#                 # reposts_count = post_data["reposts_count"]
#                 # comments_count = post_data["comments_count"]
#                 # attitudes_count = post_data["attitudes_count"]
#                 # source = post_data["source"]
#                 content = post_data["content"]
#                 pic_urls = json.dumps(post_data.get("pic_urls", []))  # 将图片链接列表转换为JSON字符串
#                 # pic_num = post_data["pic_num"]
#                 # isLongText = post_data["isLongText"]
#                 # is_retweet = post_data["is_retweet"]
#
#                 user = post_data.get("user", None)
#                 # user_id = int(user["_id"])
#                 user_nick_name = user["nick_name"]
#                 # user_avatar_hd = user["avatar_hd"]
#
#                 # url = post_data["url"]
#                 # keyword = post_data["keyword"]
#                 video = post_data.get("video", None)
#                 # video_online_numbers = post_data.get("video_online_numbers", 0)
#                 # reads_count = post_data.get("reads_count", 0)
#
#                 # 插入数据到数据库
#                 insert_data(connection, post_id, created_at, content, pic_urls, user_nick_name, video)
#                 # insert_data(connection, post_id, mblogid, created_at, geo, ip_location, reposts_count, comments_count,
#                 #             attitudes_count, source, content, pic_urls, pic_num, isLongText, is_retweet,
#                 #             user_id, user_nick_name, user_avatar_hd, url, keyword, video, video_online_numbers, reads_count)
#             except KeyError as e:
#                 print(f"缺少字段: {e}, 跳过当前记录")
#                 continue
# # 将数据插入数据库
# def insert_data(connection, post_id, created_at, content, pic_urls, user_nick_name,
#                 video):
#     with connection.cursor() as cursor:
#         sql = """
#             INSERT INTO gz_cz (id, content, created_at, "username ",pic_urls,video)
#             VALUES (%s, %s, %s, %s, %s, %s)
#         """
#         cursor.execute(sql, (post_id, content, created_at, user_nick_name,pic_urls, video))
#         connection.commit()
# # 读取JSON文件
# # def load_json(file_path):
# #     with open(file_path, 'r', encoding='utf-8') as f:
# #         return json.load(f)
# # 将数据插入数据库
# # def insert_data(connection, data):
# #     with connection.cursor() as cursor:
# #         sql = """
# #             INSERT INTO weibo_posts (id, username, content, created_at)
# #             VALUES (%s, %s, %s, %s)
# #         """
# #         cursor.execute(sql, (data['id'], data['username'], data['content'], data['created_at']))
# #         connection.commit()
#
# if __name__ == '__main__':
#     #调用数据库连接
#     conn = psycopg2.connect(database="weibo",user="postgres",password="gcws1324",host="localhost",port="4213")
#     print("Postgre connection successful")
#     # # 假设微博数据存储在weibo_data.json文件中
#     json_file = r'F:\b_g\bert_bilstm_crf\data\广州冲走.jsonl'
#     # # 连接数据库
#     # connection = connect_db()
#     # 创建表格
#     create_table(conn)
#     # 处理JSON文件并插入数据库
#     process_json_file(json_file, conn)
#     # 关闭数据库连接
#     conn.close()