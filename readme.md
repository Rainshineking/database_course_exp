student_course_system/
│
├── db.py               # 数据库连接+表结构（已完成）
├── data_handler.py     # 数据导入+测试数据生成（含接口）
├── student_api.py      # 学生功能接口（选课、查成绩等）
├── social_api.py       # 社交功能接口（好友、消息、转账）
├── admin_api.py        # 管理员功能接口（录入课程、成绩等）
├── query_api.py        # 复杂查询接口（推荐、转账统计）
├── utils.py            # 工具函数（参数验证、时间处理）
├── api_docs.py         # 接口汇总说明（供文档使用）
├── main.py             # 接口调用示例（演示如何使用）
└── requirements.txt    # 项目依赖（已完成）