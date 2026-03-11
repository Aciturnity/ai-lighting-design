# 基于大语言模型的智能灯光设计推荐系统

基于 RAG (检索增强生成) 技术的智能灯光设计推荐系统，结合大语言模型与向量检索，为用户提供专业的灯具推荐服务。

## 项目结构

```
ai-lighting-design/
├── backend/                              # FastAPI后端
│   ├── app/                              # 应用主目录
│   │   ├── api/                          # API路由
│   │   ├── config/                       # 配置文件
│   │   ├── core/                         # 核心模块
│   │   ├── models/                       # 数据模型
│   │   ├── schemas/                      # Pydantic模式
│   │   ├── services/                     # 业务服务
│   │   └── tasks/                        # Celery任务
│   └── requirements.txt                  # Python依赖
├── frontend/                             # Vue3前端
│   ├── src/                              # 源代码
│   │   ├── api/                          # API接口
│   │   ├── views/                        # 页面组件
│   │   ├── stores/                       # Pinia状态管理
│   │   └── router/                       # 路由配置
│   └── package.json                      # 前端依赖
├── light_design_RAG_system-lml.ipynb     # RAG系统核心实现
├── download_bge_m3.py                    # BGE-M3模型下载脚本
├── docker-compose.yml                    # Docker部署配置
├── requirements.txt                      # Python依赖
└── README.md
```

## 技术栈

### 后端
- **FastAPI** - 高性能Python Web框架
- **SQLModel** - SQL数据库ORM
- **Milvus** - 向量数据库
- **BGE-M3** - 文本嵌入模型
- **Celery** - 异步任务队列

### 前端
- **Vue 3** - 渐进式JavaScript框架
- **TypeScript** - 类型安全
- **Tailwind CSS** - 原子化CSS框架
- **Pinia** - 状态管理
- **Axios** - HTTP客户端

## 核心功能

- 🔍 **智能灯具推荐** - 基于RAG技术的语义检索
- 🤖 **AI设计建议** - 大语言模型生成专业建议
- 📊 **数据可视化** - 灯具参数可视化展示
- 🔐 **用户认证** - JWT身份验证
- 📁 **材料管理** - 灯具材料分类管理

## 快速开始

### 环境要求
- Python 3.10+
- Node.js 18+
- Milvus向量数据库

### 后端启动

```bash
# 安装依赖
pip install -r requirements.txt

# 启动服务
cd backend
python run_server.py
```

### 前端启动

```bash
cd frontend
npm install
npm run dev
```

### Docker部署

```bash
docker-compose up -d
```

## RAG系统说明

本系统采用检索增强生成(RAG)技术，结合BGE-M3嵌入模型和Milvus向量数据库，实现：

1. **语义检索** - 理解用户查询意图，检索相关灯具
2. **多模态支持** - 支持文本和图像检索
3. **智能推荐** - 基于用户需求生成个性化推荐

## 许可证

MIT License
