# 数据库配置
MYSQL_CONFIG = {
    "host": "172.21.139.15",
    "port": 3306,
    "user": "root",
    "password": "123456",
    "db": "dietproject",
    "charset": "utf8mb4",
}

SECRET_KEY = "tP6vZ9qL!k@3#H1sN8$wB4&uQ7^yE2r"
ALGORITHM = "HS256"

# 词向量模型配置
MILVEC_CONFIG = {
    # URL为Milvus服务地址(本次使用的为Milvus容器)
    "url": "http://172.21.139.15:19530/",
}
