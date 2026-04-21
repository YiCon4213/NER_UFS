import xiangsi as xs
import psycopg2
from collections import deque
#用这个来计算相似度很好用
# print(xs.cossim("【七天天气预报——台风“摩羯”靠近中】随着台风“摩羯”靠近，5日起广州渐受其风雨影响。预计5-7日广州有大雨局部暴雨，并伴有8～10级短时大风、短时强降水、强雷电、局地龙卷等强对流天气，其中降水集中时段为5日夜间到6日夜间。5-7日，中南部平均风4～6级，阵风7～9级。家人们注意做好防御工作，清理阳台杂物，加固户外设施，避免前往粤西沿海地区~#台风摩羯5日起影响广州#（广州天气）", "【七天天气预报——台风“摩羯”靠近中】天气话你知超话 随着台风“摩羯”靠近，5日起广州渐受其风雨影响。预计5-7日广州有大雨局部暴雨，并伴有8～10级短时大风、短时强降水、强雷电、局地龙卷等强对流天气，其中降水集中时段为5日夜间到6日夜间。5-7日，中南部平均风4～6级，阵风7～9级。家人们注意做好防御工作，清理阳台杂物，加固户外设施，避免前往粤西沿海地区~#台风摩羯5日起影响广州"))

# 1广州冲走gz_cz  1230-697-624
# 2广州积水gz_js  10438-4405
# 3广州进水gz_jins  4507-1823
# 4广州排水gz_ps      6704-3974
# 5广州水浸gz_sj    188-90
# 6广州水涨gz_sz————      5-5
# 7广州水淹gz_sy————     30-21
# 8广州水灾gz_szai        987-613
# 9广州淹水gz_ys         597-315
# 10广州趟水gz_ts        301-182
# 11广州内涝gz_nl            3205-1467
# 12广州暴雨gz_by          99916-99916
# 13广州大雨gz_dy           14883-14883
# 14广州强降雨gz_qjy       6115-2526
# 15广州强降水gz_qjs       5567-2060
# 16广州台风gz_tf          10572-7122

import xiangsi as xs
import psycopg2
from collections import deque
import os
import json
from psycopg2 import sql
# 计算文本相似度

def list_json_files(dir_path):
    file_list = []
    for fname in os.listdir(dir_path):
        # 获取文件的完整路径
        full_path = os.path.join(dir_path, fname)
        # 确保是文件（而不是子目录），并且后缀为 .json 或 .jsonl
        if os.path.isfile(full_path) and (fname.endswith('.json') or fname.endswith('.jsonl')):
            file_list.append(os.path.splitext(os.path.basename(full_path))[0])
    return file_list

def calculate_similarity(text1, text2):
    return xs.cossim(text1, text2)

# 获取数据库中的所有行
def get_data_from_db(cursor, fpath):
    cursor.execute(sql.SQL("SELECT id, content FROM {mt} ORDER BY timee ASC").format(mt = sql.Identifier(fpath)))  # 根据实际表名和字段名调整
    return cursor.fetchall()

# 栈处理逻辑
def process_texts_and_filter(cursor, conn, table_name: str,
                             similarity_threshold: float = 0.85,
                             stack_maxlen: int = 100,
                             batch_delete_size: int = 500):
    recent_texts = deque(maxlen=stack_maxlen)
    # 存储需要删除的 ID 列表
    to_delete_ids = []
    # 1. 先拿到所有 (id, content)
    data_rows = get_data_from_db(cursor, table_name)
    # stack = deque(maxlen=100)  # 创建一个最大长度为100的栈
    for row in data_rows:
        row_id, text = row
        # 如果 recent_texts 为空，直接加入，不做相似度判断
        if not recent_texts:
            recent_texts.append((row_id, text))
            continue
        # 遍历栈中的文本，计算相似度
        is_similar = False
        for _, prev_text in reversed(recent_texts):
            similarity = calculate_similarity(text, prev_text)
            if similarity >= similarity_threshold:
                # 标记为“与已有文本重复”，则删除当前记录
                is_similar = True
                to_delete_ids.append(row_id)
                break
        if is_similar:
            # 如果不重复，则把当前 (id, content) 入 recent_texts，
            # deque 会自动在超过 maxlen 时把最旧的自动 pop 出去，无需手动 popleft
            recent_texts.append((row_id, text))

    # 批量提交删除操作
    if to_delete_ids:
        # 把所有 ID 划分为若干个 batch，避免单次 SQL 语句过长
        for i in range(0, len(to_delete_ids), batch_delete_size):
            batch_ids = to_delete_ids[i:i + batch_delete_size]
            # 构造类似：DELETE FROM table_name WHERE id IN (%s, %s, ..., %s)
            delete_query = sql.SQL("DELETE FROM {mt} WHERE id IN %s").format(
                mt=sql.Identifier(table_name)
            )

            cursor.execute(delete_query, (tuple(batch_ids),))
            conn.commit()
    print(f"表 {table_name} 处理完成，共删除 {len(to_delete_ids)} 条记录。")

# 主程序
def main():
    target_dir = "F:/b_g/bert_bilstm_crf/YGAdata"
    json_files = list_json_files(target_dir)
    print(f"在目录 {target_dir} 中找到以下 JSON/JSONL 文件：")
    for fpath in json_files:
        print("  -", fpath)
    #调用数据库连接
    conn = psycopg2.connect(database="weibo",user="postgres",password="xxxxx",host="localhost",port="xxxxx")
    #数据库连接成功
    print("Postgre connection successful")
    #使用cursor()方法创建一个游标对象
    cur=conn.cursor()
    for fpath in json_files:
        try:
            process_texts_and_filter(cur, conn, fpath)
        finally:
            cur.close()  # 关闭游标
            conn.close()
    # cur.execute("SELECT * FROM weibo_posts ")
    # rows = cur.fetchall()
    # res = []  #
    # for row in rows:
    #     sevenemotion = row[1]
    #     # res.append(sevenemotion)
if __name__ == "__main__":
    main()




