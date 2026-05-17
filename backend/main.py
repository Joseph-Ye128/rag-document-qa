"""
main.py — FastAPI 后端入口文件

职责：
  1. 创建 FastAPI 应用实例
  2. 配置跨域（CORS）中间件，允许前端访问
  3. 定义三个 API 接口：列出文档、上传文档、问答
  4. 服务启动时初始化 RAG 索引

请求流程：
  浏览器 → Next.js 代理 → FastAPI → rag_service → 返回结果
"""
from config import UPLOAD_DIR, ALLOWED_EXTENSIONS, CHROMA_PERSIST_DIR
from dotenv import load_dotenv
load_dotenv()
# 必须放在最顶部，第一个执行。
# load_dotenv() 读取 .env 文件，把里面的键值对加载成系统环境变量。
# 必须在其他 import 之前调用，因为 config.py 在被 import 时就会执行
# os.getenv("GROQ_API_KEY")，如果这时 .env 还没加载，就读不到 Key。

import os
import shutil
# shutil 是 Python 内置模块，提供文件操作功能。
# 这里用 shutil.copyfileobj() 把上传的文件内容复制到磁盘。

from fastapi import FastAPI, UploadFile, File, HTTPException
# FastAPI   — 创建应用实例的主类
# UploadFile — 专门处理文件上传的类型，提供文件流读取
# File       — 声明某个参数是上传文件的装饰器
# HTTPException — 抛出 HTTP 错误（如 400 Bad Request）

from fastapi.middleware.cors import CORSMiddleware
# CORS（跨域资源共享）中间件。
# 浏览器的安全策略：不同"源"（域名+端口）之间的请求默认被拦截。
# 前端在 localhost:3000，后端在 localhost:8000，端口不同 = 不同源，
# 所以需要 CORS 中间件告诉浏览器"允许前端访问后端"。

from models import ChatRequest, UploadResponse, DocumentListResponse
# 从 models.py 导入数据结构定义。

from rag_service import init_index, load_documents, query
# 从 rag_service.py 导入三个核心函数：
#   init_index    — 初始化向量索引
#   load_documents — 加载文档并建立索引
#   query          — 执行问答

from config import UPLOAD_DIR, ALLOWED_EXTENSIONS
# 从 config.py 导入配置常量。


# ── 创建 FastAPI 应用 ────────────────────────────────────────────────────────

app = FastAPI(title="公司文档问答系统", version="1.0.0")
# 创建 FastAPI 应用实例，相当于整个后端服务的"大门"。
# title 和 version 会显示在自动生成的 API 文档页面（访问 /docs 可以看到）。


# ── 配置 CORS ────────────────────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    # 只允许来自 localhost:3000（前端地址）的请求通过。
    # 如果部署上线，这里要改成真实的前端域名，比如 "https://yoursite.com"。
    # 不能写 "*"（允许所有来源），因为那样任何网站都能调用你的后端。

    allow_methods=["*"],
    # 允许所有 HTTP 方法：GET、POST、PUT、DELETE 等。

    allow_headers=["*"],
    # 允许所有请求头，包括 Content-Type、Authorization 等。
)


# ── 启动事件 ─────────────────────────────────────────────────────────────────

@app.on_event("startup")
def startup():
    """
    服务启动时自动执行一次，初始化 RAG 索引。

    为什么要在启动时初始化？
      init_index() 需要连接 ChromaDB、加载嵌入模型，比较耗时。
      放在启动阶段做一次，之后每次请求直接用已初始化的实例，不需要重复初始化。
      如果放在每次请求里初始化，每次问答都要等几秒，体验很差。

    注意：@app.on_event("startup") 在新版 FastAPI 中已废弃，
      推荐用 lifespan 上下文管理器，但功能是一样的，这里先这样用。
    """
    init_index()
    print("RAG 问答系统已就绪")


# ── API 接口：列出文档 ───────────────────────────────────────────────────────

@app.get("/api/documents", response_model=DocumentListResponse)
def list_documents():
    """
    GET /api/documents
    返回所有已上传文档的文件名列表。

    实现逻辑：
      直接扫描 uploads/ 目录，列出符合格式的文件。
      不查数据库，直接读文件系统，简单可靠。

    response_model=DocumentListResponse 的作用：
      告诉 FastAPI 返回值要符合 DocumentListResponse 的格式，
      FastAPI 会自动做序列化，并在 /docs 页面展示返回格式说明。
    """
    docs = []
    if os.path.exists(UPLOAD_DIR):
        # 先判断 uploads/ 目录存在才列出，否则 os.listdir 会报错。
        docs = [
            f for f in os.listdir(UPLOAD_DIR)
            # os.listdir() 列出目录里所有文件名。
            if os.path.splitext(f)[1].lower() in ALLOWED_EXTENSIONS
            # os.path.splitext("报告.PDF") 返回 ("报告", ".PDF")，
            # [1] 取扩展名，.lower() 转小写，
            # 这样 .PDF 和 .pdf 都能被识别。
        ]
    return DocumentListResponse(documents=docs)

@app.delete("/api/documents/{filename}")
def delete_document(filename: str):
    """删除指定文档及其向量数据"""
    global _index
    
    # 删除上传的文件
    file_path = os.path.join(UPLOAD_DIR, filename)
    if os.path.exists(file_path):
        os.remove(file_path)
    
    # 清空向量库重建索引
    # （LlamaIndex 不支持按文件删除向量，最简单的方式是重建）
    try:
        import shutil
        from rag_service import init_index as _init
        # 删除 chroma_db 目录
        if os.path.exists(CHROMA_PERSIST_DIR):
            shutil.rmtree(CHROMA_PERSIST_DIR)
        # 重新初始化空索引
        _init()
        # 把剩余文件重新建索引
        from rag_service import load_documents as _load
        remaining = [
            f for f in os.listdir(UPLOAD_DIR)
            if os.path.splitext(f)[1].lower() in ALLOWED_EXTENSIONS
        ] if os.path.exists(UPLOAD_DIR) else []
        for f in remaining:
            _load(os.path.join(UPLOAD_DIR, f))
        return {"status": "ok", "message": f"{filename} 已删除"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

# ── API 接口：上传文档 ───────────────────────────────────────────────────────

@app.post("/api/documents/upload", response_model=UploadResponse)
def upload_document(file: UploadFile = File(...)):
    """
    POST /api/documents/upload
    上传一个文档，保存到 uploads/ 目录，并建立向量索引。

    参数：
      file: UploadFile — 前端通过 FormData 上传的文件对象。
      File(...) 中的 ... 表示这个参数是必填的。

    流程：
      1. 校验文件格式
      2. 保存文件到磁盘
      3. 调用 rag_service.load_documents() 建立向量索引
      4. 返回结果
    """

    # 第一步：校验文件格式
    ext = os.path.splitext(file.filename)[1].lower()
    # file.filename 是前端传来的文件名，比如 "报告.PDF"。
    # os.path.splitext() 分割文件名和扩展名，[1] 取扩展名，.lower() 转小写。

    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, f"不支持的格式: {ext}，仅支持 {ALLOWED_EXTENSIONS}")
        # 如果扩展名不在允许列表里，抛出 400 Bad Request 错误。
        # 前端会收到错误信息，显示给用户。

    # 第二步：保存文件到磁盘
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    # os.makedirs() 创建目录，exist_ok=True 表示目录已存在时不报错。

    save_path = os.path.join(UPLOAD_DIR, file.filename)
    # 拼接完整的保存路径，比如 backend/uploads/报告.pdf。

    with open(save_path, "wb") as f:
        shutil.copyfileobj(file.file, f)
    # 以二进制写入模式（"wb"）打开目标文件，
    # shutil.copyfileobj() 把上传文件的内容流式复制到目标文件。
    # 用流式复制而不是一次性读取，是为了避免大文件占用过多内存。

    # 第三步：建立向量索引
    try:
        load_documents(save_path)
        # 调用 rag_service.py 里的 load_documents()，
        # 它会读取文件、切块、向量化、存入 ChromaDB。
        return UploadResponse(filename=file.filename, status="ok", message="文档已索引")
    except Exception as e:
        # 如果向量化失败（比如文件损坏、内存不足），
        # 捕获异常，返回 error 状态而不是让服务崩溃。
        return UploadResponse(filename=file.filename, status="error", message=str(e))


# ── API 接口：问答 ───────────────────────────────────────────────────────────

@app.post("/api/chat")
def chat(req: ChatRequest):
    """
    POST /api/chat
    接收用户问题，返回基于已上传文档的回答。

    参数：
      req: ChatRequest — 请求体，包含 question 字段。
      FastAPI 自动把前端发来的 JSON 解析成 ChatRequest 对象。

    返回：
      {"answer": "回答内容", "sources": ["文件名1", "文件名2"]}

    注意：这里没有写 response_model，直接返回 dict，
      FastAPI 会自动把 dict 序列化成 JSON。
    """
    result = query(req.question)
    # 调用 rag_service.py 里的 query() 函数，
    # 它会向量化问题、检索相关文档块、调用 LLM 生成回答，
    # 返回 {"answer": "...", "sources": [...]} 这样的字典。

    return result
