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
# 11广州内涝gz_ws            3205-1467


# 12广州暴雨gz_by          99916-99916
# 13广州大雨gz_dy           14883-14883
# 14广州强降雨gz_qjy       6115-2526
# 15广州强降水gz_qjs       5567-2060
# 16广州台风gz_tf          10572-7122



import psycopg2
from psycopg2 import sql

# # —— 配置区 —— #
# # 高德地图 Web 服务的 Key（如有后续需要，可继续使用）
# AMAP_KEY = "fa30eb4a5b44f4e10764931e6e6967e6"

DB_CONFIG = {
    "dbname": "weibo",
    "user": "postgres",
    "password": "xxxxx",
    "host": "localhost",
    "port": "xxxxxx",
}

# 要处理的数据库表格列表
TABLES = ["gz_by"]  # …根据实际名称填写

# —— 关键词过滤区 —— #
# 1. 内容必须包含以下所有关键词（多个关键词视业务需求决定是 AND 还是 OR 逻辑；此处示例为“必须包含任一关键词”）
INCLUDE_KEYWORDS = ["广州", "积水","淹","涝","水浸"]
# 2. 内容不能包含以下任何关键词（只要匹配到其中一个，即删除）
EXCLUDE_KEYWORDS = [
    "天气预报",
    "预警",
    # …若需增加/减少，只需在此列表中增删即可
]


def build_filter_conditions(column_name, include_list, exclude_list, use_and_for_include=False):
    """
    生成包含/排除关键词的 WHERE 子句及参数列表。

    参数：
      - column_name: 要过滤的列名，例如 'content'
      - include_list: 列表中任意关键词出现时即可保留；若要改为“全部出现”，设置 use_and_for_include=True。
      - exclude_list: 列表中任意关键词出现时即删除。
      - use_and_for_include: False 表示 include_list 用 OR 连接，True 表示用 AND 连接。

    返回：
      - where_clause_sql: psycopg2.sql.SQL 对象，代表拼好的 WHERE 片段。
      - params: 与 %s 占位符一一对应的字符串列表，每个元素形如 "%关键词%"。
    """
    clauses = []
    params = []

    # —— 处理“包含”部分 —— #
    if include_list:
        include_sub = []
        for kw in include_list:
            # 这里确保传入 SQL 的始终是 Python 原生字符串
            include_sub.append(
                sql.SQL(f"{column_name} ILIKE %s"))  # 用 ILIKE 实现大小写不敏感匹配 :contentReference[oaicite:4]{index=4}
            params.append(f"%{kw}%")  # 参数一定是字符串 :contentReference[oaicite:5]{index=5}

        # 只需直接使用 joiner（已是 SQL 对象），而不是 sql.SQL(joiner)
        joiner = sql.SQL(" AND ") if use_and_for_include else sql.SQL(" OR ")
        # 下面改为正确的 joiner.join(include_sub)，避免传入 SQL 对象给 sql.SQL(…) 引发“SQL values must be strings” :contentReference[oaicite:6]{index=6}
        clauses.append(sql.SQL("(") + joiner.join(include_sub) + sql.SQL(")"))

    # —— 处理“不包含”部分 —— #
    if exclude_list:
        exclude_sub = []
        for kw in exclude_list:
            exclude_sub.append(
                sql.SQL(f"{column_name} NOT ILIKE %s"))  # NOT ILIKE 表示不能出现该关键词 :contentReference[oaicite:7]{index=7}
            params.append(f"%{kw}%")  # 参数同样必须是字符串 :contentReference[oaicite:8]{index=8}

        # “不包含”子句内部通过 AND 连接：只要匹配到任一 exclude 关键词都要删除该行
        clauses.append(sql.SQL("(") + sql.SQL(" AND ").join(exclude_sub) + sql.SQL(")"))

    if not clauses:
        # 如果既没有包含也没有排除条件，则直接返回 None，跳过删除
        return None, []

    # 若两部分都存在，用 AND 链接“必须包含”和“不能包含”两组约束
    where_clause_sql = sql.SQL(" AND ").join(clauses)
    return where_clause_sql, params


def process_table(cur, table_name):
    """
    针对单表执行：
      1. 通过 build_filter_conditions 动态拼接 DELETE 语句
      2. 参数化执行，删除不符合条件的行
      3. （可扩展：后续调用高德 API 更新坐标等操作）
    """
    print(f">>> 开始处理表：{table_name}")

    # 生成 WHERE 片段及对应参数列表
    where_sql, params = build_filter_conditions(
        column_name="content",
        include_list=INCLUDE_KEYWORDS,
        exclude_list=EXCLUDE_KEYWORDS,
        use_and_for_include=False  # 如果改为 True，则“包含”子句内部改为 AND 逻辑 :contentReference[oaicite:9]{index=9}
    )

    if where_sql is None:
        print(">>> 未配置任何包含/排除关键词，跳过删除阶段。")
        return

    # 用 sql.Identifier 确保表名安全拼接
    delete_query = (
            sql.SQL("DELETE FROM {table} WHERE ").format(table=sql.Identifier(table_name))
            + where_sql
    )
    try:
        # 执行 DELETE
        cur.execute(delete_query, params)  # 参数列表里全是字符串，符合 psycopg2 要求 :contentReference[oaicite:10]{index=10}
        deleted_count = cur.rowcount
        print(f">>> 已删除 {deleted_count} 行，符合过滤条件（包含/排除规则）的记录已移除。")
    except Exception as e:
        # 若 execute 中传入了非字符串，或拼接不当，就会抛出“SQL values must be strings”等错误
        raise RuntimeError(f"执行 DELETE 时出错：{e}")


if __name__ == "__main__":
    # 1. 建立数据库连接
    conn = psycopg2.connect(**DB_CONFIG)  # 连接信息可根据实际情况调整 :contentReference[oaicite:11]{index=11}
    conn.autocommit = False
    cur = conn.cursor()
    print("Database connection established.")

    try:
        # 2. 循环处理每个表
        for tbl in TABLES:
            process_table(cur, tbl)
            conn.commit()
    except Exception as e:
        conn.rollback()
        print("[ERROR] 处理过程中发生异常：", e)
    finally:
        cur.close()
        conn.close()
        print("Database connection closed.")