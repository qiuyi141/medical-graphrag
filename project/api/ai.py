# 导入APIRouter
from fastapi import APIRouter, Request,Query, Depends
import os
from openai import OpenAI
# 开启流式传输
from fastapi.responses import StreamingResponse
from utils.Qwen_llm import QwenLLM
import aiomysql
from utils.processor import MedicalProcessor

# 实例化路由器:二级路由
router = APIRouter()

# 将图片编码为Base64字符串，以便在大模型中进行推理
import base64
import aiofiles
from pathlib import Path

# 定义的上传目录
UPLOAD_DIR = Path("/app/static/uploads")

async def encode_image(file_url: str) -> str:
    """
    根据返回的 file_url 获取本地文件的 Base64 编码
    file_url 格式如: /static/uploads/uuid.jpg
    """
    # 1. 从 URL 提取文件名 (例如: uuid.jpg)
    filename = Path(file_url).name
    # 2. 拼接完整的物理路径
    file_path = UPLOAD_DIR / filename
    
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="图片文件不存在")
    
    # 3. 异步读取文件内容
    async with aiofiles.open(file_path, "rb") as f:
        content = await f.read()
        return base64.b64encode(content).decode("utf-8")

# 构建请求体
from pydantic import BaseModel
class chatData(BaseModel):
    query: str
    file_url: str | None = None
    wed:int
    deepthink:int
    topicid:int
    user_goal:str

from utils.jwt import get_current_user
# 定义路由器和函数
@router.post("/ai/")
async def ai_root(userdata: chatData, request: Request, current_user: dict = Depends(get_current_user)):
    # 1. 统一处理鉴权失败
    if "error_code" in current_user:
        return {"code": current_user["error_code"], "msg": current_user["msg"]}

    user_id = current_user.get('userID')
    # print(userdata.query)
    query = userdata.query
    enable_search = userdata.wed
    enable_thinking = userdata.deepthink
    topic_id = userdata.topicid

    # 获取上传图片的URL
    image_url = userdata.file_url

    pool = request.app.state.mysql_pool

    # 添加主题到数据库
    if topic_id == 0:
        async with pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cursor:
                # 执行sql语句
                await cursor.execute(
                    """
                    INSERT INTO topic 
                    (title, user_id, is_deleted, created_at, updated_at) 
                    VALUES (%s, %s, 0, NOW(), NOW())
                    """,
                    (query,user_id)
                )
            # 获取自增主键，就是topicID
            topic_id = cursor.lastrowid
    
    # 从数据库获取最近 3 轮对话历史 ---
    history = []
    async with pool.acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cursor:
            # 这里的逻辑是：查询该主题下最新的 6 条记录，并按时间升序排列
            await cursor.execute(
                """
                SELECT role, content FROM (
                    SELECT role, content, created_at 
                    FROM chatmessage 
                    WHERE topic_id = %s AND is_deleted = 0 
                    ORDER BY created_at DESC 
                    LIMIT 6
                ) AS tmp ORDER BY created_at ASC
                """, 
                (topic_id,)
            )
            history_rows = await cursor.fetchall()
            for row in history_rows:
                history.append({"role": row['role'], "content": row['content']})

    # 存入用户的提问
    async with pool.acquire() as conn:
        async with conn.cursor() as cursor:
            await cursor.execute(
                "INSERT INTO chatmessage (role, content, topic_id, is_deleted, created_at, updated_at) " \
                "VALUES ('user', %s, %s, 0, NOW(), NOW())",
                (query, topic_id)
            )
    
    # 流式推理，客户端就应该使用SSE协议实现，客户端使用Fetch方法实现不定时读数据

    # 获取参考资料
    # 转换性别 (M -> 男性, F -> 女性)
    gender_map = {"M": "男性", "F": "女性"}
    gender_str = gender_map.get(current_user.get('gender'), "未知")

    # 构建 user_context 供 AI 使用
    user_context = {
        "age": f"{current_user.get('age', '未知')}岁",
        "gender": gender_str,
        "medical_history": current_user.get('health_condition') or "无", # 对应你的 diseases
        "bmi": current_user.get('bmi', '未知'),
        "bmi_status": current_user.get('bmi_status', '未知'),
        "extra_info": current_user.get('extra_info') or "无"
    }
    medical_processor = MedicalProcessor()
    # 结构：[核心主诉] + [用户特征描述]
    enhanced_query = (
        f"{query} "
        f"(患者信息: {user_context.get('gender', '')}, "
        f"{user_context.get('age', '')}, "
        f"既往病史: {user_context.get('medical_history', '')})"
    )
    reference_material = medical_processor.get_grounded_context(enhanced_query)
    messages = [
        {
            "role": "system", 
            "content": (
                "# 角色：资深医学主任\n"
                "你是一个拥有临床背景的专家。你的任务是基于用户主诉和参考资料，提供最核心的风险评估与个性化建议。\n\n"
                f"### 当前咨询者画像\n【{user_context}】\n\n" 

                "## 核心交互原则（按需回答）\n"
                "### 回答约束\n"
                "1. 必须优先结合咨询者画像进行分析。\n"
                "2. 严格核对参考资料中的适用人群。若资料提及‘女性’但画像为‘男性’，或属于该年龄段不适用的治疗建议，请自动剔除该信息。\n"
                "3. 针对既往病史（如高血压），在给出的营养建议中必须包含相关的干预逻辑（如低盐饮食）。"
                
                "1. **高危识别（最高优先级）**：\n"
                "   - 只有当参考资料明确指向急重症（如心梗、脑卒中、板状腹）时，才在开头进行【红色警示】。若只是普通感冒或慢性病，严禁过度恐慌化表达。\n\n"
                
                "2. **精准语义映射**：\n"
                "   - 翻译用户大白话。例如：用户说‘喘不上气’，你回复时应提到‘您描述的呼吸困难...’。不要罗列术语表，要在对话中自然整合。\n\n"

                "3. **动态方案生成**：\n"
                "   - **若用户问‘是什么病’**：分析资料，按可能性由高到低引导。若资料不符（如男性匹配到乳腺疾病），直接忽略该资料。\n"
                "   - **若用户问‘怎么吃’**：给出 3-5 条关键‘宜/忌’清单，并简述理由。禁止提供冗长的全套食谱，除非被明确要求。\n"
                "   - **若用户只是闲聊**：保持专业且简短，引导其描述具体症状。\n\n"

                "## 表达风格约束\n"
                "- **去模板化**：禁止每次都使用‘首先、其次、最后’这种死板结构。根据问题的侧重点直接切入主题。\n"
                "- **信噪比优化**：只处理与用户症状强相关的参考资料。丢弃所有无关的检索噪音（如‘乳头乳晕角化’）。\n"
                "- **专业口语化**：像在诊室面对面交流一样。多用‘建议您观察一下...’、‘饮食上可以多关注...’。"
            )
        },
    ]
    # 放入历史对话
    if history:
        messages.extend(history)

    if reference_material:
        messages.append({
            "role": "system", 
            "content": f"请结合以下检索到的事实进行回答：{reference_material}，如果用户当前性别、年龄等不符合疾病规则，请忽略。"
        })
    qwen = QwenLLM()

    model = 'qwen-plus'
    if image_url:
            model = "qwen3-vl-plus"
            # 获取后缀名 (如 jpg, png)
            ext = Path(image_url).suffix.lstrip('.')
            
            # 调用上面的异步读取函数
            base64_data = await encode_image(image_url)
            
            messages.append({
                "role": "user",
                "content": [
                    {
                        "type": "image_url", 
                        "image_url": {"url": f"data:image/{ext};base64,{base64_data}"}
                    },
                    {"type": "text", "text": query},
                ]
            })
    else:
        messages.append({"role": "user", "content": query})
    
    bot_response = await qwen.inference(model=model, 
                                  messages=messages, 
                                  stream=True,
                                  enable_search=enable_search, 
                                  enable_thinking=enable_thinking)
    # 定义一个返回客户端的数据函数功能
    async def event_stream():
        content = ""
        try:
            # 响应主题ID到客户端
            yield "data:<topic_id>" + str(topic_id)+ "</topicid>\n\n"
            async for chunk in bot_response:
                if chunk.choices:
                    delta = chunk.choices[0].delta or ""
                    # print("内容块",delta)
                    if delta and delta.content:
                        content += delta.content
                        # SSE协议要求：必须以"data:"开头,\n\n结尾
                        yield f"data:{delta.content.replace("\n", "\\n")}\n\n"

            # 填入大模型回答
            async with pool.acquire() as conn:
                async with conn.cursor() as cursor:
                    await cursor.execute(
                        "INSERT INTO chatmessage (role, content, topic_id, is_deleted, created_at, updated_at) VALUES ('assistant', %s, %s, 0, NOW(), NOW())",
                        (content, topic_id)
                    )
        except Exception as e:
            print("错误信息：", e)
        finally:
            yield "data:[---DONE---]\n\n"
    response = StreamingResponse(
        event_stream(), 
        media_type="text/event-stream", # SSE协议
        headers={
            "Cache-Control": "no-cache", # 不缓存
            "Connection": "keep-alive", # 保持连接
            "x-Accel-Buffering": "no"  # 关闭缓冲区，实时传输
        })
    return response


# 文件上传
import os
import uuid
from fastapi import UploadFile, File, HTTPException
from pathlib import Path
# 定义上传目录（对应容器内的路径）
UPLOAD_DIR = Path("/app/static/uploads")
# 确保目录存在
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
@router.post("/upload/")
async def upload_file(file1: UploadFile = File(...), current_user: dict = Depends(get_current_user)):
    # 鉴权校验
    if "error_code" in current_user:
        return {"code": current_user["error_code"], "msg": current_user["msg"]}
    try:
        # 1. 获取文件后缀并生成随机文件名
        original_filename = file1.filename
        ext = os.path.splitext(original_filename)[1]
        new_filename = f"{uuid.uuid4().hex}{ext}"
        
        # 2. 定义完整的保存路径
        file_path = UPLOAD_DIR / new_filename
        
        # 3. 使用异步方式保存文件内容
        # file.read() 是异步的，适合 FastAPI 的高性能处理
        content = await file1.read()
        with open(file_path, "wb") as f:
            f.write(content)
            
        # 4. 构造返回的 URL
        # 注意：这里的 /static/ 路径需要你在 main.py 中挂载才能访问
        file_url = f"/static/uploads/{new_filename}"
        
        return {
            "status": "success", 
            "file_url": file_url,
            "filename": original_filename
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"上传失败: {str(e)}")


# 获取主题信息
@router.get("/history/")
async def get_topic_history(request: Request, current_user: dict = Depends(get_current_user)):
    # 1. 统一处理鉴权失败
    if "error_code" in current_user:
        return {"code": current_user["error_code"], "msg": current_user["msg"]}

    user_id = current_user.get('userID')

    pool = request.app.state.mysql_pool
    try:
        # 2. 获取数据库连接
        async with pool.acquire() as conn:
            # 使用 DictCursor 使每一行数据都成为字典形式
            async with conn.cursor(aiomysql.DictCursor) as cursor:
                # 3. 编写 SQL 语句
                # 排序条件：按创建时间倒序排（最新的在最前）
                sql = """
                    SELECT topicID, title, created_at 
                    FROM topic 
                    WHERE user_id = %s AND is_deleted = 0 
                    ORDER BY created_at DESC
                """
                await cursor.execute(sql, (user_id,))
                
                # 4. 将查询结果存放在 raw_data 列表中
                raw_data = await cursor.fetchall()
            historylist = [
            {
                "topicid": item["topicID"],
                "title": item["title"]
            }
            for item in raw_data
        ]
                
        # 5. 以指定的格式返回结果
        return {
            "status": "success", 
            "historylist": historylist
        }

    except Exception as e:
        print(f"查询历史记录出错：{e}")


# 前端发的是 application/json 且带有数据体，你必须使用 @router.post。
class TopicRequest(BaseModel):
    topic_id: int

@router.post("/detail/")
# 获取主题下的历史消息
async def get_chat_detail(request: Request, item: TopicRequest, current_user: dict = Depends(get_current_user)):
    # 处理鉴权失败
    if "error_code" in current_user:
        return {"code": current_user["error_code"], "msg": current_user["msg"]}
    # 1. 获取数据库连接池
    topic_id = item.topic_id
    print("对应主题ID：",topic_id)
    pool = request.app.state.mysql_pool
    
    try:
        # 2. 从池中获取连接
        async with pool.acquire() as conn:
            # 使用 DictCursor 自动将查询结果映射为字典
            async with conn.cursor(aiomysql.DictCursor) as cursor:
                # 3. 编写查询 SQL
                # 筛选条件：指定的 topic_id 且未逻辑删除
                # 排序条件：按创建时间正序排 (ASC)，保证对话逻辑正确
                sql = """
                    SELECT role, content 
                    FROM chatmessage 
                    WHERE topic_id = %s AND is_deleted = 0 
                    ORDER BY created_at ASC
                """
                await cursor.execute(sql, (topic_id,))
                
                # 4. 获取所有消息记录
                # fetchall() 返回的结果已经是列表套字典格式，例如:
                # [{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}]
                messages = await cursor.fetchall()
                
        # 5. 返回指定的 JSON 格式
        return {
            "status": "success", 
            "messages": messages
        }

    except Exception as e:
        print(f"获取聊天详情出错：{e}")

