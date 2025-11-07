import duckdb
from typing import Optional

# 数据库文件路径
DB_PATH = "university.db"

class DBConnection:
    _instance: Optional[duckdb.DuckDBPyConnection] = None  # 存储唯一连接实例

    @classmethod
    def get_conn(cls) -> duckdb.DuckDBPyConnection:
        """获取数据库连接（单例模式）"""
        if cls._instance is None:  # 仅当实例为None时创建新连接
            cls._instance = duckdb.connect(DB_PATH)
        return cls._instance

    @classmethod
    def close_conn(cls):
        """关闭数据库连接"""
        if cls._instance is not None:  # 仅当实例存在时关闭
            cls._instance.close()
            cls._instance = None  # 关闭后重置为None，下次get_conn会重新创建


def create_all_tables():
    """创建所有表结构（DuckDB 原生语法，自增主键）"""
    conn = DBConnection.get_conn()

    # 1. 院系表（department）
    conn.execute("""
    CREATE TABLE IF NOT EXISTS department (
        dno VARCHAR(10) PRIMARY KEY,
        dname VARCHAR(50) UNIQUE NOT NULL
    )
    """)

    # 2. 学生表（student）
    conn.execute("""
    CREATE TABLE IF NOT EXISTS student (
        sno VARCHAR(20) PRIMARY KEY,
        sname VARCHAR(50) NOT NULL,
        birth_date DATE,
        id_card VARCHAR(18) UNIQUE NOT NULL,
        address VARCHAR(200),
        dno VARCHAR(10) REFERENCES department(dno)
    )
    """)

    # 3. 课程表（course）
    conn.execute("""
    CREATE TABLE IF NOT EXISTS course (
        course_id VARCHAR(20) PRIMARY KEY,
        course_name VARCHAR(100) NOT NULL,
        dno VARCHAR(10) REFERENCES department(dno),
        credits DECIMAL(3,1) NOT NULL
    )
    """)

    # 4. 选课记录表（sc）
    conn.execute("""
    CREATE TABLE IF NOT EXISTS sc (
        sno VARCHAR(20) REFERENCES student(sno),
        course_id VARCHAR(20) REFERENCES course(course_id),
        grade DECIMAL(5,2),
        PRIMARY KEY (sno, course_id)
    )
    """)

    # 5. 好友关系表（friendship）
    conn.execute("""
    CREATE TABLE IF NOT EXISTS friendship (
        sno1 VARCHAR(20) REFERENCES student(sno),
        sno2 VARCHAR(20) REFERENCES student(sno),
        friend_time DATETIME NOT NULL,
        PRIMARY KEY (sno1, sno2),
        CHECK (sno1 < sno2)
    )
    """)

    # 6. 消息记录表（message）- mid 自增（DuckDB 原生方式）
    conn.execute("""
    CREATE TABLE IF NOT EXISTS message (
        mid INTEGER PRIMARY KEY,  -- 仅需 PRIMARY KEY，DuckDB 自动自增
        send_sno VARCHAR(20) REFERENCES student(sno),
        recv_sno VARCHAR(20) REFERENCES student(sno),
        content TEXT NOT NULL,
        send_time DATETIME NOT NULL
    )
    """)

    # 7. 转账记录表（transfer）- tid 自增（DuckDB 原生方式）
    conn.execute("""
    CREATE TABLE IF NOT EXISTS transfer (
        tid INTEGER PRIMARY KEY,  -- 仅需 PRIMARY KEY，DuckDB 自动自增
        from_sno VARCHAR(20) REFERENCES student(sno),
        to_sno VARCHAR(20) REFERENCES student(sno),
        amount DECIMAL(10,2) NOT NULL,
        transfer_time DATETIME NOT NULL
    )
    """)

    # 8. 登录记录表（login_log）- lid 自增（DuckDB 原生方式）
    conn.execute("""
    CREATE TABLE IF NOT EXISTS login_log (
        lid INTEGER PRIMARY KEY,  -- 仅需 PRIMARY KEY，DuckDB 自动自增
        sno VARCHAR(20) REFERENCES student(sno),
        login_time DATETIME NOT NULL
    )
    """)

    print("所有表结构创建完成！")


if __name__ == "__main__":
    create_all_tables()
    DBConnection.close_conn()  # 关闭连接