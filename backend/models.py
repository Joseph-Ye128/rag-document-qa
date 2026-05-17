"""
models.py — 数据结构定义文件

职责：
  用 Pydantic 定义前端和后端之间传输数据的"格式"（Schema）。
  FastAPI 会自动用这些定义来：
    1. 校验请求数据格式（前端传错了自动返回 422 错误）
    2. 序列化响应数据（Python 对象自动转成 JSON）
    3. 生成 API 文档（访问 /docs 能看到自动生成的接口说明）

为什么要单独一个文件？
  把数据结构和业务逻辑分开，代码更清晰。
  如果以后要改接口格式，只需要改这一个文件。
"""

from pydantic import BaseModel
# Pydantic 是一个数据校验库，BaseModel 是它的基础类。
# 继承 BaseModel 的类会自动获得：
#   - 类型校验（传错类型自动报错）
#   - JSON 序列化/反序列化
#   - 自动生成文档

from typing import Optional
# Optional 来自 Python 内置的 typing 模块，
# Optional[str] 表示这个字段可以是 str，也可以是 None。
# 这里 import 了但实际没用到，可以删掉，不影响运行。


# ── 请求数据结构 ────────────────────────────────────────────────────────────
# "请求"是指前端发给后端的数据。

class ChatRequest(BaseModel):
    """
    问答接口的请求格式。
    前端调用 POST /api/chat 时，请求体必须是这个格式：
      {"question": "你的问题"}
    """
    question: str
    # str 表示 question 必须是字符串类型，且不能省略（没有默认值）。
    # 如果前端传来的是 {"question": 123}，Pydantic 会自动把 123 转成 "123"。
    # 如果传来的是 {}（没有 question 字段），FastAPI 自动返回 422 错误。


# ── 响应数据结构 ────────────────────────────────────────────────────────────
# "响应"是指后端返回给前端的数据。

class ChatResponse(BaseModel):
    """
    问答接口的响应格式。
    后端返回给前端的 JSON 长这样：
      {
        "answer": "这是回答内容",
        "sources": ["文档A.pdf", "文档B.txt"]
      }

    注意：这个类在代码里定义了但没有被直接用到，
    因为 main.py 的 chat 接口直接返回了 dict，没有用 response_model。
    但定义在这里作为文档说明是好习惯。
    """
    answer: str
    # 回答的文字内容。

    sources: list[str] = []
    # 回答所引用的文档文件名列表。
    # list[str] 表示字符串列表，比如 ["报告.pdf", "合同.txt"]。
    # = [] 表示默认值是空列表，如果没有来源则返回空列表，不会报错。


class UploadResponse(BaseModel):
    """
    文件上传接口的响应格式。
    上传文档后，后端返回：
      {
        "filename": "报告.pdf",
        "status": "ok",
        "message": "文档已索引"
      }
    或者上传失败时：
      {
        "filename": "报告.pdf",
        "status": "error",
        "message": "具体错误信息"
      }
    """
    filename: str
    # 上传的文件名，比如 "报告.pdf"。

    status: str
    # 上传结果，只有两个值："ok" 表示成功，"error" 表示失败。

    message: str
    # 结果描述，成功时是 "文档已索引"，失败时是具体的错误信息。


class DocumentListResponse(BaseModel):
    """
    文档列表接口的响应格式。
    GET /api/documents 返回：
      {
        "documents": ["报告.pdf", "合同.txt", "手册.md"]
      }
    """
    documents: list[str]
    # 所有已上传文档的文件名列表。
    # 如果还没上传任何文档，返回空列表 []。
