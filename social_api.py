"""社交功能模块：添加好友、转账、查看好友列表、聊天等"""
from db import DBConnection
from utils import is_valid_sno, format_datetime
from datetime import datetime
from typing import Dict, List


def add_friend(sno1: str, sno2: str) -> Dict:
    """添加好友：双向验证学号，避免重复添加"""
    if not (is_valid_sno(sno1) and is_valid_sno(sno2)):
        return {"success": False, "message": "学号格式错误（应为2023开头的8位数字）"}
    if sno1 == sno2:
        return {"success": False, "message": "不能添加自己为好友"}

    conn = DBConnection.get_conn()
    sno_min, sno_max = sorted([sno1, sno2])
    existing = conn.execute("""
        SELECT 1 FROM friendship
        WHERE sno1 = ? AND sno2 = ?
    """, [sno_min, sno_max]).fetchone()

    if existing:
        return {"success": False, "message": "双方已为好友，无需重复添加"}

    sno1_exists = conn.execute("SELECT 1 FROM student WHERE sno = ?", [sno1]).fetchone()
    sno2_exists = conn.execute("SELECT 1 FROM student WHERE sno = ?", [sno2]).fetchone()
    if not sno1_exists or not sno2_exists:
        return {"success": False, "message": "学号不存在"}

    friend_time = format_datetime(datetime.now())
    conn.execute("""
        INSERT INTO friendship (sno1, sno2, friend_time)
        VALUES (?, ?, ?)
    """, [sno_min, sno_max, friend_time])

    return {
        "success": True,
        "message": f"{sno1} 和 {sno2} 成为好友成功",
        "data": {"friend_time": friend_time}
    }


def get_friend_list(sno: str) -> Dict:
    """查看好友列表：查询所有好友的学号和姓名"""
    if not is_valid_sno(sno):
        return {"success": False, "message": "学号格式错误"}

    conn = DBConnection.get_conn()
    friends = conn.execute("""
        SELECT 
            CASE WHEN sno1 = ? THEN sno2 ELSE sno1 END AS friend_sno,
            s.sname AS friend_name,
            friend_time
        FROM friendship
        JOIN student s ON (CASE WHEN sno1 = ? THEN sno2 ELSE sno1 END) = s.sno
        WHERE sno1 = ? OR sno2 = ?
    """, [sno, sno, sno, sno]).fetchall()

    data = [
        {
            "friend_sno": f[0],
            "friend_name": f[1],
            "friend_time": f[2]
        } for f in friends
    ]

    return {
        "success": True,
        "message": f"共查询到{len(data)}个好友",
        "data": data
    }


def transfer_money(from_sno: str, to_sno: str, amount: float) -> Dict:
    """转账给好友：验证双方为好友关系，记录转账记录"""
    if not (is_valid_sno(from_sno) and is_valid_sno(to_sno)):
        return {"success": False, "message": "学号格式错误"}
    if from_sno == to_sno:
        return {"success": False, "message": "不能向自己转账"}
    if amount <= 0:
        return {"success": False, "message": "转账金额必须为正数"}

    conn = DBConnection.get_conn()
    try:
        sno_min, sno_max = sorted([from_sno, to_sno])
        is_friend = conn.execute("""
            SELECT 1 FROM friendship
            WHERE sno1 = ? AND sno2 = ?
        """, [sno_min, sno_max]).fetchone()
        if not is_friend:
            return {"success": False, "message": "双方不是好友，无法转账"}

        max_tid = conn.execute("SELECT MAX(tid) FROM transfer").fetchone()[0]
        new_tid = 1 if max_tid is None else max_tid + 1

        transfer_time = format_datetime(datetime.now())
        conn.execute("""
            INSERT INTO transfer (tid, from_sno, to_sno, amount, transfer_time)
            VALUES (?, ?, ?, ?, ?)
        """, [new_tid, from_sno, to_sno, amount, transfer_time])

        from_name = conn.execute("SELECT sname FROM student WHERE sno = ?", [from_sno]).fetchone()[0]
        to_name = conn.execute("SELECT sname FROM student WHERE sno = ?", [to_sno]).fetchone()[0]

        return {
            "success": True,
            "message": f"{from_name}向{to_name}转账{amount}元成功",
            "data": {
                "tid": new_tid,
                "from_sno": from_sno,
                "to_sno": to_sno,
                "amount": amount,
                "time": transfer_time
            }
        }
    except Exception as e:
        return {"success": False, "message": f"转账失败：{str(e)}"}


def send_message(send_sno: str, recv_sno: str, content: str) -> Dict:
    """发送消息给好友"""
    if not (is_valid_sno(send_sno) and is_valid_sno(recv_sno)):
        return {"success": False, "message": "学号格式错误"}
    if send_sno == recv_sno:
        return {"success": False, "message": "不能向自己发送消息"}
    if not content.strip():
        return {"success": False, "message": "消息内容不能为空"}

    conn = DBConnection.get_conn()
    try:
        sno_min, sno_max = sorted([send_sno, recv_sno])
        is_friend = conn.execute("""
            SELECT 1 FROM friendship
            WHERE sno1 = ? AND sno2 = ?
        """, [sno_min, sno_max]).fetchone()
        if not is_friend:
            return {"success": False, "message": "只能向好友发送消息"}

        if not conn.execute("SELECT 1 FROM student WHERE sno = ?", [recv_sno]).fetchone():
            return {"success": False, "message": f"接收者学号不存在：{recv_sno}"}

        max_mid = conn.execute("SELECT MAX(mid) FROM message").fetchone()[0]
        new_mid = 1 if max_mid is None else max_mid + 1

        send_time = format_datetime(datetime.now())
        conn.execute("""
            INSERT INTO message (mid, send_sno, recv_sno, content, send_time)
            VALUES (?, ?, ?, ?, ?)
        """, [new_mid, send_sno, recv_sno, content, send_time])

        recv_name = conn.execute("SELECT sname FROM student WHERE sno = ?", [recv_sno]).fetchone()[0]

        return {
            "success": True,
            "message": f"向{recv_name}发送消息成功",
            "data": {
                "mid": new_mid,
                "content": content,
                "send_time": send_time
            }
        }
    except Exception as e:
        return {"success": False, "message": f"发送消息失败：{str(e)}"}


def get_chat_history(sno: str, friend_sno: str) -> Dict:
    """获取与好友的聊天记录"""
    if not (is_valid_sno(sno) and is_valid_sno(friend_sno)):
        return {"success": False, "message": "学号格式错误"}
    if sno == friend_sno:
        return {"success": False, "message": "不能查看与自己的聊天记录"}

    conn = DBConnection.get_conn()
    try:
        sno_min, sno_max = sorted([sno, friend_sno])
        is_friend = conn.execute("""
            SELECT 1 FROM friendship
            WHERE sno1 = ? AND sno2 = ?
        """, [sno_min, sno_max]).fetchone()
        if not is_friend:
            return {"success": False, "message": "只能查看好友的聊天记录"}

        if not conn.execute("SELECT 1 FROM student WHERE sno = ?", [friend_sno]).fetchone():
            return {"success": False, "message": f"对方学号不存在：{friend_sno}"}

        messages = conn.execute("""
            SELECT mid, send_sno, recv_sno, content, send_time, 
                   (SELECT sname FROM student WHERE sno = send_sno) as sender_name
            FROM message
            WHERE (send_sno = ? AND recv_sno = ?) OR (send_sno = ? AND recv_sno = ?)
            ORDER BY send_time ASC
        """, [sno, friend_sno, friend_sno, sno]).fetchall()

        data = [
            {
                "message_id": m[0],
                "sender": m[1],
                "sender_name": m[5],
                "recipient": m[2],
                "content": m[3],
                "time": m[4],
                "is_self": m[1] == sno  # 标记是否为自己发送的消息
            } for m in messages
        ]

        friend_name = conn.execute("SELECT sname FROM student WHERE sno = ?", [friend_sno]).fetchone()[0]

        return {
            "success": True,
            "message": f"共查询到与{friend_name}的{len(data)}条聊天记录",
            "data": data
        }
    except Exception as e:
        return {"success": False, "message": f"查询聊天记录失败：{str(e)}"}