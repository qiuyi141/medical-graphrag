import aiomysql
from core.config import MYSQL_CONFIG

async def create_mysql_pool():
    return await aiomysql.create_pool(
        **MYSQL_CONFIG,
        autocommit=True, # 自动提交，自动使用sql语句
        minsize=5, # 最小连接池数量
        maxsize=20,
    )