"""
config.py — 全局配置文件

职责：
  把整个项目所有可调参数集中在这一个文件里。
  其他文件需要配置时统一从这里 import，
  不把参数散落在各个文件中，方便统一修改。

使用方式：
  from config import GROQ_API_KEY, TOP_K, ...
"""

import os
# os 是 Python 内置模块，提供与操作系统交互的功能。
# 这里主要用它的两个功能：
#   1. os.getenv()     — 读取环境变量
#   2. os.path.join()  — 拼接文件路径（自动处理 Windows/Mac 路径差异）


# ── Groq LLM 配置 ──────────────────────────────────────────────────────────

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "your-api-key-here")
# os.getenv("GROQ_API_KEY", 默认值) 的意思：
#   先去系统环境变量里找 GROQ_API_KEY，
#   如果找到了就用它（你在 .env 里填的那个），
#   如果找不到就用默认值 "your-api-key-here"。
#
# 为什么不直接写 GROQ_API_KEY = "gsk_xxx..." ？
#   因为 API Key 是敏感信息，硬编码在代码里，
#   一旦代码上传到 GitHub，所有人都能看到你的 Key，
#   别人就可以用你的账号和额度。
#   通过环境变量，密钥和代码分离，.env 文件不上传到 GitHub。

GROQ_MODEL = "llama-3.1-8b-instant"
# 指定使用 Groq 平台上的哪个模型。
# llama-3.3-70b-versatile 是 Meta 的 Llama 3.3，70B 参数量，效果好且免费。
# 如果想换其他模型（如 mixtral-8x7b），改这一行就行，其他代码不用动。


# ── 嵌入模型配置 ────────────────────────────────────────────────────────────

EMBED_MODEL = "BAAI/bge-small-zh-v1.5"
# 嵌入模型（Embedding Model）的作用：
#   把文字转换成一组数字（向量），让计算机能计算文字之间的相似度。
#   比如 "营收" 和 "收入" 转成向量后，两个向量在数学上距离很近。
#
# 为什么用本地模型而不是 OpenAI 的嵌入 API？
#   本地运行完全免费，不需要额外的 API Key，
#   数据不离开本地，隐私更安全。
#
# BAAI/bge-small-zh-v1.5 是北京智源研究院开源的模型，
#   支持中英文，模型文件只有约 100MB，适合本地运行。
#   第一次使用时会自动从 HuggingFace 下载。


# ── ChromaDB 向量数据库配置 ─────────────────────────────────────────────────

CHROMA_PERSIST_DIR = os.path.join(os.path.dirname(__file__), "chroma_db")
# ChromaDB 是本项目使用的向量数据库，负责存储所有文档的向量。
#
# os.path.dirname(__file__) 的意思：
#   __file__ 是当前文件（config.py）的完整路径，
#   os.path.dirname() 取它的父目录，也就是 backend/ 目录。
#
# os.path.join(..., "chroma_db") 的意思：
#   在 backend/ 目录下拼接 "chroma_db"，
#   结果是 backend/chroma_db/，这是向量数据库存放的位置。
#
# 为什么用 os.path.join 而不是直接写 "backend/chroma_db"？
#   os.path.join 自动处理 Windows（用反斜杠\）和 Mac/Linux（用斜杠/）的路径差异，
#   直接写死路径在不同系统上可能出错。


# ── 文档上传配置 ────────────────────────────────────────────────────────────

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads")
# 用户上传的文件保存在 backend/uploads/ 目录下。
# 和 CHROMA_PERSIST_DIR 一样用 os.path.join 拼接路径。

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}
# 允许上传的文件格式，用集合（set）存储。
# 用集合而不是列表（list）的原因：
#   判断 ".pdf" in ALLOWED_EXTENSIONS 时，集合的查找速度是 O(1)，
#   比列表的 O(n) 更快（虽然这里数量少，差别不大，但是好习惯）。


# ── RAG 检索参数 ─────────────────────────────────────────────────────────────

TOP_K = 4
# 每次提问时，从向量数据库里检索出最相关的文档块数量。
# TOP_K = 4 意味着：找到与问题最相似的 4 个文档片段，
# 把这 4 个片段的原文拼接起来，一起发给 LLM 作为上下文。
#
# TOP_K 越大：提供给 LLM 的上下文越多，回答可能更全面，但也更慢、更贵。
# TOP_K 越小：上下文少，可能遗漏关键信息，但速度更快。
# 4 是一个经验上比较平衡的值。

CHUNK_SIZE = 512
# 把文档切成小块时，每块的最大字符数。
# 文档不能整个塞给模型（太长），需要先切成小块再向量化。
#
# CHUNK_SIZE = 512 意味着：
#   一篇 5000 字的文档会被切成约 10 块，每块约 500 字。
#
# CHUNK_SIZE 越大：每块信息更完整，但向量化后语义可能不够精准。
# CHUNK_SIZE 越小：向量语义更精准，但可能切断句子导致上下文丢失。
# 512 是中文文档常用的经验值。
