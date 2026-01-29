# Excel 对比工具 (Excel Compare Tool)

这是一个基于 Python (FastAPI) 和 Vue 3 的高性能 Excel 对比工具。

## 功能特点

*   **高性能**: 采用流式读取，支持处理数十万行的大型 Excel 文件。
*   **持久化**: 使用 SQLite 数据库存储，支持断点续传和历史记录回溯。
*   **智能对比**: 自动关联主表和对比表，智能识别差异。
*   **现代化界面**: Apple 风格的 UI 设计，操作流畅。

## 技术栈

*   **后端**: Python 3.11+, FastAPI, SQLAlchemy, SQLite, Pandas
*   **前端**: Vue 3, Vite, Element Plus

## 安装与运行

### 1. 后端启动

```bash
# 安装依赖
pip install -r backend/requirements.txt

# 启动服务
uvicorn backend.main:app --host 0.0.0.0 --port 8001
```

### 2. 前端启动

```bash
cd frontend
npm install
npm run dev
```

访问 http://localhost:5173 即可使用。
