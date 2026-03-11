"""
后端启动测试脚本
"""
import sys
import os

backend_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, backend_dir)

print("=" * 60)
print("后端启动测试")
print("=" * 60)

print("\n[1] 测试模块导入...")
try:
    from app.main import app
    print("  ✓ 主模块加载成功")
except Exception as e:
    print(f"  ✗ 主模块加载失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n[2] 检查路由...")
routes = [route.path for route in app.routes if hasattr(route, 'path')]
api_routes = [r for r in routes if r.startswith('/api')]
print(f"  共发现 {len(api_routes)} 个API路由")
for r in api_routes[:15]:
    print(f"    - {r}")

print("\n[3] 启动后端服务...")
print("  服务地址: http://127.0.0.1:8000")
print("  API文档: http://127.0.0.1:8000/docs")
print("\n按 Ctrl+C 停止服务")

import uvicorn
uvicorn.run(app, host="127.0.0.1", port=8000)
