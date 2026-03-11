"""
统一导入模块
解决不同运行环境下的导入路径问题
"""

import sys
from pathlib import Path

_backend_dir = str(Path(__file__).parent.parent)
if _backend_dir not in sys.path:
    sys.path.insert(0, _backend_dir)


def get_module(module_path: str):
    """
    统一获取模块，自动处理导入路径
    
    Args:
        module_path: 模块路径，如 'app.config.settings'
    
    Returns:
        模块对象
    """
    try:
        # 尝试从 backend 前缀导入
        full_path = f"backend.{module_path}"
        import importlib
        return importlib.import_module(full_path)
    except ModuleNotFoundError:
        try:
            # 尝试直接导入
            import importlib
            return importlib.import_module(module_path)
        except ModuleNotFoundError:
            raise ImportError(f"无法导入模块: {module_path}")


def import_from(module_path: str, *names):
    """
    从模块导入指定名称
    
    Args:
        module_path: 模块路径
        *names: 要导入的名称
    
    Returns:
        导入的对象，如果只有一个名称则返回对象本身，否则返回元组
    """
    module = get_module(module_path)
    
    if len(names) == 1:
        return getattr(module, names[0])
    
    return tuple(getattr(module, name) for name in names)
