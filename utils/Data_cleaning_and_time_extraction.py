


import psycopg2
import jionlp as jio
from datetime import datetime
from psycopg2 import sql
import re
import time
import json
import os

def list_json_files(dir_path):
    # 表名 = JSON文件名
    file_list = []
    for fname in os.listdir(dir_path):
        # 获取文件的完整路径
        full_path = os.path.join(dir_path, fname)
        # 确保是文件（而不是子目录），并且后缀为 .json 或 .jsonl
        if os.path.isfile(full_path) and (fname.endswith('.json') or fname.endswith('.jsonl')):
            file_list.append(os.path.splitext(fname)[0])
    return file_list


def check_datetime_format(date_list):
    # 日期时间格式的正则表达式：YYYY-MM-DD HH:MM:SS
    date_format_pattern = r'^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$'
    # 检查列表是否包含两个元素，并且两个元素是否都符合日期时间格式
    if len(date_list) == 2 and all(isinstance(date, str) and re.match(date_format_pattern, date) for date in date_list):
        return True
    return False



def main():
    target_dir = "F:/b_g/bert_bilstm_crf/YGAdata"
    json_files = list_json_files(target_dir)
    if not json_files:
        print(f"[WARN] 目录 {target_dir} 下没有 .json 或 .jsonl 文件可扫描，程序退出。")
        return
    print(f"[INFO] 在目录 {target_dir} 中发现 {len(json_files)} 个 JSON/JSONL 文件，对应的表名：")
    for fpath in json_files:
        print("  -", fpath)
    # 调用数据库连接
    conn = psycopg2.connect(database="weibo", user="postgres", password="xxxx", host="localhost", port="xxxxx")
    # 数据库连接成功
    print("Postgre connection successful")
    # 使用cursor()方法创建一个游标对象
    cur = conn.cursor()

    # 修改，构建表格名称列表，然后循环大袋表格
    for fpath in json_files:
        print(f"\n[INFO] 开始处理表 `{fpath}` ...")
        try:
            cur.execute(sql.SQL("SELECT id, content, created_at FROM {mt} ").format(mt=sql.Identifier(fpath)))
            rows = cur.fetchall()
        except Exception as e:
            print(f"[ERROR] 无法查询表 `{fpath}`: {e}")
            return
        if not rows:
            print(f"[INFO] 表 `{fpath}` 中没有任何记录，跳过。")
            return
        # res = []  #
        updates = []
        for row in rows:
            record_id, orig_content, created_at = row
            # date_dict = {'year': row[2].year, 'month': row[2].month, 'day': row[2].day}
            date_dict = {'year': created_at.year, 'month': created_at.month}
            # 2.1 先清洗文本
            cleaned = jio.clean_text(orig_content)
            # 2.2 提取可能的时间片段
            timee = created_at# 默认新的 timee = 原created_at
            found_valid = False# 标记是否找到 <1天 的时间跨度
            # 提取时间
            try:
                extracted_list  = jio.ner.extract_time(cleaned, time_base=date_dict, with_parsing=False)
            except Exception as e:
                print(f"[ERROR] 提取时间时出错: {e}")
                extracted_list = []
            for item in extracted_list:
                text = item['text']
                if not isinstance(text, str)or not text.strip():
                    continue
                try:
                    parsed_time = jio.parse_time(text, time_base=date_dict)
                except Exception :
                    continue
                time_pair = parsed_time.get("time")
                if not check_datetime_format(time_pair):
                    continue
                try:
                    time_format = "%Y-%m-%d %H:%M:%S"
                    time1 = datetime.strptime(time_pair[0], time_format)
                    time2 = datetime.strptime(time_pair[1], time_format)
                except Exception :
                    continue
                time_difference = time2 - time1
                if time_difference.days < 1:
                    timee = time1.date()
                    found_valid = True
                    break
            updates.append((timee, cleaned, record_id))
        if updates:
            update_sql = sql.SQL(
                "UPDATE {tbl} SET timee = %s, content = %s WHERE id = %s"
            ).format(tbl=sql.Identifier(fpath))
            BATCH_SIZE = 200
            for i in range(0, len(updates), BATCH_SIZE):
                batch = updates[i: i + BATCH_SIZE]
                try:
                    cur.executemany(update_sql, batch)
                    conn.commit()
                except Exception as e:
                    conn.rollback()
                    print(f"[ERROR] 在更新表 `{fpath}` 第 {i // BATCH_SIZE + 1} 批时出错：{e}")
        else:
            print(f"[INFO] 表 `{fpath}` 中所有记录都无需更新。")

    cur.close()
    conn.close()
    print("\n[INFO] 所有表处理完毕，数据库连接已关闭。")

if __name__ == '__main__':
    main()


