# 导入APIRouter
from fastapi import APIRouter, Request
from pydantic import BaseModel, Field
from typing import Optional
from fastapi import APIRouter, Request
from passlib.context import CryptContext
import aiomysql
# 实例化路由器:二级路由
user_router = APIRouter()


# 01. 注册
class RegisterData(BaseModel):
    phone: str = Field(..., description="手机号")
    password: str = Field(..., description="密码")
    username: Optional[str] = Field(None, description="默认用户名")

# 密码加密
pwd_context = CryptContext(schemes=["django_pbkdf2_sha256"], deprecated="auto")
@user_router.post("/register/")
async def register(userdata: RegisterData, request: Request):
    phone = userdata.phone
    password = userdata.password
    username = userdata.username
    
    # 获取数据库连接池
    pool = request.app.state.mysql_pool
    
    try:
        async with pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cursor:
                # 1. 检查手机号
                await cursor.execute("SELECT userID FROM userinfo WHERE phone = %s", (phone,))
                if await cursor.fetchone():
                    return {"code": 400, "msg": "该手机号已注册"}

                # 2. 密码加密
                hashed_pwd = pwd_context.hash(password)

                # 3. 插入数据 - 补全所有必填字段
                sql = """
                    INSERT INTO userinfo (
                        phone, password, username, 
                        gender, height, weight, 
                        diet_goal, health_condition,
                        is_active, created_at, updated_at
                    ) 
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, NOW(), NOW())
                """
                
                # 在 Django 中，如果你定义了 choices，Django 会在保存时自动处理。但在 FastAPI 中使用原生 SQL 插入时，你必须手动为这些没有默认值的必填字段提供值。
                values = (
                    phone, 
                    hashed_pwd, 
                    username,
                    'M',      # gender 默认男
                    0,      # height 默认0
                    0,       # weight 默认0
                    'keep',   # diet_goal 默认维持
                    '[]',     # health_condition 默认空 JSON 数组
                    0        # is_active
                )
                
                await cursor.execute(sql, values)
                await conn.commit()

                return {
                    "code": 200,
                    "msg": "注册成功"
                }
    except Exception as e:
        print("错误信息：", e)
        return {"code": 500, "msg": f"字段缺失或数据库错误: {str(e)}"}

# 02. 登录
class LoginData(BaseModel):
    phone: str
    password: str
import jwt
import datetime
from datetime import timezone, timedelta
from dotenv import load_dotenv
load_dotenv()
import os

# token 密钥
SECRET_KEY = os.environ["SECRET_KEY"]
@user_router.post("/login/")
async def login(userdata: LoginData, request: Request):
    phone = userdata.phone
    password = userdata.password
    
    pool = request.app.state.mysql_pool
    
    try:
        async with pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cursor:
                # 1. 查找用户
                sql = "SELECT * FROM userinfo WHERE phone = %s"
                await cursor.execute(sql, (phone,))
                user = await cursor.fetchone()
                
                if not user:
                    return {"code": 404, "msg": "用户不存在"}

                # 2. 验证密码 (pwd_context 会自动处理 Django 的 pbkdf2_sha256 格式)
                if pwd_context.verify(password, user['password']):
                    
                    # 判断资料是否完整
                    is_profile_completed = True if (user['height'] > 0 and user['weight'] > 0) else False
                    
                    # 3. 生成 JWT Token
                    now = datetime.now(timezone.utc)
                    payload = {
                        'userID': user['userID'],
                        'iat': now,
                        'exp': now + timedelta(days=7) # 7天过期
                    }
                    token = jwt.encode(payload, SECRET_KEY, algorithm='HS256')

                    # 4. 返回成功响应
                    return {
                        "code": 200,
                        "msg": "登录成功",
                        "data": {
                            "token": token,
                            "is_profile_completed": is_profile_completed, 
                            "user_height": user['height'],
                            "user_weight": user['weight'],
                            "user_diet_goal": user['diet_goal'],
                            "userInfo": {
                                "username": user['username'],
                                "phone": user['phone'],
                                "gender": user['gender'],
                                "avatar": user['avatar'] if user['avatar'] else ""
                            }
                        }
                    }
                else:
                    return {"code": 401, "msg": "密码错误"}

    except Exception as e:
        print("登录出错：", e)
        return {"code": 500, "msg": f"服务器内部错误: {str(e)}"}


# 03. 初始化资料
from pydantic import BaseModel, field_validator
from fastapi import Request, Depends
from utils.jwt import get_current_user

class ProfileInitData(BaseModel):
    gender: str
    height: float
    weight: float
    diet_goal: str

    # 可选
    @field_validator('height', 'weight')
    @classmethod
    def check_positive(cls, v):
        if v <= 0:
            raise ValueError("数值必须大于0")
        return v
@user_router.post("/init_profile/")
async def init_profile(
    userdata: ProfileInitData, 
    request: Request,
    current_user: dict = Depends(get_current_user) # 直接进行了鉴权
):
    # 1. 处理鉴权失败的情况
    if "error_code" in current_user:
        return {"code": current_user["error_code"], "msg": current_user["msg"]}

    # 2. 获取数据库连接池
    pool = request.app.state.mysql_pool
    user_id = current_user['userID']

    try:
        async with pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cursor:
                # 3. 执行更新操作 (UPDATE 语句)
                # 注意：FastAPI 的 Pydantic 已经帮我们把 userdata 里的 height/weight 转成了 float
                sql = """
                    UPDATE userinfo 
                    SET gender = %s, height = %s, weight = %s, diet_goal = %s, updated_at = NOW()
                    WHERE userID = %s
                """
                values = (
                    userdata.gender,
                    userdata.height,
                    userdata.weight,
                    userdata.diet_goal,
                    user_id
                )
                
                await cursor.execute(sql, values)
                await conn.commit()

                # 4. 返回符合前端预期的 JsonResponse
                return {
                    "code": 200,
                    "msg": "健康档案已更新",
                    "data": {
                        "is_profile_completed": True,
                        "height": userdata.height,
                        "weight": userdata.weight,
                        "diet_goal": userdata.diet_goal,
                        "gender": userdata.gender
                    }
                }

    except Exception as e:
        print(f"更新资料出错：{e}")
        return {"code": 500, "msg": f"服务器内部错误: {str(e)}"}

# 04. 更新用户基本资料
class UpdateBaseInfoData(BaseModel):
    username: Optional[str] = None
    gender: Optional[str] = None
    height: Optional[float] = None
    weight: Optional[float] = None
    diet_goal: Optional[str] = None
    avatar: Optional[str] = None

@user_router.post("/update_base_info/")
async def update_base_info(
    userdata: UpdateBaseInfoData, 
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    # 处理鉴权失败（如果 get_current_user 返回了错误字典）
    if "error_code" in current_user:
        return {"code": current_user["error_code"], "msg": current_user["msg"]}

    user_id = current_user['userID']
    pool = request.app.state.mysql_pool

    try:
        async with pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cursor:
                # 1. 业务校验（对应 Django 的 len(username) > 20）
                if userdata.username and len(userdata.username) > 20:
                    return {"code": 400, "msg": "昵称长度不能超过20个字符"}

                # 2. 动态构建 SQL 更新语句 (只更新前端传了的字段)
                update_fields = []
                values = []
                
                # 映射 Pydantic 模型到数据库字段
                field_map = {
                    "username": userdata.username,
                    "gender": userdata.gender,
                    "height": userdata.height,
                    "weight": userdata.weight,
                    "diet_goal": userdata.diet_goal,
                    "avatar": userdata.avatar
                }

                for field, value in field_map.items():
                    if value is not None:
                        update_fields.append(f"{field} = %s")
                        values.append(value)

                if not update_fields:
                    return {"code": 400, "msg": "没有提供要更新的字段"}

                # 3. 执行更新
                values.append(user_id)
                sql = f"UPDATE userinfo SET {', '.join(update_fields)}, updated_at = NOW() WHERE userID = %s"
                
                await cursor.execute(sql, tuple(values))
                await conn.commit()

                # 4. 查询更新后的数据返回给前端（同步缓存）
                await cursor.execute("SELECT * FROM userinfo WHERE userID = %s", (user_id,))
                new_user = await cursor.fetchone()

                return {
                    "code": 200,
                    "msg": "资料更新成功",
                    "data": {
                        "username": new_user['username'],
                        "gender": new_user['gender'],
                        "height": new_user['height'],
                        "weight": new_user['weight'],
                        "diet_goal": new_user['diet_goal'],
                        "avatar": new_user['avatar'] if new_user['avatar'] else "",
                        "is_profile_completed": True if (new_user['height'] and new_user['weight']) else False
                    }
                }

    except Exception as e:
        print(f"更新资料异常: {e}")
        return {"code": 500, "msg": f"服务器内部错误: {str(e)}"}

# 05. 用户额外信息补充
class HealthConditionData(BaseModel):
    health_condition: str = Field(..., description="健康状况")

# --- 情况 A：获取档案 (GET) ---
@user_router.get("/health_condition/")
async def get_health_condition(
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    # 鉴权校验
    if "error_code" in current_user:
        return {"code": current_user["error_code"], "msg": current_user["msg"]}
    
    # 对应 Django 的 user.health_condition or ""
    # current_user 是在 get_current_user 中从数据库查出来的字典
    health_data = current_user.get('health_condition') or ""
    
    return {
        "code": 200,
        "msg": "获取成功",
        "data": health_data
    }

# --- 情况 B：更新档案 (POST) ---
@user_router.post("/health_condition/")
async def update_health_condition(
    userdata: HealthConditionData,
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    # 鉴权校验
    if "error_code" in current_user:
        return {"code": current_user["error_code"], "msg": current_user["msg"]}

    user_id = current_user['userID']
    pool = request.app.state.mysql_pool

    try:
        async with pool.acquire() as conn:
            async with conn.cursor() as cursor:
                # 执行更新语句
                sql = "UPDATE userinfo SET health_condition = %s, updated_at = NOW() WHERE userID = %s"
                await cursor.execute(sql, (userdata.health_condition, user_id))
                await conn.commit()
                
                return {
                    "code": 200, 
                    "msg": "档案同步成功"
                }
    except Exception as e:
        print(f"健康档案更新失败: {e}")
        return {"code": 500, "msg": f"服务器错误: {str(e)}"}

# 头像上传
from fastapi import  File, UploadFile
# 物理存储路径（根据你的项目目录调整）
AVATAR_DIR = "/app/static/avater"
os.makedirs(AVATAR_DIR, exist_ok=True)

@user_router.post("/upload_avatar/")
async def upload_avatar(
    request: Request,
    avatar: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    # 1. 鉴权检查
    if "error_code" in current_user:
        return {"code": current_user["error_code"], "msg": current_user["msg"]}

    user_id = current_user['userID']

    try:
        # 2. 构造文件名
        # 使用 userID 命名可以实现“覆盖更新”，或者加时间戳防止缓存
        file_ext = os.path.splitext(avatar.filename)[1]
        if not file_ext:
            file_ext = ".jpg" # 默认后缀
            
        file_name = f"user_{user_id}{file_ext}"
        file_full_path = os.path.join(AVATAR_DIR, file_name)

        # 3. 异步写入文件到磁盘
        async with aiofiles.open(file_full_path, 'wb') as out_file:
            content = await avatar.read()
            await out_file.write(content)

        # 4. 构造存入数据库的相对路径
        relative_path = f"/static/avater/{file_name}"

        # 5. 更新数据库
        pool = request.app.state.mysql_pool
        async with pool.acquire() as conn:
            async with conn.cursor() as cursor:
                sql = "UPDATE userinfo SET avatar = %s WHERE userID = %s"
                await cursor.execute(sql, (relative_path, user_id))
                await conn.commit()

        return {
            "code": 200,
            "msg": "头像更新成功",
            "url": relative_path  # 返回给前端预览
        }

    except Exception as e:
        print(f"上传头像异常: {str(e)}")
        return {
            "code": 500, 
            "msg": f"上传头像异常"
        }
        

# 06. 饮食笔记

import re
import base64
import aiofiles
from openai import OpenAI
from datetime import datetime


# 设置图片保存路径
UPLOAD_DIR = "/app/static/diet_logs"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@user_router.post("/diet_note/")
async def diet_note(
    request: Request,
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    # 1. 鉴权校验
    if "error_code" in current_user:
        return {"code": current_user["error_code"], "msg": current_user["msg"]}
    
    user_id = current_user['userID']

    # 2. 保存图片到本地磁盘
    # 生成唯一文件名防止覆盖
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    file_name = f"user_{user_id}_{timestamp}_{file.filename}"
    file_path = os.path.join(UPLOAD_DIR, file_name)
    
    try:
        async with aiofiles.open(file_path, 'wb') as out_file:
            content = await file.read()  # 读取上传的内容
            await out_file.write(content)

        # 3. 将图片转为 Base64 用于 AI 调用
        base64_image = base64.b64encode(content).decode("utf-8")

        # 4. 构建 AI 提示词（结合用户的健康背景）
        user_context = f"用户背景：{current_user.get('gender')}，病史：{current_user.get('health_condition')}。"
        prompt = f"{user_context} 请分析这张饮食图片。识别食物名称、估算分量，并给出总热量（数值+kcal单位）。最后请以简洁的文案描述营养建议。"

        # 5. 调用 Qwen-VL (建议在生产环境使用异步调用，这里展示同步逻辑)
        client = OpenAI(
            api_key=os.environ.get("DASHSCOPE_API_KEY"),
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"
        )

        completion = client.chat.completions.create(
            model="qwen-vl-plus",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}}
                    ]
                }
            ]
        )

        full_reply = completion.choices[0].message.content

        # 6. 提取热量 (沿用你的正则逻辑)
        all_calories = re.findall(r'(\d+)\s*kcal', full_reply, re.I)
        nums = [int(n) for n in all_calories]
        estimated_cal = float(nums[-1] if len(nums) > 0 else 0) # 简化：取最后一个通常是总计

        # 7. 存入 MySQL 数据库
        pool = request.app.state.mysql_pool
        relative_path = f"/static/diet_logs/{file_name}" # 存入数据库的相对路径

        async with pool.acquire() as conn:
            async with conn.cursor() as cursor:
                sql = """
                    INSERT INTO dietrecord (user_id, image, ai_analysis, estimated_calories, is_deleted, created_at, updated_at)
                    VALUES (%s, %s, %s, %s, 0, NOW(), NOW())
                """

                # 执行时传入对应的变量
                await cursor.execute(sql, (
                    user_id,           # 对应 user_id
                    relative_path,     # 对应 image
                    full_reply,        # 对应 ai_analysis
                    estimated_cal      # 对应 estimated_calorie
                ))
                await conn.commit()
                record_id = cursor.lastrowid

        return {
            "code": 200,
            "msg": "识别成功",
            "data": {
                "id": record_id,
                "analysis": full_reply,
                "calories": estimated_cal,
                "image_url": relative_path
            }
        }

    except Exception as e:
        print(f"AI识别出错: {str(e)}")
        return {"code": 500, "msg": f"AI 分析失败: {str(e)}"}

# 07. 发送验证码
import random
import time
from typing import Dict
from fastapi import Body
# 简单的内存缓存，实际生产环境请使用 Redis 或其他缓存系统
VERIFY_CODES: Dict[str, dict] = {}
@user_router.post("/send_reset_code/")
async def send_reset_code(
    request: Request,
    payload: dict = Body(...)
):
    try:
        phone = payload.get('phone')
        if not phone:
            return {"code": 400, "msg": "手机号不能为空"}

        # 1. 检查用户是否存在 (使用你配置好的 MySQL 连接池)
        pool = request.app.state.mysql_pool
        async with pool.acquire() as conn:
            async with conn.cursor() as cursor:
                await cursor.execute("SELECT userID FROM userinfo WHERE phone = %s", (phone,))
                user = await cursor.fetchone()
                if not user:
                    return {"code": 404, "msg": "该手机号未注册"}

        # 2. 生成 6 位随机验证码
        code = str(random.randint(100000, 999999))

        # 3. 存入模拟缓存 (设置 60 秒过期)
        cache_key = f"reset_{phone}"
        VERIFY_CODES[cache_key] = {
            "code": code,
            "expire": time.time() + 60  # 当前时间 + 60秒
        }

        # 4. 模拟发送短信
        print(f"DEBUG: 手机号 {phone} 的重置验证码为 {code}，60秒内有效")

        return {
            "code": 200, 
            "msg": "验证码已发送",
            "dev_code": code # 开发阶段调试
        }

    except Exception as e:
        print(f"发送验证码报错: {e}")
        return {"code": 500, "msg": f"服务器错误: {str(e)}"}

# 08. 重置密码
# 配置密码加密上下文
pwd_context = CryptContext(schemes=["django_pbkdf2_sha256"], deprecated="auto")

@user_router.post("/forget/")
async def forgot_password(
    request: Request,
    payload: dict = Body(...)
):
    try:
        phone = payload.get('phone')
        code_client = payload.get('code')
        new_password = payload.get('password')

        if not all([phone, code_client, new_password]):
            return {"code": 400, "msg": "参数不完整"}

        # 1. 校验验证码是否存在及是否过期
        cache_key = f"reset_{phone}"
        record = VERIFY_CODES.get(cache_key)

        if not record:
            return {"code": 400, "msg": "验证码已过期或未获取"}
        
        # 检查是否在 60 秒有效期内
        if time.time() > record["expire"]:
            del VERIFY_CODES[cache_key] # 清理过期数据
            return {"code": 400, "msg": "验证码已过期，请重新获取"}

        # 2. 校验验证码是否正确
        if str(code_client) != str(record["code"]):
            return {"code": 400, "msg": "验证码错误"}

        # 3. 更新数据库
        pool = request.app.state.mysql_pool
        async with pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cursor: # 建议用 DictCursor 方便取值
                # 注意：这里需要把 password 也查出来进行对比
                await cursor.execute("SELECT userID, password FROM userinfo WHERE phone = %s", (phone,))
                user = await cursor.fetchone()
                
                if not user:
                    return {"code": 404, "msg": "用户不存在"}

                # --- [新增：检查新密码是否与旧密码相同] ---
                old_hashed_password = user['password']
                # verify(明文, 哈希值) -> 返回 True 说明一样
                if pwd_context.verify(new_password, old_hashed_password):
                    return {"code": 400, "msg": "新密码不能与旧密码相同"}
                # ------------------------------------------

                # 使用 django_pbkdf2_sha256 对新密码进行加密
                hashed_password = pwd_context.hash(new_password)
                
                # 执行更新
                update_sql = "UPDATE userinfo SET password = %s WHERE phone = %s"
                await cursor.execute(update_sql, (hashed_password, phone))
                await conn.commit()

        # 4. 成功后立即删除验证码缓存，防止重复使用
        if cache_key in VERIFY_CODES:
            del VERIFY_CODES[cache_key]

        return {"code": 200, "msg": "密码重置成功"}

    except Exception as e:
        print(f"重置密码报错: {e}")
        return {"code": 500, "msg": f"服务器错误: {str(e)}"}

