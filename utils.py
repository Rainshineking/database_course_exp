"""工具函数模块：提供参数验证、时间处理等通用功能"""
import re
from datetime import datetime, timedelta


def is_valid_sno(sno: str) -> bool:
    """验证学号格式（示例：2023开头的8位数字）
    Args:
        sno: 学号字符串
    Returns:
        格式正确返回True，否则False
    """
    return bool(re.match(r'^2023\d{4}$', sno))  # 假设学号为2023+4位数字


def is_valid_course_id(course_id: str) -> bool:
    """验证课程号格式（示例：CS101、MATH101）
    Args:
        course_id: 课程号字符串
    Returns:
        格式正确返回True，否则False
    """
    return bool(re.match(r'^[A-Z]{2,4}\d{3}$', course_id))  # 字母+3位数字


def is_valid_grade(grade: float) -> bool:
    """验证成绩是否在0-100之间
    Args:
        grade: 成绩数值
    Returns:
        合法返回True，否则False
    """
    return 0 <= grade <= 100


def get_past_days(days: int) -> datetime:
    """获取days天前的当前时间（用于时间范围查询）
    Args:
        days: 天数（如7）
    Returns:
        days天前的datetime对象
    """
    return datetime.now() - timedelta(days=days)


def format_datetime(dt: datetime) -> str:
    """将datetime对象格式化为字符串（YYYY-MM-DD HH:MM:SS）
    Args:
        dt: datetime对象
    Returns:
        格式化后的时间字符串
    """
    return dt.strftime("%Y-%m-%d %H:%M:%S")