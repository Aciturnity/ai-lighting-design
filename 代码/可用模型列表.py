import requests
import json
import time
from typing import Dict, Optional, List

class LMStudioClient:
    """LM Studio API客户端"""
    
    def __init__(self, base_url: str = 'http://192.168.124.9:1234/v1'):
        """
        初始化客户端
        
        Args:
            base_url: LM Studio API的基础URL，默认是本地默认端口
        """
        self.base_url = base_url
        self.headers = {
            "Content-Type": "application/json"
        }
    
    def list_models(self) -> Dict:
        """获取可用模型列表"""
        url = f"{self.base_url}/models"
        try:
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()  # 抛出HTTP错误
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"获取模型列表失败: {e}")
            return {}

# 使用示例
if __name__ == "__main__":
    # 初始化客户端
    client = LMStudioClient()
    
    # 1. 获取可用模型列表
    print("===== 可用模型列表 =====")
    models = client.list_models()
    print(json.dumps(models, indent=2))
    print("\n")