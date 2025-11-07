"""系统接口汇总文档：包含所有功能接口的说明"""

SYSTEM_INTERFACES = {
    "学生功能接口": [
        {
            "接口名称": "student_login",
            "功能描述": "学生登录系统并记录登录时间",
            "参数": [
                {"名称": "sno", "类型": "str", "说明": "学号（2023开头的8位数字）"}
            ],
            "返回值": "字典：{success: bool, message: str, data: 登录时间字符串}",
            "示例": 'student_login("20230001") → {"success": True, "message": "登录成功", "data": "2025-10-31 15:30:00"}'
        },
        {
            "接口名称": "select_course",
            "功能描述": "学生选择课程（向选课表插入记录）",
            "参数": [
                {"名称": "sno", "类型": "str", "说明": "学号"},
                {"名称": "course_id", "类型": "str", "说明": "课程号（如CS101）"}
            ],
            "返回值": "字典：{success: bool, message: str}",
            "示例": 'select_course("20230001", "CS101") → {"success": True, "message": "选课成功：CS101"}'
        },
        # 其他学生接口...
    ],
    "社交功能接口": [
        {
            "接口名称": "add_friend",
            "功能描述": "添加好友并记录成为好友的时间",
            "参数": [
                {"名称": "sno1", "类型": "str", "说明": "发起方学号"},
                {"名称": "sno2", "类型": "str", "说明": "接收方学号"}
            ],
            "返回值": "字典：{success: bool, message: str, data: {friend_time: str}}",
            "示例": 'add_friend("20230001", "20230002") → {"success": True, "message": "添加好友成功", ...}'
        },
        # 其他社交接口...
    ]
    # 可继续添加管理员接口、查询接口...
}

def print_api_docs():
    """打印所有接口文档（用于调试）"""
    for category, apis in SYSTEM_INTERFACES.items():
        print(f"\n====={category}=====")
        for api in apis:
            print(f"接口名称：{api['接口名称']}")
            print(f"功能描述：{api['功能描述']}")
            print("参数：")
            for param in api['参数']:
                print(f"  - {param['名称']}（{param['类型']}）：{param['说明']}")
            print(f"返回值：{api['返回值']}")
            print(f"示例：{api['示例']}\n")


if __name__ == "__main__":
    print_api_docs()  # 运行可查看接口文档