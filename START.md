# AI内容生成平台 - 快速开始

## 项目概述

基于 FastAPI + Vue3 的AI驱动内容生成平台，支持用户注册登录、素材管理、AI图片裂变等功能。

## 环境要求

- Python 3.11+
- Node.js 18+
- MySQL 8.0+
- Redis 7+

## 快速启动

### 1. 克隆项目
```bash
git clone <repository-url>
cd ai-content-platform
```

### 2. 后端启动

#### 环境配置
```bash
cd backend
cp .env.example .env
# 编辑 .env 文件，配置数据库和OSS等参数
```

#### 安装依赖
```bash
pip install -r requirements.txt
```

#### 数据库初始化
```bash
# 测试数据库连接
python test_db_connection.py

# 启动服务（会自动创建表）
uvicorn app.main:app --reload
```

后端服务将在 http://localhost:8000 启动

### 3. 前端启动

#### 安装依赖
```bash
cd frontend
npm install
```

#### 启动开发服务器
```bash
npm run dev
```

前端服务将在 http://localhost:5173 启动

### 4. 使用Docker（可选）

```bash
# 启动所有服务
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down
```

## 功能特性

### ✅ 已完成功能

1. **用户认证系统**
   - 手机号注册/登录
   - JWT Token认证
   - 用户信息管理

2. **素材库管理**
   - 图片上传（支持拖拽）
   - 多文件分类管理
   - 缩略图自动生成
   - 素材预览和删除
   - 搜索功能

3. **前端界面**
   - 现代化UI设计
   - 响应式布局
   - 渐变科技风格

### 🚧 开发中功能

1. **AI图片裂变**
   - 风格迁移
   - 场景替换
   - 批量生成

2. **笔记创作**
   - 可视化编辑器
   - 模板系统
   - 一键发布

## 项目结构

```
ai-content-platform/
├── backend/                 # FastAPI后端
│   ├── app/
│   │   ├── config/         # 配置模块
│   │   ├── core/           # 核心功能
│   │   ├── models/         # 数据模型
│   │   ├── schemas/        # Pydantic模式
│   │   └── api/            # API路由
│   ├── requirements.txt
│   └── .env.example
├── frontend/               # Vue3前端
│   ├── src/
│   │   ├── api/            # API调用
│   │   ├── components/     # 公共组件
│   │   ├── layouts/        # 布局组件
│   │   ├── router/         # 路由配置
│   │   ├── stores/         # 状态管理
│   │   ├── types/          # 类型定义
│   │   ├── utils/          # 工具函数
│   │   └── views/          # 页面组件
│   ├── package.json
│   └── vite.config.ts
├── docker-compose.yml
└── README.md
```

## 技术栈

### 后端
- **框架**: FastAPI
- **数据库**: PostgreSQL + SQLModel
- **缓存**: Redis
- **认证**: JWT
- **文件存储**: 阿里云OSS

### 前端
- **框架**: Vue3 + Composition API
- **UI库**: Element Plus
- **样式**: Tailwind CSS
- **状态管理**: Pinia
- **HTTP客户端**: Axios

## 开发规范

### 代码规范
- 单文件不超过1000行
- 函数单一职责原则
- 完善的注释和文档
- 统一的命名规范

### 提交规范
- feat: 新功能
- fix: 修复bug
- docs: 文档更新
- style: 代码格式调整
- refactor: 代码重构

## 常见问题

### Q: 如何配置阿里云OSS？
A: 在后端 `.env` 文件中配置以下参数：
- OSS_ACCESS_KEY_ID
- OSS_ACCESS_KEY_SECRET
- OSS_ENDPOINT
- OSS_BUCKET_NAME
- OSS_BASE_URL

### Q: 如何修改数据库配置？
A: 数据库已配置为你提供的MySQL连接信息，如需修改可在 `.env` 文件中修改 `DATABASE_URL` 参数

### Q: 如何测试连接是否正常？
A: 运行 `python test_db_connection.py` 脚本可以测试数据库和OSS连接状态

### Q: 前端如何调用后端API？
A: 已配置代理，前端可以直接调用 `/api/v1/*` 接口

## 联系方式

如有问题，请提交 Issue 或联系开发团队。