"""数据处理模块：导入课程数据+生成所有表的测试数据（覆盖学生、好友、选课、登录等）"""
import pandas as pd
from db import DBConnection, create_all_tables
import os
from typing import List, Dict
from faker import Faker  # 用于生成模拟数据（需安装：pip install faker）
import random
from datetime import datetime, timedelta


def import_course_from_csv(csv_path: str = "course.csv") -> Dict:
    """从course.csv导入课程数据，同时初始化院系表"""
    try:
        if not os.path.exists(csv_path):
            return {"success": False, "message": f"未找到文件：{csv_path}"}

        df = pd.read_csv(csv_path)
        conn = DBConnection.get_conn()

        # 提取院系并生成编号（如计算机学院→D001）
        departments = df["department"].unique().tolist()
        dept_map: Dict[str, str] = {}
        for i, dname in enumerate(departments, 1):
            dept_no = f"D{i:03d}"
            dept_map[dname] = dept_no
            conn.execute("INSERT OR IGNORE INTO department (dno, dname) VALUES (?, ?)", [dept_no, dname])

        # 导入课程数据（替换院系名称为编号）
        df["dno"] = df["department"].map(dept_map)
        course_data = df[["course_id", "course_name", "dno", "credits"]].values.tolist()
        conn.executemany("""
            INSERT OR IGNORE INTO course (course_id, course_name, dno, credits)
            VALUES (?, ?, ?, ?)
        """, course_data)

        count = conn.execute("SELECT COUNT(*) FROM course").fetchone()[0]
        return {"success": True, "message": f"课程导入成功，共{count}条记录"}
    except Exception as e:
        return {"success": False, "message": f"导入失败：{str(e)}"}


def generate_test_students(num: int = 500) -> Dict:
    """生成测试学生数据（含学号、姓名、生日等信息）"""
    try:
        fake = Faker("zh_CN")
        conn = DBConnection.get_conn()

        # 获取所有院系编号（用于随机分配学生所属院系）
        depts = conn.execute("SELECT dno FROM department").fetchall()
        if not depts:
            return {"success": False, "message": "请先导入课程数据（需院系信息）"}
        dept_list = [d[0] for d in depts]

        # 生成学生数据（确保学号唯一）
        students = []
        sno_set = set()  # 用于检测学号重复
        while len(students) < num:
            sno = f"2023{random.randint(1000, 9999)}"  # 学号格式：2023+4位数字
            if sno in sno_set:
                continue  # 跳过重复学号
            sno_set.add(sno)
            sname = fake.name()  # 随机姓名
            birth_date = fake.date_of_birth(minimum_age=18, maximum_age=22)  # 18-22岁
            id_card = fake.ssn()  # 模拟身份证号（唯一）
            address = fake.address()  # 随机地址
            dno = random.choice(dept_list)  # 随机分配院系
            students.append([sno, sname, birth_date, id_card, address, dno])

        # 批量插入学生表
        conn.executemany("""
            INSERT OR IGNORE INTO student (sno, sname, birth_date, id_card, address, dno)
            VALUES (?, ?, ?, ?, ?, ?)
        """, students)

        count = conn.execute("SELECT COUNT(*) FROM student").fetchone()[0]
        return {"success": True, "message": f"生成{num}个学生，当前学生表共{count}条记录"}
    except Exception as e:
        return {"success": False, "message": f"生成失败：{str(e)}"}


def generate_test_friendships(avg_friends: int = 20) -> Dict:
    """为学生生成好友关系（平均每个学生20个好友）"""
    try:
        conn = DBConnection.get_conn()
        students = conn.execute("SELECT sno FROM student").fetchall()
        if len(students) < 2:
            return {"success": False, "message": "学生数量不足，无法生成好友关系"}
        sno_list = [s[0] for s in students]
        total_students = len(sno_list)
        target_relations = int(total_students * avg_friends / 2)  # 每条关系被2人共享

        # 生成随机好友关系（避免重复和自环）
        friendships = []
        added_pairs = set()  # 用于检测重复关系
        while len(friendships) < target_relations:
            # 随机选择两个不同的学生
            i, j = random.sample(range(total_students), 2)
            sno1, sno2 = sorted([sno_list[i], sno_list[j]])  # 确保sno1 < sno2（去重）
            if (sno1, sno2) in added_pairs:
                continue  # 跳过重复关系
            added_pairs.add((sno1, sno2))
            # 随机生成成为好友的时间（过去1年内）
            friend_time = datetime.now() - timedelta(days=random.randint(1, 365))
            friendships.append([sno1, sno2, friend_time.strftime("%Y-%m-%d %H:%M:%S")])

        # 批量插入好友关系表
        conn.executemany("""
            INSERT OR IGNORE INTO friendship (sno1, sno2, friend_time)
            VALUES (?, ?, ?)
        """, friendships)

        count = conn.execute("SELECT COUNT(*) FROM friendship").fetchone()[0]
        return {"success": True, "message": f"生成{len(friendships)}条好友关系，当前共{count}条"}
    except Exception as e:
        return {"success": False, "message": f"生成失败：{str(e)}"}


def generate_test_sc(avg_courses: int = 5) -> Dict:
    """为学生生成选课记录（平均每个学生选5门课）"""
    try:
        conn = DBConnection.get_conn()
        # 获取所有学生和课程的列表
        students = [s[0] for s in conn.execute("SELECT sno FROM student").fetchall()]
        courses = [c[0] for c in conn.execute("SELECT course_id FROM course").fetchall()]
        if not students or not courses:
            return {"success": False, "message": "缺少学生或课程数据，请先生成"}

        # 为每个学生随机选3-7门课（避免重复选课）
        sc_records = []
        for sno in students:
            num_courses = random.randint(3, 7)  # 每个学生选课数量随机
            selected_courses = random.sample(courses, num_courses)  # 随机选择课程
            for course_id in selected_courses:
                sc_records.append([sno, course_id, None])  # 成绩初始为空

        # 批量插入选课表
        conn.executemany("""
            INSERT OR IGNORE INTO sc (sno, course_id, grade)
            VALUES (?, ?, ?)
        """, sc_records)

        count = conn.execute("SELECT COUNT(*) FROM sc").fetchone()[0]
        return {"success": True, "message": f"生成{len(sc_records)}条选课记录，当前共{count}条"}
    except Exception as e:
        return {"success": False, "message": f"生成失败：{str(e)}"}


def generate_test_login_logs(avg_logins: int = 3) -> Dict:
    """为学生生成登录记录（手动生成lid主键）"""
    try:
        conn = DBConnection.get_conn()
        students = [s[0] for s in conn.execute("SELECT sno FROM student").fetchall()]
        if not students:
            return {"success": False, "message": "缺少学生数据，请先生成"}

        # 手动生成唯一lid（从1开始递增）
        login_logs = []
        lid = 1  # 初始值
        for sno in students:
            num_logins = random.randint(1, 5)
            for _ in range(num_logins):
                login_time = datetime.now() - timedelta(
                    days=random.randint(0, 30),
                    hours=random.randint(0, 23)
                )
                login_logs.append([lid, sno, login_time.strftime("%Y-%m-%d %H:%M:%S")])
                lid += 1  # 每次+1，确保唯一

        # 插入时包含lid字段
        conn.executemany("""
            INSERT INTO login_log (lid, sno, login_time)
            VALUES (?, ?, ?)
        """, login_logs)

        count = conn.execute("SELECT COUNT(*) FROM login_log").fetchone()[0]
        return {"success": True, "message": f"生成{len(login_logs)}条登录记录，当前共{count}条"}
    except Exception as e:
        return {"success": False, "message": f"生成失败：{str(e)}"}


def generate_test_transfers_and_messages() -> Dict:
    """生成测试转账和消息记录（手动生成tid主键）"""
    try:
        conn = DBConnection.get_conn()
        friendships = conn.execute("SELECT sno1, sno2 FROM friendship").fetchall()
        if not friendships:
            return {"success": False, "message": "请先生成好友关系"}

        # 生成转账记录（手动生成tid）
        transfers = []
        tid = 1  # 初始值
        for sno1, sno2 in friendships:
            num_trans = random.randint(1, 3)
            for _ in range(num_trans):
                from_sno = random.choice([sno1, sno2])
                to_sno = sno2 if from_sno == sno1 else sno1
                amount = round(random.uniform(10, 2000), 2)
                transfer_time = datetime.now() - timedelta(days=random.randint(0, 30))
                transfers.append([tid, from_sno, to_sno, amount, transfer_time.strftime("%Y-%m-%d %H:%M:%S")])
                tid += 1  # 每次+1，确保唯一
        # 插入时包含tid字段
        conn.executemany("""
            INSERT INTO transfer (tid, from_sno, to_sno, amount, transfer_time)
            VALUES (?, ?, ?, ?, ?)
        """, transfers)

        # 生成消息记录（如果message表也有同样问题，可同理手动生成mid）
        messages = []
        mid = 1  # 手动生成mid
        content_list = ["在吗？", "这道题怎么做？", "下课一起去吃饭？", "作业借我抄下~", "明天考试加油！"]
        for sno1, sno2 in friendships:
            num_msg = random.randint(3, 5)
            for _ in range(num_msg):
                send_sno = random.choice([sno1, sno2])
                recv_sno = sno2 if send_sno == sno1 else sno1
                content = random.choice(content_list)
                send_time = datetime.now() - timedelta(
                    days=random.randint(0, 30),
                    hours=random.randint(0, 23)
                )
                messages.append([mid, send_sno, recv_sno, content, send_time.strftime("%Y-%m-%d %H:%M:%S")])
                mid += 1  # 每次+1，确保唯一
        # 插入时包含mid字段
        conn.executemany("""
            INSERT INTO message (mid, send_sno, recv_sno, content, send_time)
            VALUES (?, ?, ?, ?, ?)
        """, messages)

        return {
            "success": True,
            "message": f"生成{len(transfers)}条转账记录和{len(messages)}条消息记录"
        }
    except Exception as e:
        return {"success": False, "message": f"生成失败：{str(e)}"}


def generate_all_test_data():
    """一键生成所有表的测试数据（按依赖顺序执行）"""
    create_all_tables()  # 确保表结构已创建
    print("1. 导入课程数据...")
    print(import_course_from_csv())

    print("\n2. 生成500个学生数据...")
    print(generate_test_students(500))

    print("\n3. 生成好友关系（平均20个/人）...")
    print(generate_test_friendships(20))

    print("\n4. 生成选课记录（平均5门/人）...")
    print(generate_test_sc(5))

    print("\n5. 生成登录记录（平均3次/人）...")
    print(generate_test_login_logs(3))

    print("\n6. 生成转账和消息记录...")
    print(generate_test_transfers_and_messages())

    print("\n✅ 所有测试数据生成完成！")


if __name__ == "__main__":
    # 运行此文件即可生成所有测试数据
    generate_all_test_data()
    DBConnection.close_conn()  # 生成完成后关闭连接