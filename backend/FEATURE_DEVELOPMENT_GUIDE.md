# 全栈接口开发演示指南（以“AI裂变”功能为例）

面向本项目的从前端到后端“新接口”开发的全流程演示。你可以照此流程快速实现任何新功能；文档示例以“AI裂变”素材功能为例（基于现有 `materials` 模型的 `is_ai_generated`、`source_material_id`、`ai_prompt` 字段）。

> 约定与环境
>
> - 后端：FastAPI + SQLModel，包结构位于 `backend/app`
> - 启动：在 `backend` 目录运行 `uvicorn app.main:app --reload`
> - 导入：统一使用包内相对或 `app.` 前缀绝对导入（如 `from .core.security` 或 `from app.core.security`）
> - 创建表：使用 `SQLModel.metadata.create_all(engine)`（不要使用 `Base.metadata`）
> - 前端：Vite + Vue3 + TypeScript，API 基址推荐使用相对 `/api`，通过 `vite.config.ts` 代理到后端

---

## 1. 明确目标与接口设计

- 目标：基于已有素材，生成 N 个变体（“AI裂变”），并入库。
- 角色：需要登录用户；接口进行鉴权。
- 路由草案：
  - `POST /api/v1/fission/generate`
  - 请求体：
    ```json
    {
      "source_material_id": 123,
      "prompt": "高饱和度科幻风格",
      "count": 4,
      "size": "1024x1024"
    }
    ```
  - 响应：创建的素材列表（简版）或任务ID（异步场景）。

## 2. 数据模型与数据库准备

- 已有 `Material` 模型包含裂变所需字段：
  - `is_ai_generated: bool`
  - `source_material_id: Optional[int]`
  - `ai_prompt: Optional[str]`
- 表创建：确保在 `app/main.py` 中使用：
  ```python
  from sqlmodel import SQLModel
  from config.database import engine

  def create_tables():
      SQLModel.metadata.create_all(engine)
  ```
  并在应用启动事件调用 `create_tables()`。

## 3. 依赖与配置

- 依赖：JWT 签发与校验已在 `app/core/security.py`，鉴权依赖在 `app/core/auth.py`。
- 导入规范：避免 `ModuleNotFoundError`，在包内使用相对导入：
  ```python
  # 例：在 app/core/auth.py 中
  from .security import verify_token
  ```
- 数据库连接位于 `app/config/database.py`，无需修改即可复用。

## 4. 定义请求/响应 Schema（后端）

- 新建 `app/schemas/fission.py`（示例代码）：
  ```python
  # app/schemas/fission.py
  from typing import Optional, List
  from sqlmodel import SQLModel, Field

  class FissionRequest(SQLModel):
      source_material_id: int = Field(description="源素材ID")
      prompt: str = Field(description="AI提示词", max_length=1000)
      count: int = Field(description="生成数量", ge=1, le=20)
      size: Optional[str] = Field(default=None, description="尺寸，如 1024x1024")

  class FissionResultItem(SQLModel):
      id: int
      original_filename: str
      file_path: str
      thumbnail_path: Optional[str] = None
      is_ai_generated: bool
      ai_prompt: Optional[str] = None

  class FissionResponse(SQLModel):
      items: List[FissionResultItem]
  ```

## 5. 业务服务层（后端）

- 新建 `app/services/fission_service.py`：
  ```python
  # app/services/fission_service.py
  from typing import List
  from sqlalchemy.orm import Session
  from datetime import datetime

  from app.models.material import Material

  def generate_fission_materials(
      db: Session,
      user_id: int,
      source_material: Material,
      prompt: str,
      count: int,
      size: str | None = None,
  ) -> List[Material]:
      """演示版本：同步生成假数据并入库。
      实际场景可替换为调用 AI 服务与 OSS 存储。
      """
      created: List[Material] = []
      for i in range(count):
          filename = f"fission_{source_material.id}_{int(datetime.utcnow().timestamp())}_{i}.png"
          m = Material(
              user_id=user_id,
              category_id=source_material.category_id,
              original_filename=filename,
              filename=filename,
              file_path=f"/uploads/{filename}",  # 演示路径，真实项目应由 OSS 返回
              file_size=source_material.file_size,
              file_type=source_material.file_type,
              width=source_material.width,
              height=source_material.height,
              thumbnail_path=source_material.thumbnail_path,
              tags=source_material.tags or [],
              is_ai_generated=True,
              source_material_id=source_material.id,
              ai_prompt=prompt,
          )
          db.add(m)
          created.append(m)
      db.commit()
      for m in created:
          db.refresh(m)
      return created
  ```

> 如果需要真实生成图片：将循环内容替换为调用 AI 推理/生成服务，并通过 `app/core/oss_client.py` 将结果上传，回写 `file_path`、`thumbnail_path`。

## 6. 路由与控制器（后端）

- 新建 `app/api/v1/fission.py`：
  ```python
  # app/api/v1/fission.py
  from fastapi import APIRouter, Depends, HTTPException, status
  from sqlalchemy.orm import Session

  from app.config.database import get_db
  from app.core.auth import get_current_user
  from app.models.user import User
  from app.models.material import Material
  from app.schemas.fission import FissionRequest, FissionResponse, FissionResultItem
  from app.services.fission_service import generate_fission_materials

  router = APIRouter()

  @router.post("/generate", response_model=FissionResponse)
  def generate(
      payload: FissionRequest,
      db: Session = Depends(get_db),
      current_user: User = Depends(get_current_user),
  ):
      src = db.query(Material).filter(
          Material.id == payload.source_material_id,
          Material.user_id == current_user.id,
      ).first()
      if not src:
          raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="源素材不存在")

      items = generate_fission_materials(
          db=db,
          user_id=current_user.id,
          source_material=src,
          prompt=payload.prompt,
          count=payload.count,
          size=payload.size,
      )

      return FissionResponse(
          items=[
              FissionResultItem(
                  id=m.id,
                  original_filename=m.original_filename,
                  file_path=m.file_path,
                  thumbnail_path=m.thumbnail_path,
                  is_ai_generated=m.is_ai_generated,
                  ai_prompt=m.ai_prompt,
              )
              for m in items
          ]
      )
  ```

- 注册路由（`app/main.py`）：
  ```python
  from .api.v1 import auth, users, materials, fission
  app.include_router(fission.router, prefix="/api/v1/fission", tags=["AI裂变"])
  ```

## 7. 鉴权与错误处理（后端）

- 使用现有依赖：`get_current_user` 保证登陆态；非活跃/非授权用户抛出 `HTTPException`。
- 统一错误响应：项目已有全局异常处理器；按需抛出 `HTTPException(status_code, detail)`。

## 8. 接口本地验证

- 启动后端（在 `backend` 目录）：
  ```bash
  uvicorn app.main:app --reload
  ```
- 使用 `curl` 验证（需携带 `Authorization: Bearer <token>`）：
  ```bash
  curl -X POST "http://localhost:8000/api/v1/fission/generate" \
       -H "Content-Type: application/json" \
       -H "Authorization: Bearer <token>" \
       -d '{
             "source_material_id": 1,
             "prompt": "高饱和度科幻风",
             "count": 3,
             "size": "1024x1024"
           }'
  ```

## 9. 前端 API 与类型

- `src/types/material.ts`（如需完善）：
  ```ts
  export interface MaterialPublic {
    id: number;
    original_filename: string;
    file_path: string;
    thumbnail_path?: string | null;
    file_size?: number;
    file_type?: string;
    is_ai_generated: boolean;
    ai_prompt?: string | null;
    created_at?: string;
  }
  ```

- 新建 `src/api/fission.ts`：
  ```ts
  import { request } from '@/utils/request';

  export interface FissionRequest {
    source_material_id: number;
    prompt: string;
    count: number;
    size?: string;
  }

  export interface FissionResultItem {
    id: number;
    original_filename: string;
    file_path: string;
    thumbnail_path?: string | null;
    is_ai_generated: boolean;
    ai_prompt?: string | null;
  }

  export interface FissionResponse { items: FissionResultItem[] }

  export function generateFission(data: FissionRequest) {
    return request.post<FissionResponse>('/api/v1/fission/generate', data);
  }
  ```

## 10. 前端 UI 集成示例（以 MaterialsView 为例）

- 在素材卡片或工具栏增加“AI裂变”按钮：
  - 弹出对话框输入 `prompt`、`count`、`size`
  - 点击确认后调用 `generateFission`
  - 将返回的 items 追加到当前素材列表并提示成功

```ts
// 伪代码片段
import { ref } from 'vue';
import { generateFission } from '@/api/fission';

const prompt = ref('');
const count = ref(3);
const size = ref('1024x1024');

async function onFission(sourceMaterialId: number) {
  const { data } = await generateFission({
    source_material_id: sourceMaterialId,
    prompt: prompt.value,
    count: count.value,
    size: size.value,
  });
  // materials.value = [...data.items, ...materials.value];
}
```

## 11. 环境与代理配置建议（前端）

- 推荐在开发模式下使用相对地址，走 Vite 代理避免跨域：
  - `src/config/env.ts`：
    ```ts
    export const API_BASE_URL = import.meta.env.DEV ? '/api' : 'https://your-prod-domain/api';
    ```
  - `vite.config.ts`：
    ```ts
    server: {
      proxy: {
        '/api': {
          target: 'http://localhost:8000',
          changeOrigin: true,
          secure: false,
        }
      }
    }
    ```

> 若前端直接使用完整后端地址（如 `http://localhost:8000/api`），则 Vite 代理不生效；两者不是冲突，而是二选一的策略。

## 12. 联调与测试清单

- 后端：
  - 启动无报错（注意：不存在 `Base`，使用 `SQLModel`）
  - 路由已注册且出现在 `/docs` 文档
  - 鉴权正常，未登录返回 401
  - 源素材不存在返回 404
  - 成功创建后返回 items 数组

- 前端：
  - 登录后可触发“AI裂变”
  - 请求地址走 `/api`（开发模式）或生产域名
  - 响应数据渲染正确，新增素材显示 `AI` 标记

## 13. 上线与回滚要点

- 数据库无需迁移（字段已具备）；若未来需要扩展（如存放生成参数集），再补充表与迁移。
- 后端部署：确保环境变量与数据库连接可用；日志级别与 CORS 配置正确。
- 前端构建：生产环境 `API_BASE_URL` 指向正确域名；CDN 缓存刷新策略到位。

## 14. 常见坑与解决方案

- 导入错误：
  - 避免 `from security import ...`；正确写法是 `from .security import ...` 或 `from app.core.security import ...`。
- 表创建错误：
  - 不存在 `user.Base`/`material.Base`；统一用 `SQLModel.metadata.create_all(engine)`。
- 跨域：
  - 推荐走 Vite 代理（相对 `/api`）；或在后端 CORS 中添加前端源。
- 路径与存储：
  - Windows 下注意路径分隔符；真实文件路径建议由 OSS 返回，数据库存 URL。
- 令牌：
  - 调试时通过登录接口获取 `Bearer` Token；接口依赖 `get_current_user`。

---

## 快速复用清单（实现任何新接口）

1) 明确接口输入/输出与鉴权策略
2) 定义请求/响应 Schema（`app/schemas/...`）
3) 编写服务层（`app/services/...`），聚合业务与存储
4) 编写路由控制器（`app/api/v1/...`），组合依赖与服务
5) 在 `app/main.py` 注册路由并确保表创建函数正确
6) 用 `curl` 或 `REST Client` 做后端本地验证
7) 前端定义类型与 API 封装，调用接口
8) 前端 UI 触发接口，完成交互与渲染
9) 联调与异常场景测试（鉴权、404、参数校验）
10) 生产环境地址与代理校验，准备上线

> 按此 10 步走，你可以“照猫画虎”地为任何新功能快速打通全栈链路。