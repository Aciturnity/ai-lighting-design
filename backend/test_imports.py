"""
简单测试脚本 - 检查导入错误
"""
import sys
import os

backend_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, backend_dir)

print("Python path:")
for p in sys.path[:5]:
    print(f"  - {p}")

print("\n测试导入...")

errors = []

modules_to_test = [
    ("app.config.settings", "settings"),
    ("app.config.database", "engine"),
    ("app.core.utils", "get_china_time"),
    ("app.core.security", "verify_token"),
    ("app.core.auth", "get_current_user"),
    ("app.models.user", "User"),
    ("app.models.material", "Material"),
    ("app.models.category", "Category"),
    ("app.api.v1.auth", "router"),
    ("app.api.v1.users", "router"),
    ("app.api.v1.lighting", "router"),
    ("app.api.v1.audit", "router"),
    ("app.api.v1.trade", "router"),
    ("app.api.v1.collect", "router"),
]

for module_name, attr in modules_to_test:
    try:
        module = __import__(module_name, fromlist=[attr])
        getattr(module, attr)
        print(f"  ✓ {module_name}")
    except Exception as e:
        print(f"  ✗ {module_name}: {e}")
        errors.append((module_name, str(e)))

print("\n" + "=" * 60)
if errors:
    print(f"发现 {len(errors)} 个错误:")
    for mod, err in errors:
        print(f"  - {mod}: {err}")
else:
    print("所有模块导入成功!")

if not errors:
    print("\n尝试导入主应用...")
    try:
        from app.main import app
        print("  ✓ 主应用加载成功")
        print(f"  路由数量: {len([r for r in app.routes if hasattr(r, 'path')])}")
    except Exception as e:
        print(f"  ✗ 主应用加载失败: {e}")
        import traceback
        traceback.print_exc()
