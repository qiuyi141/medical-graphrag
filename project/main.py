from fastapi import FastAPI
from contextlib import asynccontextmanager
from db.mysql import create_mysql_pool
import uvicorn
# 创建mysql生命周期函数
@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时执行
    app.state.mysql_pool = await create_mysql_pool()
    yield
    # 关闭时执行
    app.state.mysql_pool.close()
    await app.state.mysql_pool.wait_closed()


app = FastAPI(lifespan=lifespan)
# 静态资源访问
from fastapi.staticfiles import StaticFiles
app.mount(
    "/static", # 这里的路径决定了 URL 怎么写 (例如: http://ip:8000/static/...)
    StaticFiles(directory="/app/static"), # 这里的路径是服务器上真实的物理文件夹
    name="static"
)

# 开启CORS
from fastapi.middleware.cors import CORSMiddleware
# 跨域配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 允许所有来源
    allow_credentials=False,  # 不允许携带cookie(理解为自带的token、证书等。设置为False更安全，使用自己的认证方式)
    allow_methods=["*"],  # 允许所有方法
    allow_headers=["*"],  # 允许所有请求头
)

# 导入并注册子路由：ai.py中实现的router
from api.ai import router
# 启动子路由
app.include_router(router, prefix="/api")  # 设置前缀为/api
from user.person import user_router
app.include_router(user_router, prefix="/user")



