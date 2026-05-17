"""
rag_service.py — RAG 核心服务

职责：
  实现整个 RAG（检索增强生成）流程：
    上传时：文档 → 切块 → 向量化 → 存入 ChromaDB
    问答时：问题 → 向量化 → 检索相关块 → 拼接 prompt → LLM 生成回答

核心概念：
  向量（Embedding）：把文字转成一组数字，语义相似的文字，数字也相近。
  ChromaDB：存储所有文档块向量的数据库，支持按相似度检索。
  LlamaIndex：RAG 框架，把"检索+生成"封装成简单的 API。
"""

import os
from typing import Optional, List

from llama_index.core import (
    VectorStoreIndex,
    # VectorStoreIndex — 向量索引，LlamaIndex 的核心类。
    # 负责：把文档向量化并存储、接收查询并检索相关内容、调用 LLM 生成回答。

    Settings,
    # Settings — LlamaIndex 的全局配置对象。
    # 设置 Settings.llm 和 Settings.embed_model 后，
    # 所有 LlamaIndex 操作都会自动使用这些配置，不需要每次传参。

    SimpleDirectoryReader,
    # SimpleDirectoryReader — 文件读取器。
    # 支持读取 PDF、DOCX、TXT、MD 等格式，返回 Document 对象列表。

    StorageContext,
    # StorageContext — 存储上下文，管理向量数据存储在哪里。
    # 这里用来指定使用 ChromaDB 作为存储后端。
)
from llama_index.core.node_parser import SentenceSplitter
# SentenceSplitter — 文档切块器。
# 把长文档切成小块（Node），尽量在句子边界处切割，
# 避免在句子中间断开导致语义不完整。

from llama_index.llms.groq import Groq
# Groq — LlamaIndex 对 Groq API 的封装。
# 让 LlamaIndex 能通过 Groq 调用 llama-3.3-70b 模型生成回答。

from llama_index.embeddings.huggingface import HuggingFaceEmbedding
# HuggingFaceEmbedding — 本地嵌入模型的封装。
# 加载 BAAI/bge-small-zh-v1.5 模型，在本地把文字转成向量，完全免费。

from llama_index.vector_stores.chroma import ChromaVectorStore
# ChromaVectorStore — LlamaIndex 对 ChromaDB 的适配层。
# 让 LlamaIndex 能把向量存到 ChromaDB 里。

import chromadb
# chromadb — 向量数据库，负责高效存储和检索向量数据。
# PersistentClient 会把数据保存到磁盘，重启服务后数据还在。

from config import (
    GROQ_API_KEY,
    GROQ_MODEL,
    EMBED_MODEL,
    CHROMA_PERSIST_DIR,
    UPLOAD_DIR,
    TOP_K,
    CHUNK_SIZE,
)
# 从 config.py 导入所有配置常量。


# ── 全局单例 ─────────────────────────────────────────────────────────────────
# 这四个变量是模块级别的全局变量，整个程序运行期间只存在一份。
# 用单例模式是因为：
#   - 嵌入模型加载很慢（需要从磁盘读取约 100MB 模型文件）
#   - ChromaDB 连接也有开销
#   - 如果每次请求都重新创建，每次问答都要等好几秒
# 只初始化一次，之后复用，大幅提升响应速度。

_embed_model = None   # 嵌入模型实例
_llm = None           # LLM 实例
_index: Optional[VectorStoreIndex] = None  # 向量索引实例
_chroma_client = None # ChromaDB 客户端实例


def _get_embed_model():
    """
    获取嵌入模型实例（懒加载单例模式）。

    懒加载：不在程序启动时立刻加载，而是第一次需要用的时候才加载。
    单例：只创建一次，之后每次调用都返回同一个实例。

    如果改成这样会怎样？
      def _get_embed_model():
          return HuggingFaceEmbedding(model_name=EMBED_MODEL)
    每次调用都会重新从磁盘加载 100MB 的模型文件，
    每次上传文档或问答都要等好几秒，体验很差。
    """
    global _embed_model
    # global 声明让函数内部能修改模块级变量 _embed_model。
    # 不加 global 的话，函数内部的赋值会创建一个局部变量，不会影响全局的 _embed_model。

    if _embed_model is None:
        # 只有第一次调用时才创建，之后直接返回已有实例。
        _embed_model = HuggingFaceEmbedding(model_name=EMBED_MODEL)
    return _embed_model


def _get_llm():
    """
    获取 LLM 实例（懒加载单例模式）。
    和 _get_embed_model() 同样的设计思路。
    """
    global _llm
    if _llm is None:
        _llm = Groq(model=GROQ_MODEL, api_key=GROQ_API_KEY)
    return _llm


# ── 初始化 ───────────────────────────────────────────────────────────────────

def init_index():
    """
    服务启动时调用一次，初始化向量索引。

    主要做三件事：
      1. 配置 LlamaIndex 全局设置（LLM + 嵌入模型 + 切块器）
      2. 连接 ChromaDB
      3. 如果 ChromaDB 里已有数据（之前上传过文档），恢复索引
    """
    global _index, _chroma_client

    # 创建必要的目录（如果不存在）
    os.makedirs(CHROMA_PERSIST_DIR, exist_ok=True)
    os.makedirs(UPLOAD_DIR, exist_ok=True)

    # 配置 LlamaIndex 全局设置
    Settings.llm = _get_llm()
    Settings.embed_model = _get_embed_model()
    Settings.node_parser = SentenceSplitter(chunk_size=CHUNK_SIZE)
    # 设置完成后，所有 LlamaIndex 操作都会自动用这些配置。

    # 连接 ChromaDB
    _chroma_client = chromadb.PersistentClient(path=CHROMA_PERSIST_DIR)
    # PersistentClient 会把数据持久化到 CHROMA_PERSIST_DIR 目录。
    # 每次启动时连接到同一个目录，所以历史数据不会丢失。

    collection = _chroma_client.get_or_create_collection("documents")
    # get_or_create_collection("documents")：
    #   如果名为 "documents" 的集合已存在，返回它；
    #   如果不存在，创建一个新的。
    # 集合（Collection）类似数据库里的"表"，存储一组相关的向量。

    vector_store = ChromaVectorStore(chroma_collection=collection)
    # 把 ChromaDB 的集合包装成 LlamaIndex 能理解的 VectorStore 接口。

    # 如果已有向量数据，从中恢复索引
    try:
        if collection.count() > 0:
            # collection.count() 返回集合里存储的向量数量。
            # 如果大于 0，说明之前上传过文档，向量数据还在。
            _index = VectorStoreIndex.from_vector_store(
                vector_store, embed_model=_get_embed_model()
            )
            # from_vector_store() 从已有的向量数据恢复索引，
            # 不需要重新处理文档，速度很快。
            print(f"已加载索引，共 {collection.count()} 条向量")
    except Exception:
        _index = None
        # 如果加载失败（比如数据损坏），静默失败，
        # 等用户上传新文档时再重新建立索引。

    return _index


def get_index() -> Optional[VectorStoreIndex]:
    """返回当前的向量索引实例，外部需要时可以调用。"""
    return _index


# ── 加载文档 ─────────────────────────────────────────────────────────────────

def load_documents(filepath: str) -> str:
    """
    加载单个文档，切块向量化后存入 ChromaDB。

    参数：
      filepath — 文档在磁盘上的完整路径，比如 backend/uploads/报告.pdf

    返回：
      文件名（不含路径），比如 "报告.pdf"

    流程：
      文件 → SimpleDirectoryReader 读取 → SentenceSplitter 切块
      → HuggingFaceEmbedding 向量化 → ChromaDB 存储
    """
    global _index

    print("开始读取文件...")
    documents = SimpleDirectoryReader(input_files=[filepath]).load_data()
    # SimpleDirectoryReader 自动识别文件格式并读取内容：
    #   PDF  → 用 pypdf 解析文字
    #   DOCX → 用 python-docx 解析
    #   TXT/MD → 直接读取文本
    # 返回 Document 对象列表（一个文件可能对应多个 Document）。

    print(f"读取完成，共 {len(documents)} 个文档")

    if not documents:
        raise ValueError("未能读取文档内容")
        # 如果文件是空的或格式损坏，抛出错误。

    # 给每个文档块打上来源标记
    filename = os.path.basename(filepath)
    # os.path.basename("backend/uploads/报告.pdf") 返回 "报告.pdf"。

    for doc in documents:
        doc.metadata["source"] = filename
        # metadata 是附加在每个文档块上的键值对信息。
        # 这里记录文档来自哪个文件，问答时用来显示"参考来源"。

    print("开始向量化...")

    if _index is None:
        # 第一次上传文档：从头建立索引
        _index = VectorStoreIndex.from_documents(
            documents,
            embed_model=_get_embed_model(),
            transformations=[SentenceSplitter(chunk_size=CHUNK_SIZE)],
            # transformations 指定文档处理管道：
            # 这里只有一步：用 SentenceSplitter 把文档切成小块。
        )
    else:
        # 已有索引：追加新文档
        for doc in documents:
            _index.insert(doc)
            # insert() 把新文档加入已有索引，不会清空之前的数据。
            # 这样可以逐步积累多个文档。

    print("向量化完成，持久化中...")
    _index.storage_context.persist(persist_dir=CHROMA_PERSIST_DIR)
    # 把内存中的索引数据保存到磁盘，
    # 这样重启服务后数据不会丢失，init_index() 能恢复它。

    print("全部完成！")
    return filename


# ── 问答 ─────────────────────────────────────────────────────────────────────

def query(question: str) -> dict:
    """
    执行 RAG 问答。

    参数：
      question — 用户的问题字符串

    返回：
      {"answer": "回答内容", "sources": ["文件名1", "文件名2"]}

    RAG 问答流程：
      1. 用嵌入模型把问题转成向量
      2. 在 ChromaDB 里找出最相似的 TOP_K 个文档块
      3. 把这些文档块的原文 + 用户问题拼成 prompt
      4. 发给 Groq LLM 生成回答
      5. 提取回答中引用的来源文件名
    """
    if _index is None:
        # 还没有上传任何文档，无法回答。
        return {"answer": "尚未上传任何文档，请先上传文档。", "sources": []}

    query_engine = _index.as_query_engine(
        similarity_top_k=TOP_K,
        # 检索与问题最相似的 TOP_K 个文档块（默认 4 个）。
        # 相似度用余弦相似度计算：两个向量夹角越小，越相似。

        llm=_get_llm(),
        # 指定用哪个 LLM 生成回答。
    )
    # as_query_engine() 返回一个查询引擎，封装了完整的 RAG 流程。

    response = query_engine.query(question)
    # 一行代码完成：向量化问题 → 检索 → 拼 prompt → 调 LLM → 返回回答。
    # LlamaIndex 把这些步骤全部封装好了。

    # 提取来源文件名
    sources = []
    seen = set()
    # seen 是一个集合，用来去重，避免同一个文件出现多次。

    for node in getattr(response, "source_nodes", []):
        # source_nodes 是检索到的文档块列表（最多 TOP_K 个）。
        # getattr(response, "source_nodes", []) 安全地获取属性，
        # 如果属性不存在则返回空列表，不会报错。

        src = node.metadata.get("source", "未知")
        # 从文档块的 metadata 里取出之前打的来源标记。
        # 如果没有标记（比如旧数据），返回 "未知"。

        if src not in seen:
            sources.append(src)
            seen.add(src)
        # 只添加没见过的来源，实现去重。

    return {
        "answer": str(response),
        # str(response) 把 LlamaIndex 的 Response 对象转成纯文本字符串。
        "sources": sources,
    }
