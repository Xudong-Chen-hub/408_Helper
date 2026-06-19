# RAG-DocTalk

基于 RAG 的智能文档问答系统。上传 PDF/Word/TXT 文档，用自然语言提问，获得有据可查的回答。

## 技术栈

| 层 | 技术 |
|------|-------|
| 前端 | Vue 3 + TypeScript + Vite + Tailwind CSS + shadcn-vue |
| 后端 | Python FastAPI + SQLAlchemy + ChromaDB |
| LLM | DeepSeek（OpenAI 兼容接口） |
| Embedding | Qwen3-Embedding-4B（SiliconFlow API） |
| 向量库 | ChromaDB（持久化） |
| 文档解析 | PyMuPDF（PDF）+ python-docx（Word）+ 内置（TXT） |

## 快速启动

### 环境要求
- Python 3.10+
- Node.js 18+
- 有效的 DeepSeek API Key 和 Embedding API Key

### 1. 后端

```bash
cd backend
cp .env.example .env          # 编辑 .env，填入 API Key
python -m venv venv
source venv/Scripts/activate  # Windows
pip install -r requirements.txt
python run.py                 # http://localhost:8000
```

### 2. 前端

```bash
cd frontend
npm install
npm run dev                   # http://localhost:5173
```

### 3. 使用

1. 打开 http://localhost:5173
2. 注册账号 → 登录
3. 新建笔记 → 上传文档（PDF/Word/TXT）
4. 在对话面板中提问
5. Studio 面板生成音频、思维导图

## 项目结构

详见 [File-Introduction.md](File-Introduction.md)

## API 路由

| 方法 | 路径 | 说明 |
|------|------|------|
| `POST` | `/api/auth/register` | 注册 |
| `POST` | `/api/auth/login` | 登录 |
| `POST` | `/api/documents/create` | 创建空笔记 |
| `POST` | `/api/documents/upload` | 上传文档 |
| `GET` | `/api/documents` | 文档列表 |
| `GET` | `/api/documents/{id}` | 文档详情（含来源） |
| `PATCH` | `/api/documents/{id}` | 重命名文档 |
| `DELETE` | `/api/documents/{id}` | 删除文档 |
| `POST` | `/api/sources/text` | 添加文本来源 |
| `GET` | `/api/sources` | 来源列表 |
| `POST` | `/api/conversations` | 创建对话 |
| `GET` | `/api/conversations` | 对话列表 |
| `POST` | `/api/chat/ask` | RAG 问答（SSE 流式） |
| `GET` | `/api/chat/{id}/messages` | 对话消息 |
| `POST` | `/api/studio/generate` | 生成音频/思维导图/PPT |
| `GET` | `/api/studio/files` | 已生成文件列表 |
| `DELETE` | `/api/studio/tasks/{id}` | 删除生成文件 |
| `GET` | `/api/health` | 健康检查 |

## License

Apache 2.0
