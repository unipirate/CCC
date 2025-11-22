# 使用官方 Python 镜像作为基础
FROM python:3.11-slim

# 设置工作目录xx
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libxml2-dev libxslt1-dev \
    libffi-dev libssl-dev \
    && rm -rf /var/lib/apt/lists/*


WORKDIR /app


# 拷贝依赖文件
COPY requirements.txt .

# 安装依赖（含 PRAW、Vader、pandas、tqdm 等）
RUN pip install --no-cache-dir -r requirements.txt

# 拷贝所有 Python 源码文件到容器中
COPY *.py ./

# 设置默认执行命令（可改为任意一个）
CMD ["sh", "-c", "python3 MastodonCollectionES.py && wait"]


