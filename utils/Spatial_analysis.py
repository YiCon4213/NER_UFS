from subprocess import list2cmdline

import jionlp as jio
# text = ['中国','广州','广','粤','天河区','天河区五山街道华南农业大学','华南农业大学','番禺区大龙街傍江东村','深圳大鹏新区','龙岗','广州五山街道']
# for i in text:
#     print(jio.parse_location(i, town_village=True))
# res = jio.parse_location(text, town_village=True)
# print(res)
#解析
#如果detail为’‘，则删除
#如果city和county为空则不解析，尝试与ip地址结合？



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

# 12广州暴雨gz_by          99916-99916
# 13广州大雨gz_dy           14883-14883
# 14广州强降雨gz_qjy       6115-2526
# 15广州强降水gz_qjs       5567-2060
# 16广州台风gz_tf          10572-7122












# 空间解析
# 链接数据库，读取LOC列表---------------完成
# 遍历列表中的每一个字符串，并使用jionlp进行地址解析，并获取解析结果---------------完成
# 如果读取到为空[],跳过删除该行---------------完成
# 根据解析结果进行判断，与归类不为空：---------------完成
# 0001—————————————————————添加到列表2
# 1000，1100，1110——————————添加到列表1
# 1001，1101，1111——————————添加到列表0
# 创建pL=[],将0中的全部都添加到pL中
# 列表1不为空，列表2,0为空，删除列表1
# 列表1不为空，列表2,0不为空，删除列表1
#
import jionlp as jio
import psycopg2
import time



# 计算文本情绪值
def calculate_EM(text):
    return jio.parse_location(text, town_village=True)

# 获取数据库中的所有行
def get_data_from_db(cursor):
    cursor.execute('SELECT id, loc_list, content, "username ", timee, emd ,org_list ,pic_urls ,video FROM gz_dy ')  # 根据实际表名和字段名调整
    return cursor.fetchall()

def create_table(connection):
    with connection.cursor() as cursor:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS public.gz_dy2
            (
                id bigint NOT NULL,
                content text COLLATE pg_catalog."default",
                "username " text COLLATE pg_catalog."default",
                timee date,
                emd double precision,
                video text COLLATE pg_catalog."default",
                pic_urls text[] COLLATE pg_catalog."default",
                loc_list text[] COLLATE pg_catalog."default",
                org_list text[] COLLATE pg_catalog."default",
                type integer,
                dz text COLLATE pg_catalog."default",
                CONSTRAINT gz_dy2_pkey PRIMARY KEY (id)
            )
        """)
        connection.commit()

def insert_data(connection, post_id, content, loc_list, timee, emd , user_nick_name,dz, org_list ,type,
                pic_urls, video):
    with connection.cursor() as cursor:
        sql = """
            INSERT INTO gz_dy2 (id, content, loc_list, timee, emd , "username ", dz,org_list , type, pic_urls,video)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        cursor.execute(sql, (post_id, content,loc_list, timee, emd , user_nick_name,dz, org_list , type, pic_urls, video))
        connection.commit()

# 栈处理逻辑
def read_update(cursor, conn):
    # stack = deque(maxlen=14)  # 创建一个最大长度为15的栈
    data = get_data_from_db(cursor)
    # to_delete_ids = []  # 用于收集待删除的ID
    # 每分钟调用次数限制
    # call_limit = 2
    # # 每次调用的间隔时间（秒）
    # interval = 70 / call_limit
    count = 0
    for row in data:
        row_id, loc_list, content, username, timee, emd ,org_list ,pic_urls ,video= row
        print(loc_list)
        if len(loc_list) == 0:
            type = 0
            cursor.execute("UPDATE gz_dy SET type = %s WHERE id = %s", (type, row_id))
            # cursor.execute("DELETE FROM gz_w WHERE id = %s", (row_id,))
            count += 1
            print(count)
            conn.commit()
            continue
        # # 如果栈为空，则不做相似度计算，直接将当前文本入栈
        # if len(stack) == 0:
        #     stack.append(text)
        #     continue
        count += 1
        print(count)
        result = []  #记录1001,1101,1111
        list1 = []  #记录0001
        list2 = []  #记录1000
        list3 = []  #记录1100
        list4 = []  #记录1110
        for text in loc_list: #['中国','华南','广','番禺区大龙街傍江东村','深圳大鹏新区','龙岗','广州五山街道']中每一个词
            print(text)
            retext = calculate_EM(text)
            # 解读similarity，并将解读结果各类
            province = retext['province']
            city = retext['city']
            county = retext['county']
            detail = retext['detail']
            full_location = retext['full_location']
            if not detail:#1000,1100,1110
                if not city:#1000
                    list2.append(full_location)
                elif not county:#1100
                    list3.append(full_location)
                else:#1110
                    list4.append(full_location)
            else:#1001,1101,1111,0001
                if not province:#0001
                    if len(detail) < 3:
                        continue
                    list1.append(full_location)
                else:#1001,1101,1111
                    result.append(full_location)
        if not result:
            if not list1:
                #不删除，修改标记，更新  标为1
                type = 1
                cursor.execute("UPDATE gz_dy2 SET type = %s WHERE id = %s", (type, row_id))
                # insert_data(conn, row_id, content, loc_list, timee, emd, username, org_list , type, pic_urls ,video)
                # cursor.execute("DELETE FROM weibo_posts WHERE id = %s", (row_id,))
                conn.commit()
                continue
            elif not list2 and not list3 and not list4:
                # 不删除，修改标记，更新  标为2
                type = 2
                cursor.execute("UPDATE gz_dy2 SET type = %s WHERE id = %s", (type, row_id))
                # insert_data(conn, row_id, content, loc_list, timee, emd, username, org_list, type, pic_urls, video)
                # cursor.execute("DELETE FROM weibo_posts WHERE id = %s", (row_id,))
                conn.commit()
                continue
            else:
                # print('解析12')
                # a = len(list2)+len(list3)+len(list4)
                if len(list1) == 1 :
                    if list4:
                        result.append(list4[0] + list1[0])
                    elif list3:
                        result.append(list3[0] + list1[0])
                    else:
                        result.append(list2[0] + list1[0])
                elif len(list1) > 1 :
                    for item in list1:
                        if list4:
                            result.append(list4[0] + item)
                        elif list3:
                            result.append(list3[0] + item)
                        else:
                            result.append(list2[0] + item)
                # elif len(list1) == 1 and a > 1:
                #     if list4:
                #         result.append(list4[0] + list1[0])
                #     elif list3:
                #         result.append(list3[0] + list1[0])
                #     else:result.append(list2[0] + list1[0])
                # elif len(list1) > 1 and a > 1:
                #     pass
                # 更新标记为3
                type = 3
                cursor.execute("UPDATE gz_dy SET type = %s WHERE id = %s", (type, row_id))
        else:
            if list1:
               if not list2 and not list3 and not list4:
                   for text1 in range(len(list1)):
                    a = calculate_EM(result[0])
                    province = a.get('province') or ''
                    city = a.get('city') or ''
                    county = a.get('county') or ''
                    text1 = str(text1)
                    r = province+city+county+text1
                    result.append(r)
               else:
                   # print('解析12')
                   # a = len(list2)+len(list3)+len(list4)
                   if len(list1) == 1:
                       if list4:
                           result.append(list4[0] + list1[0])
                       elif list3:
                           result.append(list3[0] + list1[0])
                       else:
                           result.append(list2[0] + list1[0])
                   elif len(list1) > 1:
                       for item in list1:
                           if list4:
                               result.append(list4[0] + item)
                           elif list3:
                               result.append(list3[0] + item)
                           else:
                               result.append(list2[0] + item)
            #更新标记为3
            type = 3
            cursor.execute("UPDATE gz_dy SET type = %s WHERE id = %s", (type, row_id))
        if not result:
            continue
        else:
            for k in result:
                type = 3
                row_id += 1
                insert_data(conn, row_id, content, loc_list, timee, emd, username, k, org_list, type, pic_urls, video)
            #根据原数据库行内的信息以及k的值构成新的一行数据插入到新数据库里
            #loc_list, content, username, timee, emd ,org_list,k



        # # 插入LOC和ORG数据作为整体
        # cursor.execute("""
        #     UPDATE gz_w
        #     SET emd = %s
        #     WHERE id = %s
        # """, (retext, row_id))
        # conn.commit()


# 主程序
def main():
    #调用数据库连接
    conn = psycopg2.connect(database="weibo",user="postgres",password="xxxx",host="localhost",port="xxxx")
    #数据库连接成功
    print("Postgre connection successful")
    #使用cursor()方法创建一个游标对象
    cur=conn.cursor()
    create_table(conn)
    try:
        read_update(cur, conn)
    finally:       #无论 try 块中的代码是否成功执行，finally 块中的代码都会执行。这确保了即使在发生异常的情况下，游标 cur 和连接 conn 也会被关闭。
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