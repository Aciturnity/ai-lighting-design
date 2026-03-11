import time
import os
import requests
import zipfile
from typing import List
import shutil

class PDFProcessor:
    def __init__(self, token, output_dir=None):
        self.token = token
        self.headers = {
            'Authorization': f'Bearer {self.token}'
        }
        self.output_dir = output_dir or os.getcwd()  # 默认保存到当前目录
        os.makedirs(self.output_dir, exist_ok=True)  # 确保目录存在

    def upload_file(self, file_path: str) -> str:
        """上传单个文件到临时存储"""
        print(f"正在上传文件: {os.path.basename(file_path)}")
        try:
            with open(file_path, 'rb') as f:
                response = requests.post(
                    'https://tmpfiles.org/api/v1/upload',
                    files={'file': f}
                )
            if response.status_code == 200:
                result = response.json()
                url = result['data']['url']
                direct_url = url.replace('tmpfiles.org/', 'tmpfiles.org/dl/')
                print(f"✓ 上传成功: {direct_url}")
                return direct_url
        except Exception as e:
            print(f"✗ 上传失败 {file_path}: {e}")
        return None

    def find_pdf_files(self, folder_path: str) -> List[str]:
        """递归查找文件夹中的所有PDF文件"""
        #可用os.rglodad
        pdf_files = []
        for root, _, files in os.walk(folder_path):
            for file in files:
                if file.lower().endswith('.pdf'):
                    pdf_files.append(os.path.join(root, file))
        return pdf_files

    def process_folder(self, folder_path: str):
        """处理整个文件夹中的PDF文件"""
        pdf_files = self.find_pdf_files(folder_path)
        if not pdf_files:
            print(f"✗ 在 {folder_path} 中没有找到PDF文件")
            return

        print(f"找到 {len(pdf_files)} 个PDF文件待处理")
        for i, pdf_file in enumerate(pdf_files, 1):
            print(f"\n处理文件 {i}/{len(pdf_files)}: {pdf_file}")
            self.process_pdf(pdf_file)

    def process_pdf(self, file_path: str):
        """处理单个PDF文件"""
        # 1. 上传文件
        pdf_url = self.upload_file(file_path)
        if not pdf_url:
            return None

        # 2. 创建MinerU任务
        print("⚙️ 创建解析任务...")
        task_url = 'https://mineru.net/api/v4/extract/task'
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.token}'
        }
        data = {
            'url': pdf_url,
            'is_ocr': True,
            'enable_formula': True,
            'enable_table': True,
            'language': 'ch'  # 中文文档
        }
        response = requests.post(task_url, headers=headers, json=data)
        result = response.json()
        if result['code'] != 0:
            print(f"✗ 创建任务失败: {result['msg']}")
            return None
        task_id = result['data']['task_id']
        print(f"✓ 任务ID: {task_id}")

        # 3. 等待处理完成
        print("⏱ 等待处理...")
        while True:
            time.sleep(5)
            status_url = f'https://mineru.net/api/v4/extract/task/{task_id}'
            status_response = requests.get(status_url, headers=headers)
            status_data = status_response.json()
            state = status_data['data']['state']

            if state == 'done':
                zip_url = status_data['data']['full_zip_url']
                print(f"✓ 处理完成！")
                print(f"✓ 下载地址: {zip_url}")
                self.download_and_extract_result(zip_url, file_path, task_id)
                return status_data
            elif state == 'failed':
                print(f"✗ 处理失败: {status_data['data']['err_msg']}")
                return None
            elif state == 'running':
                progress = status_data['data'].get('extract_progress', {})
                extracted = progress.get('extracted_pages', 0)
                total = progress.get('total_pages', 0)
                print(f"⏳ 正在处理... {extracted}/{total} 页")
            else:
                print(f"ℹ️ 状态: {state}")

    def download_and_extract_result(self, zip_url: str, original_pdf_path: str, task_id: str):
        """下载结果文件并解压到以文献名命名的文件夹中"""
        # 获取原始PDF文件名（不含扩展名）
        original_filename = os.path.splitext(os.path.basename(original_pdf_path))[0]
        
        # 创建以文献名命名的文件夹
        article_folder = os.path.join(self.output_dir, original_filename)
        os.makedirs(article_folder, exist_ok=True)
        
        # 创建临时目录存放下载的ZIP
        temp_dir = os.path.join(self.output_dir, "temp_download")
        os.makedirs(temp_dir, exist_ok=True)
        
        # 下载ZIP文件
        zip_path = os.path.join(temp_dir, f"{original_filename}_result.zip")
        try:
            response = requests.get(zip_url, stream=True)
            with open(zip_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            print(f"✓ ZIP文件已下载到: {zip_path}")
        except Exception as e:
            print(f"✗ 下载失败: {e}")
            return
        
        # 直接解压ZIP文件到文献文件夹
        try:
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(article_folder)
            print(f"✓ ZIP文件已解压到文献文件夹: {article_folder}")
            
            # 重命名解压后的文件
            self.rename_extracted_files(article_folder, original_filename)
            
        except Exception as e:
            print(f"✗ 解压失败: {e}")
            return
        
        # 清理临时文件
        try:
            os.remove(zip_path)
            print("✓ 临时ZIP文件已清理")
        except Exception as e:
            print(f"⚠️ 清理临时文件失败: {e}")

    def rename_extracted_files(self, article_folder: str, original_filename: str):
        """重命名解压后的文件"""
        # 遍历文献文件夹中的所有文件
        for root, _, files in os.walk(article_folder):
            for file in files:
                file_path = os.path.join(root, file)
                
                # 根据文件类型确定新文件名
                if file == "full.md":
                    new_filename = f"{original_filename}.md"
                elif file == "layout.json":
                    new_filename = f"{original_filename}_layout.json"
                elif file == "formula.json":
                    new_filename = f"{original_filename}_formula.json"
                elif file == "table.json":
                    new_filename = f"{original_filename}_table.json"
                elif file.endswith('.json') and 'table' in file:
                    # 处理表格相关的JSON文件
                    new_filename = f"{original_filename}_{file}"
                elif file.endswith('.json') and 'formula' in file:
                    # 处理公式相关的JSON文件
                    new_filename = f"{original_filename}_{file}"
                else:
                    # 保持其他文件原名
                    new_filename = file
                
                # 构建新文件路径
                new_file_path = os.path.join(root, new_filename)
                
                # 重命名文件
                if file_path != new_file_path:
                    try:
                        os.rename(file_path, new_file_path)
                        print(f"✓ 文件重命名: {file} -> {new_filename}")
                    except Exception as e:
                        print(f"✗ 重命名文件失败 {file} -> {new_filename}: {e}")

# 使用示例
TOKEN = "eyJ0eXBlIjoiSldUIiwiYWxnIjoiSFM1MTIifQ.eyJqdGkiOiI2OTYwMTM5NyIsInJvbCI6IlJPTEVfUkVHSVNURVIiLCJpc3MiOiJPcGVuWExhYiIsImlhdCI6MTc1Njc4MDI3NSwiY2xpZW50SWQiOiJsa3pkeDU3bnZ5MjJqa3BxOXgydyIsInBob25lIjoiMTM0MTMzOTQwNTkiLCJvcGVuSWQiOm51bGwsInV1aWQiOiI4NzgyYmM4Mi02ZmFlLTQyN2YtOGM0Yy0xOGNjOGUyOWMzZDUiLCJlbWFpbCI6IiIsImV4cCI6MTc1Nzk4OTg3NX0.AFRaNqLRtglJQLv-IUq9hwVAsX00VutZZ9bYa7RnFXqk3uCY9RvM_OrVoKiZAcZHhn3mja3QoWvekEOiyE97AA"
output_dir = r"D:\Backup\Desktop\code\converted of lighting design"  # 指定输出目录
processor = PDFProcessor(TOKEN, output_dir=output_dir)

# 处理整个文件夹
input_folder = r"D:\Backup\Desktop\code\pdf of lighting design"
processor.process_folder(input_folder)