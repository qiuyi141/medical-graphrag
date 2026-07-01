import jwt
from fastapi import Request
import aiomysql
from dotenv import load_dotenv
load_dotenv()
import os

# 建议定义一个公共的 Secret Key
SECRET_KEY = os.environ["SECRET_KEY"]

async def get_current_user(request: Request):
    """
    FastAPI 依赖项：从 Header 中提取并验证 Token
    """
    # 1. 获取 Authorization 请求头
    auth_header = request.headers.get('Authorization')
    
    if not auth_header or not auth_header.startswith('Bearer '):
        # 这里可以直接 return 字典，或者抛出异常
        return {"error_code": 401, "msg": "未登录或登录已失效"}

    token = auth_header.split(' ')[1]

    try:
        # 2. 解码 Token
        payload = jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
        user_id = payload.get('userID')
        
        if not user_id:
            return {"error_code": 401, "msg": "无效的凭证"}

        # 3. 查库获取用户信息
        pool = request.app.state.mysql_pool
        async with pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cursor:
                await cursor.execute("SELECT * FROM userinfo WHERE userID = %s", (user_id,))
                user = await cursor.fetchone()
                
        if not user:
            return {"error_code": 401, "msg": "用户不存在"}
        
        # 返回用户信息，它会被注入到具体的路由函数参数中
        return user

    except jwt.ExpiredSignatureError:
        return {"error_code": 401, "msg": "登录已过期，请重新登录"}
    except jwt.InvalidTokenError:
        return {"error_code": 401, "msg": "无效的凭证"}
    except Exception as e:
        return {"error_code": 500, "msg": f"鉴权异常: {str(e)}"}
