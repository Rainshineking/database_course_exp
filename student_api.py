"""学生功能接口模块：提供学生相关操作的接口"""
from db import DBConnection
from utils import is_valid_sno, is_valid_course_id, format_datetime
from datetime import datetime
from typing import List, Dict, Optional


def student_login(sno: str) -> Dict:
    """学生登录：验证学号存在性，记录登录日志"""
    if not is_valid_sno(sno):
        return {"success": False, "message": "学号格式错误（应为2023开头的8位数字）"}

    conn = DBConnection.get_conn()
    # 检查学生是否存在
    student = conn.execute("SELECT sname FROM student WHERE sno = ?", [sno]).fetchone()
    if not student:
        return {"success": False, "message": f"学号不存在：{sno}"}

    # 手动生成唯一的lid（查询当前最大lid，加1）
    max_lid = conn.execute("SELECT MAX(lid) FROM login_log").fetchone()[0]
    new_lid = 1 if max_lid is None else max_lid + 1  # 初始值为1，否则递增

    # 记录登录时间并插入日志（包含lid）
    login_time = format_datetime(datetime.now())
    conn.execute("""
                 INSERT INTO login_log (lid, sno, login_time)
                 VALUES (?, ?, ?)
                 """, [new_lid, sno, login_time])

    return {
        "success": True,
        "message": f"登录成功！欢迎 {student[0]}（学号：{sno}）",
        "data": {"sno": sno, "sname": student[0], "login_time": login_time}
    }


def select_course(sno: str, course_id: str) -> Dict:
    """学生选课（向sc表插入记录）
    Args:
        sno: 学号
        course_id: 课程号（如"CS101"）
    Returns:
        结果字典：
            - success: bool
            - message: str（提示信息）
    """
    # 参数验证
    if not is_valid_sno(sno):
        return {"success": False, "message": "学号格式错误"}
    if not is_valid_course_id(course_id):
        return {"success": False, "message": "课程号格式错误"}

    conn = DBConnection.get_conn()
    # 检查学生是否存在
    if not conn.execute("SELECT sno FROM student WHERE sno = ?", [sno]).fetchone():
        return {"success": False, "message": f"学号{sno}不存在"}
    # 检查课程是否存在
    if not conn.execute("SELECT course_id FROM course WHERE course_id = ?", [course_id]).fetchone():
        return {"success": False, "message": f"课程{course_id}不存在"}
    # 检查是否已选课
    if conn.execute("SELECT * FROM sc WHERE sno = ? AND course_id = ?", [sno, course_id]).fetchone():
        return {"success": False, "message": "已选过该课程"}

    # 插入选课记录（成绩初始为NULL）
    conn.execute("""
                 INSERT INTO sc (sno, course_id, grade)
                 VALUES (?, ?, NULL)
                 """, [sno, course_id])

    return {"success": True, "message": f"选课成功：{course_id}"}


def get_student_grades(sno: str) -> Dict:
    """查询学生的所有课程成绩
    Args:
        sno: 学号
    Returns:
        结果字典：
            - success: bool
            - message: str
            - data: 成绩列表（每个元素包含course_id、course_name、grade）
    """
    if not is_valid_sno(sno):
        return {"success": False, "message": "学号格式错误"}

    conn = DBConnection.get_conn()
    if not conn.execute("SELECT sno FROM student WHERE sno = ?", [sno]).fetchone():
        return {"success": False, "message": f"学号{sno}不存在"}

    # 联表查询课程名称和成绩
    grades = conn.execute("""
                          SELECT sc.course_id, course.course_name, sc.grade
                          FROM sc
                                   JOIN course ON sc.course_id = course.course_id
                          WHERE sc.sno = ?
                          """, [sno]).fetchall()

    # 格式化返回数据
    data = [
        {
            "course_id": g[0],
            "course_name": g[1],
            "grade": g[2] if g[2] is not None else "未录入"
        } for g in grades
    ]

    return {
        "success": True,
        "message": f"共查询到{len(data)}门课程成绩",
        "data": data
    }


def get_student_info(sno: str) -> Dict:
    """查询学生个人信息
    Args:
        sno: 学号
    Returns:
        结果字典：包含学生姓名、出生日期等信息
    """
    if not is_valid_sno(sno):
        return {"success": False, "message": "学号格式错误"}

    conn = DBConnection.get_conn()
    info = conn.execute("""
                        SELECT s.sno, s.sname, s.birth_date, s.id_card, s.address, d.dname
                        FROM student s
                                 LEFT JOIN department d ON s.dno = d.dno
                        WHERE s.sno = ?
                        """, [sno]).fetchone()

    if not info:
        return {"success": False, "message": f"学号{sno}不存在"}

    return {
        "success": True,
        "data": {
            "学号": info[0],
            "姓名": info[1],
            "出生日期": info[2],
            "身份证号": info[3],
            "地址": info[4],
            "所属院系": info[5] or "未分配"
        }
    }