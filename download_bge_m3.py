# 修改 download_bge_m3.py，删除或注释掉镜像设置
import os
# 删除或注释掉这两行：
# os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'

from huggingface_hub import snapshot_download

print("开始下载 bge-m3 模型...")

snapshot_download(
    repo_id='BAAI/bge-m3',
    local_dir='./bge-m3',
    local_dir_use_symlinks=False
)

print("模型下载完成！")