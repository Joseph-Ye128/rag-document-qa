# 公司文档智能问答系统

基于 RAG（检索增强生成）技术的文档问答系统，支持上传 PDF、Word、TXT、Markdown 文档，用自然语言提问，AI 基于文档内容给出精准回答并标注来源。

## 项目预览

> 上传文档 → 输入问题 → 获得基于文档的精准回答

## 技术栈

| 层级 | 技术 | 说明 |
|------|------|------|
| 前端 | Next.js 15 + Tailwind CSS | React 框架，毛玻璃 UI 设计 |
| 后端 | FastAPI + Python | REST API，异步处理 |
| RAG 框架 | LlamaIndex | 文档切块、检索、问答编排 |
| 向量数据库 | ChromaDB | 本地持久化向量存储 |
| 嵌入模型 | BAAI/bge-small-zh-v1.5 | 本地运行，支持中英文，免费 |
| LLM | Groq (llama-3.3-70b) | 快速推理，免费 API |

## 系统架构

```
上传流：文件 → 读取解析 → 切块(512字符) → 向量化 → ChromaDB 存储
问答流：问题 → 向量化 → 检索 Top-K 相关块 → 拼接 Prompt → LLM 生成回答
```

## 项目结构

```
project1/
├── backend/
│   ├── main.py          # FastAPI 入口，定义 API 路由
│   ├── config.py        # 全局配置（模型、路径、RAG 参数）
│   ├── models.py        # Pydantic 请求/响应数据结构
│   ├── rag_service.py   # RAG 核心：文档加载、向量索引、问答
│   ├── requirements.txt # Python 依赖
│   └── chroma_db/       # 向量数据库（自动生成）
└── frontend/
    ├── app/
    │   ├── page.tsx              # 主页面，状态管理
    │   ├── layout.tsx            # 全局布局
    │   └── components/
    │       ├── DocumentUpload.tsx # 文档上传组件（支持拖拽）
    │       └── ChatBox.tsx        # 问答组件
    └── next.config.ts            # API 代理配置
```

## 本地运行

### 1. 获取 Groq API Key（免费）

前往 [console.groq.com](https://console.groq.com) 注册并创建 API Key。

### 2. 配置环境变量

```bash
cd backend
copy .env.example .env
# 编辑 .env，填入 GROQ_API_KEY=你的Key
```

### 3. 启动后端

```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate

# Mac/Linux
source venv/bin/activate

pip install -r requirements.txt
python -c "import uvicorn; uvicorn.run('main:app', host='0.0.0.0', port=8000)"
```

后端运行在 `http://localhost:8000`，访问 `/docs` 查看自动生成的 API 文档。

### 4. 启动前端

新开一个终端：

```bash
cd frontend
npm install
npm run dev
```

前端运行在 `http://localhost:3000`。

### 5. 使用

1. 打开 `http://localhost:3000`
2. 上传 PDF / Word / TXT / Markdown 文档（支持拖拽）
3. 输入问题，获取基于文档内容的回答

## API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/documents | 获取已上传文档列表 |
| POST | /api/documents/upload | 上传文档并建立向量索引 |
| POST | /api/chat | 提问，返回回答和来源 |

访问 `http://localhost:8000/docs` 查看完整的交互式 API 文档。

## 核心参数调优

在 `backend/config.py` 中可调整：

| 参数 | 默认值 | 说明 |
|------|--------|------|
| TOP_K | 4 | 每次检索返回的相关文档块数，越大回答越全面但越慢 |
| CHUNK_SIZE | 512 | 文档切块大小，越小语义越精准，越大上下文越完整 |

## 注意事项

- 首次运行会自动下载嵌入模型（约 100MB），需要等待
- `.env` 文件包含 API Key，不要上传到 Git
- ChromaDB 数据存储在 `backend/chroma_db/` 目录，删除后需重新上传文档
