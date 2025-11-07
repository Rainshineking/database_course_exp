"""管理员接口模块：包含院系管理、课程管理、成绩管理等权限操作"""
from db import DBConnection
from utils import is_valid_sno, format_datetime
from datetime import datetime
from typing import Dict


# 管理员权限令牌（需与main.py中使用的一致）
ADMIN_TOKEN = "admin123"


def add_department(token: str, dno: str, dname: str) -> Dict:
    """新增院系（需管理员权限）
    Args:
        token: 管理员令牌（验证权限）
        dno: 院系编号（如D001）
        dname: 院系名称（如计算机学院）
    Returns:
        操作结果字典
    """
    # 1. 权限验证
    if token != ADMIN_TOKEN:
        return {"success": False, "message": "无管理员权限"}

    # 2. 参数校验
    if not dno or not dname:
        return {"success": False, "message": "院系编号和名称不能为空"}
    if len(dno) > 10:  # 匹配表结构中dno的VARCHAR(10)约束
        return {"success": False, "message": "院系编号长度不能超过10字符"}
    if len(dname) > 50:  # 匹配表结构中dname的VARCHAR(50)约束
        return {"success": False, "message": "院系名称长度不能超过50字符"}

    # 3. 数据库操作
    conn = DBConnection.get_conn()
    try:
        # 检查院系编号是否已存在
        existing = conn.execute("SELECT 1 FROM department WHERE dno = ?", [dno]).fetchone()
        if existing:
            return {"success": False, "message": f"院系编号已存在：{dno}"}

        # 检查院系名称是否已存在（表结构中dname为UNIQUE）
        existing_name = conn.execute("SELECT 1 FROM department WHERE dname = ?", [dname]).fetchone()
        if existing_name:
            return {"success": False, "message": f"院系名称已存在：{dname}"}

        # 插入新院系
        conn.execute("""
            INSERT INTO department (dno, dname)
            VALUES (?, ?)
        """, [dno, dname])

        return {"success": True, "message": f"院系 {dno}（{dname}）新增成功"}
    except Exception as e:
        return {"success": False, "message": f"新增院系失败：{str(e)}"}


def add_course(token: str, course_id: str, course_name: str, dno: str, credits: float) -> Dict:
    """录入新课程（需管理员权限）
    Args:
        token: 管理员令牌（验证权限）
        course_id: 课程编号（如CS101）
        course_name: 课程名称
        dno: 所属院系编号（需已存在）
        credits: 学分（正数）
    Returns:
        操作结果字典
    """
    # 1. 权限验证
    if token != ADMIN_TOKEN:
        return {"success": False, "message": "无管理员权限"}

    # 2. 参数校验
    if not course_id or not course_name or not dno:
        return {"success": False, "message": "课程编号、名称和所属院系不能为空"}
    if credits <= 0:
        return {"success": False, "message": "学分必须为正数（大于0）"}
    if len(course_id) > 20:  # 匹配表结构中course_id的VARCHAR(20)约束
        return {"success": False, "message": "课程编号长度不能超过20字符"}

    # 3. 数据库操作
    conn = DBConnection.get_conn()
    try:
        # 检查院系是否存在
        dept_exists = conn.execute("SELECT 1 FROM department WHERE dno = ?", [dno]).fetchone()
        if not dept_exists:
            return {"success": False, "message": f"院系不存在：{dno}（请先新增院系）"}

        # 检查课程编号是否已存在
        course_exists = conn.execute("SELECT 1 FROM course WHERE course_id = ?", [course_id]).fetchone()
        if course_exists:
            return {"success": False, "message": f"课程编号已存在：{course_id}"}

        # 插入新课程
        conn.execute("""
            INSERT INTO course (course_id, course_name, dno, credits)
            VALUES (?, ?, ?, ?)
        """, [course_id, course_name, dno, credits])

        return {"success": True, "message": f"课程 {course_id}（{course_name}）录入成功，所属院系：{dno}"}
    except Exception as e:
        return {"success": False, "message": f"录入课程失败：{str(e)}"}


def update_grade(token: str, sno: str, course_id: str, grade: float) -> Dict:
    """录入/更新学生成绩（需管理员权限）
    Args:
        token: 管理员令牌（验证权限）
        sno: 学生学号
        course_id: 课程编号
        grade: 成绩（0-100之间）
    Returns:
        操作结果字典
    """
    # 1. 权限验证
    if token != ADMIN_TOKEN:
        return {"success": False, "message": "无管理员权限"}

    # 2. 参数校验
    if not is_valid_sno(sno):
        return {"success": False, "message": "学号格式错误（应为2023开头的8位数字）"}
    if not course_id:
        return {"success": False, "message": "课程编号不能为空"}
    if grade < 0 or grade > 100:
        return {"success": False, "message": "成绩必须在0-100之间"}

    # 3. 数据库操作
    conn = DBConnection.get_conn()
    try:
        # 检查学生是否存在
        student_exists = conn.execute("SELECT 1 FROM student WHERE sno = ?", [sno]).fetchone()
        if not student_exists:
            return {"success": False, "message": f"学生不存在：{sno}"}

        # 检查课程是否存在
        course_exists = conn.execute("SELECT 1 FROM course WHERE course_id = ?", [course_id]).fetchone()
        if not course_exists:
            return {"success": False, "message": f"课程不存在：{course_id}"}

        # 检查学生是否选了该课程（可选：允许录入未选课学生的成绩，自动关联选课记录）
        sc_exists = conn.execute("""
            SELECT 1 FROM sc WHERE sno = ? AND course_id = ?
        """, [sno, course_id]).fetchone()
        if not sc_exists:
            print(f"提示：学生 {sno} 未选课程 {course_id}，将自动创建选课记录")

        # 插入或更新成绩（INSERT OR REPLACE会覆盖已有记录）
        conn.execute("""
            INSERT OR REPLACE INTO sc (sno, course_id, grade)
            VALUES (?, ?, ?)
        """, [sno, course_id, grade])

        return {"success": True, "message": f"学生 {sno} 的课程 {course_id} 成绩更新为 {grade}"}
    except Exception as e:
        return {"success": False, "message": f"更新成绩失败：{str(e)}"}