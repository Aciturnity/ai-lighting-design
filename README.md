# AI内容生成平台

基于 FastAPI + Vue3 的AI驱动内容生成平台

## 项目结构

```
ai-content-platform/
├── backend/          # FastAPI后端
├── frontend/         # Vue3前端
├── docs/            # 项目文档
├── .env.example     # 环境变量示例
├── docker-compose.yml
└── README.md
```

## 技术栈

### 后端
- FastAPI
- SQLModel + PostgreSQL
- JWT认证
- 阿里云OSS

### 前端
- Vue3 + Composition API
- Element Plus
- Tailwind CSS
- Pinia状态管理
- Axios

## 功能特性

- 🔐 JWT用户认证
- 📁 素材库管理
- 🤖 AI图片裂变
- 📱 响应式设计

## 快速开始

### 后端启动
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### 前端启动
```bash
cd frontend
npm install
npm run dev
```