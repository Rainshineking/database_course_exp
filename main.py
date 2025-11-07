"""程序入口：优化登录逻辑，支持身份状态保持与退出登录"""
from typing import Dict, Optional
from db import DBConnection, create_all_tables
from student_api import student_login, select_course, get_student_grades
from social_api import add_friend, transfer_money, get_friend_list, send_message, get_chat_history
from admin_api import add_course, update_grade
from query_api import recommend_friends, query_large_transfers, query_frequent_transfers
from data_handler import import_course_from_csv, generate_test_students


current_user: Optional[Dict] = None
ADMIN_PASSWORD = "admin123"


def print_result(result: Dict):
    print(f"\n{'成功' if result['success'] else '失败'}: {result['message']}")
    if "data" in result and result["data"]:
        print("数据：")
        import pprint
        pprint.pprint(result["data"], indent=2)


def login_menu():
    global current_user
    while True:
        print("\n===== 请登录系统 =====")
        print("1. 学生登录")
        print("2. 管理员登录")
        print("0. 退出系统")
        choice = input("请选择登录身份（0-2）：")

        if choice == "0":
            print("退出系统，再见！")
            DBConnection.close_conn()
            exit(0)
        elif choice == "1":
            sno = input("请输入学号（如20230001）：")
            login_result = student_login(sno)
            if login_result["success"]:
                current_user = {
                    "role": "student",
                    "sno": sno,
                    "is_login": True
                }
                print(f"\n{login_result['message']}")
                return
            else:
                print(f"登录失败：{login_result['message']}")
        elif choice == "2":
            pwd = input("请输入管理员密码：")
            if pwd == ADMIN_PASSWORD:
                current_user = {
                    "role": "admin",
                    "is_login": True
                }
                print("\n管理员登录成功！")
                return
            else:
                print("密码错误，管理员登录失败")
        else:
            print("无效选择，请重新输入")


def main_menu():
    global current_user
    while True:
        if not current_user or not current_user["is_login"]:
            login_menu()

        print("\n===== 大学生选课系统 =====")
        print("1. 初始化数据（导入课程+生成测试数据）")
        if current_user["role"] == "student":
            print("2. 学生功能")
            print("3. 社交功能")
            print("4. 复杂查询功能")
        else:
            print("2. 管理员功能")
        print("9. 退出登录")
        print("0. 退出系统")
        choice = input("请选择功能（0-4/9）：")

        if choice == "0":
            print("退出系统，再见！")
            DBConnection.close_conn()
            break
        elif choice == "1":
            init_data()
        elif choice == "2":
            if current_user["role"] == "student":
                student_menu()
            else:
                admin_menu()
        elif choice == "3" and current_user["role"] == "student":
            social_menu()
        elif choice == "4" and current_user["role"] == "student":
            query_menu()
        elif choice == "9":
            current_user = None
            print("已退出登录，请重新登录")
        else:
            print("无效选择或无权限访问，请重新输入")


def init_data():
    print("\n===== 初始化数据 =====")
    create_all_tables()
    print_result(import_course_from_csv())
    print_result(generate_test_students(500))
    input("按回车返回主菜单...")


def student_menu():
    sno = current_user["sno"]
    while True:
        print(f"\n===== 学生功能（当前登录：{sno}） =====")
        print("1. 查看个人信息（重新登录验证）")
        print("2. 选择课程")
        print("3. 查询成绩")
        print("0. 返回主菜单")
        choice = input("请选择：")

        if choice == "0":
            break
        elif choice == "1":
            print_result(student_login(sno))
        elif choice == "2":
            course_id = input("请输入课程号（如CS101）：")
            print_result(select_course(sno, course_id))
        elif choice == "3":
            print_result(get_student_grades(sno))
        else:
            print("无效选择")
        input("按回车继续...")


def social_menu():
    sno = current_user["sno"]
    while True:
        print(f"\n===== 社交功能（当前登录：{sno}） =====")
        print("1. 添加好友")
        print("2. 转账给好友")
        print("3. 查看好友列表")
        print("4. 发送消息")
        print("5. 查看聊天记录")
        print("0. 返回主菜单")
        choice = input("请选择：")

        if choice == "0":
            break
        elif choice == "1":
            friend_sno = input("请输入好友学号：")
            print_result(add_friend(sno, friend_sno))
        elif choice == "2":
            recv_sno = input("请输入收款方学号：")
            amount = float(input("请输入转账金额："))
            print_result(transfer_money(sno, recv_sno, amount))
        elif choice == "3":
            print_result(get_friend_list(sno))
        elif choice == "4":
            recv_sno = input("请输入接收消息的好友学号：")
            content = input("请输入消息内容：")
            print_result(send_message(sno, recv_sno, content))
        elif choice == "5":
            friend_sno = input("请输入要查看聊天记录的好友学号：")
            print_result(get_chat_history(sno, friend_sno))
        else:
            print("无效选择")
        input("按回车继续...")


def admin_menu():
    from admin_api import ADMIN_TOKEN
    while True:
        print("\n===== 管理员功能 =====")
        print("1. 录入新课程")
        print("2. 录入/更新成绩")
        print("0. 返回主菜单")
        choice = input("请选择：")

        if choice == "0":
            break
        token = ADMIN_TOKEN

        if choice == "1":
            course_id = input("请输入课程号：")
            course_name = input("请输入课程名称：")
            dname = input("请输入开课院系名称：")
            credits = float(input("请输入学分："))
            print_result(add_course(token, course_id, course_name, dname, credits))
        elif choice == "2":
            sno = input("请输入学生学号：")
            course_id = input("请输入课程号：")
            grade = float(input("请输入成绩（0-100）："))
            print_result(update_grade(token, sno, course_id, grade))
        else:
            print("无效选择")
        input("按回车继续...")


def query_menu():
    sno = current_user["sno"]
    while True:
        print(f"\n===== 复杂查询（当前登录：{sno}） =====")
        print("1. 好友推荐（≥3个共同好友）")
        print("2. 大额转账查询（7天内≥1000元）")
        print("3. 频繁转账查询（7天内≥3次）")
        print("0. 返回主菜单")
        choice = input("请选择：")

        if choice == "0":
            break
        elif choice == "1":
            print_result(recommend_friends(sno))
        elif choice == "2":
            threshold = float(input("请输入金额阈值（默认1000）：") or 1000)
            print_result(query_large_transfers(sno, threshold))
        elif choice == "3":
            times = int(input("请输入次数阈值（默认3）：") or 3)
            print_result(query_frequent_transfers(sno, times=times))
        else:
            print("无效选择")
        input("按回车继续...")


if __name__ == "__main__":
    main_menu()