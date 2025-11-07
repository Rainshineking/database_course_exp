"""复杂查询接口模块：提供好友推荐、转账统计等功能（仅显示当前用户相关记录）"""
from db import DBConnection
from utils import is_valid_sno, get_past_days, format_datetime
from datetime import datetime
from typing import Dict, List


def recommend_friends(sno: str) -> Dict:
    """好友推荐：查询与当前用户有3个及以上共同好友，但本身不是好友的用户"""
    # （保持不变）
    if not is_valid_sno(sno):
        return {"success": False, "message": "学号格式错误"}

    conn = DBConnection.get_conn()
    recommend_sql = """
    WITH my_friends AS (
        SELECT CASE WHEN sno1 = ? THEN sno2 ELSE sno1 END AS friend_sno
        FROM friendship
        WHERE sno1 = ? OR sno2 = ?
    ),
    friend_of_friends AS (
        SELECT DISTINCT 
            CASE WHEN f.sno1 = mf.friend_sno THEN f.sno2 ELSE f.sno1 END AS candidate_sno
        FROM friendship f
        JOIN my_friends mf ON (f.sno1 = mf.friend_sno OR f.sno2 = mf.friend_sno)
        WHERE 
            CASE WHEN f.sno1 = mf.friend_sno THEN f.sno2 ELSE f.sno1 END != ?
            AND CASE WHEN f.sno1 = mf.friend_sno THEN f.sno2 ELSE f.sno1 END 
            NOT IN (SELECT friend_sno FROM my_friends)
    ),
    common_friend_count AS (
        SELECT 
            fof.candidate_sno,
            COUNT(DISTINCT mf.friend_sno) AS common_friends
        FROM friend_of_friends fof
        JOIN friendship f ON (f.sno1 = fof.candidate_sno OR f.sno2 = fof.candidate_sno)
        JOIN my_friends mf ON (
            (f.sno1 = mf.friend_sno AND f.sno2 = fof.candidate_sno) OR
            (f.sno2 = mf.friend_sno AND f.sno1 = fof.candidate_sno)
        )
        GROUP BY fof.candidate_sno
        HAVING COUNT(DISTINCT mf.friend_sno) >= 3
    )
    SELECT cfc.candidate_sno, s.sname, cfc.common_friends
    FROM common_friend_count cfc
    JOIN student s ON cfc.candidate_sno = s.sno
    ORDER BY cfc.common_friends DESC
    """

    result = conn.execute(recommend_sql, [sno, sno, sno, sno]).fetchall()
    data = [
        {
            "candidate_sno": r[0],
            "candidate_name": r[1],
            "common_friends": r[2]
        } for r in result
    ]

    return {
        "success": True,
        "message": f"共找到{len(data)}个推荐好友（≥3个共同好友）",
        "data": data
    }


def query_large_transfers(sno: str, threshold: float = 1000, days: int = 7) -> Dict:
    """查询大额转账：仅显示当前登录学生（作为转账方或收款方）7天内单笔≥threshold的记录
    Args:
        sno: 当前登录学生学号（必须参数，用于过滤隐私）
        threshold: 金额阈值（默认1000）
        days: 时间范围（默认7天）
    """
    if not is_valid_sno(sno):
        return {"success": False, "message": "学号格式错误"}
    if threshold <= 0 or days <= 0:
        return {"success": False, "message": "阈值和天数必须为正数"}

    start_time = format_datetime(get_past_days(days))
    conn = DBConnection.get_conn()
    # 核心过滤条件：from_sno = 当前学生 或 to_sno = 当前学生
    transfers = conn.execute("""
        SELECT 
            tid, from_sno, s1.sname AS from_name,
            to_sno, s2.sname AS to_name,
            amount, transfer_time
        FROM transfer
        JOIN student s1 ON from_sno = s1.sno
        JOIN student s2 ON to_sno = s2.sno
        WHERE 
            (from_sno = ? OR to_sno = ?)  -- 仅显示与当前学生相关的记录
            AND amount >= ? 
            AND transfer_time >= ?
        ORDER BY transfer_time DESC
    """, [sno, sno, threshold, start_time]).fetchall()  # 传入当前学生学号

    data = [
        {
            "tid": t[0],
            "转账方": f"{t[1]}（{t[2]}）",
            "收款方": f"{t[3]}（{t[4]}）",
            "金额": t[5],
            "时间": t[6]
        } for t in transfers
    ]

    return {
        "success": True,
        "message": f"过去{days}天内，与你相关的≥{threshold}元的转账共{len(data)}笔",
        "data": data
    }


def query_frequent_transfers(sno: str, days: int = 7, times: int = 3) -> Dict:
    """查询频繁转账：仅显示当前登录学生（作为转账方或收款方）7天内与同一账户转账≥times次的记录
    Args:
        sno: 当前登录学生学号（必须参数，用于过滤隐私）
        days: 时间范围（默认7天）
        times: 次数阈值（默认3）
    """
    if not is_valid_sno(sno):
        return {"success": False, "message": "学号格式错误"}
    if days <= 0 or times <= 0:
        return {"success": False, "message": "天数和次数必须为正数"}

    start_time = format_datetime(get_past_days(days))
    conn = DBConnection.get_conn()

    # 核心逻辑：仅筛选与当前学生相关的转账对（from_sno=当前学生 或 to_sno=当前学生）
    frequent_sql = """
    WITH frequent_pairs AS (
        -- 筛选出7天内与当前学生相关，且转账次数≥times的转账对
        SELECT from_sno, to_sno
        FROM transfer
        WHERE 
            transfer_time >= ?
            AND (from_sno = ? OR to_sno = ?)  -- 仅包含当前学生相关的转账
        GROUP BY from_sno, to_sno
        HAVING COUNT(*) >= ?
    ),
    ranked_transfers AS (
        -- 对每个符合条件的转账对，取最后3次记录
        SELECT 
            t.*,
            s1.sname AS from_name,
            s2.sname AS to_name,
            ROW_NUMBER() OVER (
                PARTITION BY t.from_sno, t.to_sno 
                ORDER BY t.transfer_time DESC
            ) AS rn
        FROM transfer t
        JOIN frequent_pairs fp ON t.from_sno = fp.from_sno AND t.to_sno = fp.to_sno
        JOIN student s1 ON t.from_sno = s1.sno
        JOIN student s2 ON t.to_sno = s2.sno
        WHERE 
            t.transfer_time >= ?
            AND (t.from_sno = ? OR t.to_sno = ?)  -- 再次过滤确保隐私
    )
    SELECT 
        from_sno, from_name, to_sno, to_name,
        tid, amount, transfer_time, rn
    FROM ranked_transfers
    WHERE rn <= 3
    ORDER BY from_sno, to_sno, rn
    """

    # 传入参数：start_time, 当前sno, 当前sno, times, start_time, 当前sno, 当前sno
    result = conn.execute(frequent_sql, [start_time, sno, sno, times, start_time, sno, sno]).fetchall()

    # 格式化结果
    data = {}
    for r in result:
        key = f"{r[0]}→{r[2]}"
        if key not in data:
            data[key] = {
                "转账方": f"{r[0]}（{r[1]}）",
                "收款方": f"{r[2]}（{r[3]}）",
                "总次数": times,
                "最后3次记录": []
            }
        data[key]["最后3次记录"].append({
            "tid": r[4],
            "金额": r[5],
            "时间": r[6],
            "序号（倒数）": r[7]
        })

    return {
        "success": True,
        "message": f"过去{days}天内，与你相关的频繁转账（≥{times}次）共{len(data)}组",
        "data": list(data.values())
    }