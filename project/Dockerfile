# 使用官方 Python 3.12 slim 镜像
FROM python:3.12-slim

# 设置工作目录
WORKDIR /app

# 拷贝依赖文件并安装
COPY requirements.txt .
RUN pip install --upgrade pip &&\
    pip install -r requirements.txt \
    -i https://pypi.tuna.tsinghua.edu.cn/simple

# 拷贝项目代码
COPY . .

# 默认执行命令
CMD ["python", "main.py"]
