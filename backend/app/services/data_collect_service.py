"""
灯具产品数据采集服务
包含网页爬虫、PDF解析、LLM数据提取、CLIP图像分类功能
"""

import os
import time
import requests
import shutil
import zipfile
import json
import asyncio
import re
from typing import List, Optional, Dict, Any
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

try:
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.edge.service import Service
    from selenium.webdriver.edge.options import Options
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.common.exceptions import WebDriverException, TimeoutException
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

try:
    import torch
    from transformers import CLIPModel, CLIPProcessor
    CLIP_AVAILABLE = True
except ImportError:
    CLIP_AVAILABLE = False

try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False


class DataCollectService:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self._initialized = True
        self.spider_running = False
        self.pdf_running = False
        self.extract_running = False
        self.classify_running = False
        
        self.spider_status = {
            "total_products": 0,
            "current_page": 0,
            "success_count": 0,
            "fail_count": 0,
            "progress": 0
        }
        
        self.pdf_status = {
            "total_files": 0,
            "processed": 0,
            "success": 0,
            "failed": 0,
            "progress": 0,
            "current_file": ""
        }
        
        self.extract_status = {
            "total_files": 0,
            "processed": 0,
            "success": 0,
            "failed": 0,
            "progress": 0
        }
        
        self.classify_status = {
            "total_images": 0,
            "processed": 0,
            "product_images": 0,
            "curve_images": 0,
            "progress": 0
        }
        
        self.logs: List[Dict[str, str]] = []
        
        self.output_dir = os.path.join(os.getcwd(), "collected_data")
        os.makedirs(self.output_dir, exist_ok=True)
        
        self.driver = None
        
        self.llm_base_url = "https://dashscope.aliyuncs.com/compatible-mode/v1"
        self.llm_model = "qwen-plus"
        self.llm_api_key = "sk-88661c33f20d491295400a4ef2a4cf3b"
        
        self.clip_model = None
        self.clip_processor = None
    
    def _add_log(self, message: str, log_type: str = "info"):
        now = datetime.now()
        time_str = now.strftime("%H:%M:%S")
        self.logs.insert(0, {"time": time_str, "message": message, "type": log_type})
        if len(self.logs) > 100:
            self.logs.pop()
        print(f"[{log_type.upper()}] {message}")
    
    def get_status(self) -> Dict[str, Any]:
        return {
            "spider_running": self.spider_running,
            "pdf_running": self.pdf_running,
            "extract_running": self.extract_running,
            "classify_running": self.classify_running,
            "spider": self.spider_status,
            "pdf": self.pdf_status,
            "extract": self.extract_status,
            "classify": self.classify_status,
            "logs": self.logs[:50]
        }
    
    def clear_logs(self):
        self.logs = []
    
    async def start_spider(self, config: Dict[str, Any]) -> bool:
        if self.spider_running:
            return False
        
        if not SELENIUM_AVAILABLE:
            self._add_log("Selenium未安装，无法启动爬虫", "error")
            return False
        
        self.spider_running = True
        self.spider_status = {
            "total_products": 0,
            "current_page": 0,
            "success_count": 0,
            "fail_count": 0,
            "progress": 0
        }
        
        asyncio.create_task(self._run_spider(config))
        return True
    
    def stop_spider(self):
        self.spider_running = False
        self._add_log("用户停止爬虫采集", "warning")
        self._close_driver()
    
    def _close_driver(self):
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass
            self.driver = None
    
    def _create_driver(self, download_dir: str):
        self._close_driver()
        
        edge_options = Options()
        edge_options.add_argument("--headless")
        edge_options.add_argument("--disable-gpu")
        edge_options.add_argument("--window-size=1920,1080")
        edge_options.add_argument("--no-sandbox")
        edge_options.add_argument("--disable-dev-shm-usage")
        edge_options.add_argument("--disable-extensions")
        edge_options.add_experimental_option("prefs", {
            "download.default_directory": download_dir,
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "safebrowsing.enabled": True
        })
        
        self.driver = webdriver.Edge(options=edge_options)
        self.driver.set_page_load_timeout(60)
        return self.driver
    
    def _is_driver_alive(self) -> bool:
        if not self.driver:
            return False
        try:
            self.driver.current_url
            return True
        except:
            return False
    
    async def _run_spider(self, config: Dict[str, Any]):
        source_url = config.get("source_url", "https://luminaires.dialux.com/zh")
        max_pages = config.get("max_pages", 10)
        content_types = config.get("content_types", ["productInfo", "images", "pdf"])
        output_dir = config.get("output_dir", os.path.join(self.output_dir, "spider"))
        
        if not output_dir:
            output_dir = os.path.join(self.output_dir, "spider")
        
        os.makedirs(output_dir, exist_ok=True)
        temp_download_dir = os.path.join(output_dir, "temp_downloads")
        os.makedirs(temp_download_dir, exist_ok=True)
        
        self._add_log(f"开始爬虫采集: {source_url}", "info")
        self._add_log(f"最大页数: {max_pages}", "info")
        self._add_log(f"采集内容: {content_types}", "info")
        self._add_log(f"输出目录: {output_dir}", "info")
        
        try:
            driver = self._create_driver(temp_download_dir)
            if not driver:
                self._add_log("Edge驱动初始化失败", "error")
                self.spider_running = False
                return
        except Exception as e:
            self._add_log(f"Edge驱动初始化失败: {str(e)}", "error")
            self.spider_running = False
            return
        
        all_product_links = []
        
        try:
            driver.get(source_url)
            await asyncio.sleep(5)
            
            page = 1
            max_consecutive_failures = 3
            consecutive_failures = 0
            last_page_count = 0
            
            while self.spider_running:
                if max_pages and page > max_pages:
                    self._add_log(f"已达到最大爬取页数 {max_pages}", "info")
                    break
                
                if not self._is_driver_alive():
                    self._add_log("浏览器连接断开，正在重新连接...", "warning")
                    try:
                        driver = self._create_driver(temp_download_dir)
                        driver.get(source_url)
                        await asyncio.sleep(5)
                    except Exception as e:
                        self._add_log(f"重新连接失败: {str(e)}", "error")
                        break
                
                self._add_log(f"正在处理第 {page} 页", "info")
                self.spider_status["current_page"] = page
                
                try:
                    product_elements = WebDriverWait(driver, 15).until(
                        EC.presence_of_all_elements_located((By.XPATH, '//*[@id="searchResult"]/a'))
                    )
                    current_page_links = []
                    for elem in product_elements:
                        try:
                            href = elem.get_attribute('href')
                            if href:
                                current_page_links.append(href)
                        except:
                            pass
                    
                    current_count = len(current_page_links)
                    
                    if current_count == 0:
                        self._add_log("当前页没有产品，已到达最后一页", "info")
                        break
                    
                    if current_count == last_page_count and current_page_links == all_product_links[-current_count:] if all_product_links else False:
                        self._add_log("检测到重复页面内容，已到达最后一页", "info")
                        break
                    
                    all_product_links.extend(current_page_links)
                    self._add_log(f"第 {page} 页找到 {current_count} 个产品", "success")
                    last_page_count = current_count
                    consecutive_failures = 0
                    
                    try:
                        next_button = WebDriverWait(driver, 15).until(
                            EC.presence_of_element_located((By.XPATH, '//*[@id="nextButton"]'))
                        )
                        
                        button_class = next_button.get_attribute("class") or ""
                        if "disabled" in button_class:
                            self._add_log("下一页按钮已禁用，已到达最后一页", "info")
                            break
                        
                        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", next_button)
                        await asyncio.sleep(1)
                        driver.execute_script("arguments[0].click();", next_button)
                        
                        await asyncio.sleep(3)
                        
                        page += 1
                        
                    except Exception as e:
                        self._add_log(f"翻页时出错: {str(e)}", "error")
                        consecutive_failures += 1
                        if consecutive_failures >= max_consecutive_failures:
                            self._add_log(f"连续 {max_consecutive_failures} 次翻页失败，停止爬取", "error")
                            break
                        
                except Exception as e:
                    self._add_log(f"处理第 {page} 页时出错: {str(e)}", "error")
                    consecutive_failures += 1
                    if consecutive_failures >= max_consecutive_failures:
                        self._add_log(f"连续 {max_consecutive_failures} 次处理失败，停止爬取", "error")
                        break
                
                self.spider_status["progress"] = int((page / max_pages) * 50) if max_pages else 50
            
            total_products = len(all_product_links)
            self.spider_status["total_products"] = total_products
            self._add_log(f"总共找到 {total_products} 个产品链接，开始采集详情...", "info")
            
            for i, product_url in enumerate(all_product_links):
                if not self.spider_running:
                    break
                
                product_id = product_url.split('/')[-1]
                self._add_log(f"正在处理产品 {i+1}/{total_products}: {product_id}", "info")
                
                try:
                    if not self._is_driver_alive():
                        self._add_log("浏览器连接断开，正在重新连接...", "warning")
                        driver = self._create_driver(temp_download_dir)
                        if not driver:
                            self._add_log("重新连接失败，跳过此产品", "error")
                            self.spider_status["fail_count"] += 1
                            continue
                    
                    product_dir = os.path.join(output_dir, product_id)
                    os.makedirs(product_dir, exist_ok=True)
                    
                    if "pdf" in content_types:
                        pdf_url = f"https://luminaires.dialux.com/zh/article/pdf/{product_id}"
                        headers = {
                            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                            'Referer': product_url
                        }
                        
                        max_retries = 3
                        for attempt in range(max_retries):
                            try:
                                response = requests.get(pdf_url, headers=headers, stream=True, timeout=30)
                                if response.status_code == 200:
                                    pdf_filename = os.path.join(product_dir, f"{product_id}.pdf")
                                    with open(pdf_filename, 'wb') as f:
                                        for chunk in response.iter_content(1024):
                                            f.write(chunk)
                                    self._add_log(f"PDF下载成功: {product_id}.pdf", "success")
                                    break
                                else:
                                    await asyncio.sleep(2)
                            except Exception as e:
                                if attempt == max_retries - 1:
                                    self._add_log(f"PDF下载失败: {str(e)}", "error")
                                await asyncio.sleep(3)
                    
                    self.spider_status["success_count"] += 1
                    self._add_log(f"产品 {product_id} 采集完成", "success")
                    
                except Exception as e:
                    self._add_log(f"处理产品失败: {str(e)}", "error")
                    self.spider_status["fail_count"] += 1
                    
                    try:
                        driver = self._create_driver(temp_download_dir)
                    except:
                        pass
                
                self.spider_status["progress"] = 50 + int(((i + 1) / total_products) * 50) if total_products > 0 else 100
            
            self._add_log(f"爬虫采集完成! 成功: {self.spider_status['success_count']}, 失败: {self.spider_status['fail_count']}", "success")
            
        except Exception as e:
            self._add_log(f"爬虫运行错误: {str(e)}", "error")
        finally:
            self._close_driver()
            self.spider_running = False
            self.spider_status["progress"] = 100
            if os.path.exists(temp_download_dir):
                shutil.rmtree(temp_download_dir, ignore_errors=True)
    
    async def start_pdf_parse(self, config: Dict[str, Any]) -> bool:
        if self.pdf_running:
            return False
        
        self.pdf_running = True
        self.pdf_status = {
            "total_files": 0,
            "processed": 0,
            "success": 0,
            "failed": 0,
            "progress": 0,
            "current_file": ""
        }
        
        asyncio.create_task(self._run_pdf_parse(config))
        return True
    
    def stop_pdf_parse(self):
        self.pdf_running = False
        self._add_log("用户停止PDF解析", "warning")
    
    async def _run_pdf_parse(self, config: Dict[str, Any]):
        pdf_dir = config.get("pdf_dir", "")
        output_dir = config.get("output_dir", os.path.join(self.output_dir, "pdf_parsed"))
        api_token = config.get("api_token", "")
        options = config.get("options", ["is_ocr", "enable_formula", "enable_table"])
        language = config.get("language", "ch")
        
        if not pdf_dir or not os.path.exists(pdf_dir):
            self._add_log(f"PDF目录不存在: {pdf_dir}", "error")
            self.pdf_running = False
            return
        
        os.makedirs(output_dir, exist_ok=True)
        
        self._add_log("开始PDF解析...", "info")
        self._add_log(f"PDF目录: {pdf_dir}", "info")
        self._add_log(f"输出目录: {output_dir}", "info")
        
        pdf_files = []
        for root, _, files in os.walk(pdf_dir):
            for file in files:
                if file.lower().endswith('.pdf'):
                    pdf_files.append(os.path.join(root, file))
        
        if not pdf_files:
            for root, _, files in os.walk(pdf_dir):
                for file in files:
                    if file.lower().endswith('.zip'):
                        zip_path = os.path.join(root, file)
                        try:
                            with zipfile.ZipFile(zip_path, 'r') as z:
                                for name in z.namelist():
                                    if name.lower().endswith('.pdf'):
                                        extract_path = os.path.join(root, name)
                                        z.extract(name, root)
                                        pdf_files.append(extract_path)
                        except Exception as e:
                            self._add_log(f"解压失败 {file}: {str(e)}", "error")
        
        self.pdf_status["total_files"] = len(pdf_files)
        self._add_log(f"找到 {len(pdf_files)} 个PDF文件", "info")
        
        if not api_token:
            self._add_log("未配置MinerU API Token，无法解析PDF", "error")
            self.pdf_running = False
            return
        
        for i, pdf_file in enumerate(pdf_files):
            if not self.pdf_running:
                break
            
            self.pdf_status["current_file"] = os.path.basename(pdf_file)
            self._add_log(f"正在处理: {os.path.basename(pdf_file)}", "info")
            
            try:
                result = await self._parse_pdf_with_mineru(pdf_file, output_dir, api_token, options, language)
                if result:
                    self.pdf_status["success"] += 1
                    self._add_log(f"解析成功: {os.path.basename(pdf_file)}", "success")
                else:
                    self.pdf_status["failed"] += 1
                    self._add_log(f"解析失败: {os.path.basename(pdf_file)}", "error")
            except Exception as e:
                self.pdf_status["failed"] += 1
                self._add_log(f"解析错误 {os.path.basename(pdf_file)}: {str(e)}", "error")
            
            self.pdf_status["processed"] = i + 1
            self.pdf_status["progress"] = int(((i + 1) / len(pdf_files)) * 100) if pdf_files else 100
        
        self._add_log("PDF解析完成!", "success")
        self.pdf_running = False
    
    async def _parse_pdf_with_mineru(self, pdf_path: str, output_dir: str, token: str, options: List[str], language: str) -> bool:
        try:
            filename = os.path.basename(pdf_path)
            
            upload_url = await self._upload_to_tmpfiles(pdf_path)
            if not upload_url:
                return False
            
            headers = {
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {token}'
            }
            
            data = {
                'url': upload_url,
                'is_ocr': 'is_ocr' in options,
                'enable_formula': 'enable_formula' in options,
                'enable_table': 'enable_table' in options,
                'language': language
            }
            
            response = requests.post('https://mineru.net/api/v4/extract/task', headers=headers, json=data, timeout=30)
            result = response.json()
            
            if result.get('code') != 0:
                self._add_log(f"创建MinerU任务失败: {result.get('msg')}", "error")
                return False
            
            task_id = result['data']['task_id']
            self._add_log(f"MinerU任务已创建: {task_id}", "info")
            
            for _ in range(60):
                await asyncio.sleep(5)
                status_response = requests.get(f'https://mineru.net/api/v4/extract/task/{task_id}', headers=headers, timeout=30)
                status_data = status_response.json()
                state = status_data['data']['state']
                
                if state == 'done':
                    zip_url = status_data['data']['full_zip_url']
                    return await self._download_and_extract(zip_url, output_dir, filename)
                elif state == 'failed':
                    self._add_log(f"MinerU处理失败: {status_data['data'].get('err_msg')}", "error")
                    return False
            
            self._add_log("MinerU处理超时", "error")
            return False
            
        except Exception as e:
            self._add_log(f"MinerU API调用失败: {str(e)}", "error")
            return False
    
    async def _upload_to_tmpfiles(self, file_path: str) -> Optional[str]:
        try:
            self._add_log(f"上传文件到临时服务器: {os.path.basename(file_path)}", "info")
            with open(file_path, 'rb') as f:
                response = requests.post('https://tmpfiles.org/api/v1/upload', files={'file': f}, timeout=120)
            
            if response.status_code == 200:
                result = response.json()
                url = result['data']['url']
                download_url = url.replace('tmpfiles.org/', 'tmpfiles.org/dl/')
                self._add_log(f"文件上传成功", "success")
                return download_url
            else:
                self._add_log(f"文件上传失败: {response.status_code}", "error")
        except Exception as e:
            self._add_log(f"文件上传失败: {str(e)}", "error")
        return None
    
    async def _download_and_extract(self, zip_url: str, output_dir: str, original_name: str) -> bool:
        try:
            base_name = os.path.splitext(original_name)[0]
            article_folder = os.path.join(output_dir, base_name)
            os.makedirs(article_folder, exist_ok=True)
            
            self._add_log(f"下载解析结果...", "info")
            response = requests.get(zip_url, stream=True, timeout=120)
            
            zip_path = os.path.join(output_dir, f"{base_name}.zip")
            with open(zip_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            self._add_log(f"解压文件...", "info")
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(article_folder)
            
            os.remove(zip_path)
            self._add_log(f"解析结果保存到: {article_folder}", "success")
            return True
        except Exception as e:
            self._add_log(f"下载解压失败: {str(e)}", "error")
            return False
    
    async def start_extract(self, config: Dict[str, Any]) -> bool:
        if self.extract_running:
            return False
        
        self.extract_running = True
        self.extract_status = {
            "total_files": 0,
            "processed": 0,
            "success": 0,
            "failed": 0,
            "progress": 0
        }
        
        asyncio.create_task(self._run_extract(config))
        return True
    
    def stop_extract(self):
        self.extract_running = False
        self._add_log("用户停止数据提取", "warning")
    
    async def _run_extract(self, config: Dict[str, Any]):
        md_dir = config.get("md_dir", "")
        output_dir = config.get("output_dir", os.path.join(self.output_dir, "extracted"))
        
        if not md_dir or not os.path.exists(md_dir):
            self._add_log(f"Markdown目录不存在: {md_dir}", "error")
            self.extract_running = False
            return
        
        os.makedirs(output_dir, exist_ok=True)
        
        self._add_log("开始LLM数据提取...", "info")
        self._add_log(f"使用模型: {self.llm_model}", "info")
        self._add_log(f"API地址: {self.llm_base_url}", "info")
        
        md_files = []
        for root, _, files in os.walk(md_dir):
            for file in files:
                if file.lower().endswith('.md'):
                    md_files.append(os.path.join(root, file))
        
        self.extract_status["total_files"] = len(md_files)
        self._add_log(f"找到 {len(md_files)} 个Markdown文件", "info")
        
        if not OPENAI_AVAILABLE:
            self._add_log("OpenAI库未安装，无法进行LLM提取", "error")
            self.extract_running = False
            return
        
        for i, md_file in enumerate(md_files):
            if not self.extract_running:
                break
            
            self._add_log(f"正在处理 [{i+1}/{len(md_files)}]: {os.path.basename(md_file)}", "info")
            
            try:
                with open(md_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                extracted_data = await self._extract_with_llm(content)
                
                if extracted_data:
                    rel_path = os.path.relpath(os.path.dirname(md_file), md_dir)
                    output_subdir = os.path.join(output_dir, rel_path) if rel_path != '.' else output_dir
                    os.makedirs(output_subdir, exist_ok=True)
                    
                    output_file = os.path.join(output_subdir, f"{os.path.splitext(os.path.basename(md_file))[0]}.json")
                    with open(output_file, 'w', encoding='utf-8') as f:
                        json.dump(extracted_data, f, ensure_ascii=False, indent=2)
                    
                    self.extract_status["success"] += 1
                    self._add_log(f"提取成功: {os.path.basename(md_file)}", "success")
                else:
                    self.extract_status["failed"] += 1
                    self._add_log(f"提取失败: {os.path.basename(md_file)}", "error")
                
            except Exception as e:
                self.extract_status["failed"] += 1
                self._add_log(f"提取错误 {os.path.basename(md_file)}: {str(e)}", "error")
            
            self.extract_status["processed"] = i + 1
            self.extract_status["progress"] = int(((i + 1) / len(md_files)) * 100) if md_files else 100
        
        self._add_log("数据提取完成!", "success")
        self.extract_running = False
    
    def _preprocess_content(self, text: str) -> str:
        """预处理文本内容"""
        text = re.sub(r'[::]', ':', text)
        text = re.sub(r'\s+', ' ', text)
        text = re.sub(r'[\x00-\x1F\x7F-\x9F]', ' ', text)
        text = re.sub(r'\$', '', text)
        return text.strip()
    
    def _fix_json_common_issues(self, json_str: str) -> str:
        """修复JSON字符串中的常见问题"""
        try:
            json_str = re.sub(r'\\([^"\\/bfnrtu])', r'\1', json_str)
            json_str = json_str.replace('$', '')
            json_str = json_str.replace(': true', ': "true"')
            json_str = json_str.replace(': false', ': "false"')
            json_str = json_str.replace(': null', ': ""')
            json_str = re.sub(r',\s*([}\]])', r'\1', json_str)
            json_str = json_str.replace('"",', '"",')
            json_str = json_str.replace('""",', '"",')
            json_str = json_str.replace('"。"', '""')
            json_str = json_str.replace('"，"', '""')
            json_str = json_str.replace('":"', '": "')
            json_str = json_str.replace('":"', '": "')
            json_str = json_str.replace('"："', '""')
            json_str = json_str.replace('“', '"').replace('”', '"')
            
            open_braces = json_str.count('{')
            close_braces = json_str.count('}')
            if open_braces > close_braces:
                json_str += '}' * (open_braces - close_braces)
            
            return json_str
        except Exception:
            return json_str
    
    def _attempt_fix_json(self, json_str: str) -> Optional[str]:
        """尝试修复不完整的JSON响应"""
        try:
            open_braces = json_str.count('{')
            close_braces = json_str.count('}')
            
            if open_braces > close_braces:
                missing = open_braces - close_braces
                fixed_json = json_str + '}' * missing
                return fixed_json
            
            last_brace = json_str.rfind('}')
            if last_brace != -1:
                possible_json = json_str[:last_brace+1]
                try:
                    json.loads(possible_json)
                    return possible_json
                except:
                    pass
                
            if not json_str.endswith('}'):
                fixed_json = json_str + '}'
                try:
                    json.loads(fixed_json)
                    return fixed_json
                except:
                    pass
        except Exception:
            pass
        
        return None
    
    async def _extract_with_llm(self, content: str, fields: List[str] = None, retry_count: int = 0) -> Optional[Dict[str, Any]]:
        """使用LLM提取结构化数据"""
        try:
            client = OpenAI(api_key=self.llm_api_key, base_url=self.llm_base_url)
            
            system_prompt = """您是一个专业的数据提取专家，请严格从灯具技术文档中提取结构化参数并输出JSON格式。
输出必须完全遵循以下结构：

{
  "产品基础信息": {
    "产品型号": "",
    "产品编号": "",
    "品牌": "",
    "创建信息": "",
    "说明": ""
  },
  "物理特性": {
    "外壳材质": "",
    "安装方式": "",
    "形状与尺寸(毫米)": {
      "长度": "",
      "宽度": "",
      "高度": ""
    },
    "可调性": ""
  },
  "光学特性": {
    "光源种类": "",
    "额定光源功率(瓦)": "",
    "总光通量(流明)": "",
    "光效(流明/瓦)": "",
    "色温(K)": "",
    "显色指数(RA)": "",
    "光输出比(%)": "",
    "SDIM值": "",
    "统一眩光值(UGR)": ""
  },
  "电气特性": {
    "系统功率(瓦)": "",
    "功率因数": "",
    "保护类别": ""
  },
  "防护与寿命": {
    "防护等级(IP)": "",
    "使用寿命(小时)": ""
  }
}

重要要求：
1. 字段名称严格匹配上述格式（包括括号内的单位说明）
2. 数值字段只保留数字，去掉所有单位符号（如"4000K"变为"4000"，"100%"变为"100"）
3. 空值字段返回空字符串""
4. 不要包含任何额外说明，仅输出JSON
5. 确保所有数值都以字符串格式存储
6. 输出必须是一个完整的JSON对象，不要有多余内容
7. 避免在字符串中使用特殊转义字符
8. 尽可能从文档中提取信息，不要留空"""

            processed_content = self._preprocess_content(content)
            
            response = client.chat.completions.create(
                model=self.llm_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": processed_content[:6000]}
                ],
                temperature=0.1,
                max_tokens=2500
            )
            
            result_text = response.choices[0].message.content.strip()
            
            for marker in ["```json", "```", "JSON", "json", "`"]:
                result_text = result_text.replace(marker, '')
            
            result_text = self._fix_json_common_issues(result_text)
            
            try:
                data = json.loads(result_text.strip())
                return data
            except json.JSONDecodeError as e:
                fixed_json = self._attempt_fix_json(result_text)
                if fixed_json:
                    try:
                        data = json.loads(fixed_json)
                        self._add_log("JSON修复成功", "warning")
                        return data
                    except:
                        pass
                
                if retry_count < 2:
                    self._add_log(f"JSON解析失败，重试中... ({retry_count + 1}/2)", "warning")
                    await asyncio.sleep(2)
                    return await self._extract_with_llm(content, fields, retry_count + 1)
                
                self._add_log(f"JSON解析失败: {str(e)}", "error")
                return None
            
        except Exception as e:
            self._add_log(f"LLM提取失败: {str(e)}", "error")
            return None
    
    async def start_classify(self, config: Dict[str, Any]) -> bool:
        if self.classify_running:
            return False
        
        self.classify_running = True
        self.classify_status = {
            "total_images": 0,
            "processed": 0,
            "product_images": 0,
            "curve_images": 0,
            "progress": 0
        }
        
        asyncio.create_task(self._run_classify(config))
        return True
    
    def stop_classify(self):
        self.classify_running = False
        self._add_log("用户停止图像分类", "warning")
    
    def _init_clip_model(self):
        if not CLIP_AVAILABLE:
            return None, None
        
        if self.clip_model is None:
            try:
                self._add_log("正在加载CLIP模型...", "info")
                
                local_model_path = os.path.join(
                    os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))),
                    "clip-vit-base-patch32"
                )
                
                if os.path.exists(local_model_path):
                    self._add_log(f"使用本地CLIP模型: {local_model_path}", "info")
                    self.clip_model = CLIPModel.from_pretrained(local_model_path)
                    self.clip_processor = CLIPProcessor.from_pretrained(local_model_path)
                else:
                    self._add_log(f"本地模型路径不存在: {local_model_path}", "warning")
                    os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'
                    
                    local_cache = os.path.join(self.output_dir, "clip_model")
                    os.makedirs(local_cache, exist_ok=True)
                    
                    model_name = "openai/clip-vit-base-patch32"
                    self.clip_model = CLIPModel.from_pretrained(
                        model_name, 
                        cache_dir=local_cache,
                        use_safetensors=True
                    )
                    self.clip_processor = CLIPProcessor.from_pretrained(
                        model_name, 
                        cache_dir=local_cache
                    )
                
                self._add_log("CLIP模型加载成功", "success")
            except Exception as e:
                self._add_log(f"CLIP模型加载失败: {str(e)}", "error")
                self._add_log("将使用降级策略（基于文件名分类）", "info")
                return None, None
        
        return self.clip_model, self.clip_processor
    
    def _classify_image_with_clip(self, image_path: str, model, processor) -> Dict[str, Any]:
        try:
            image = Image.open(image_path)
            
            text_list = [
                "a photo of a light product with text descriptions",
                "a photo of the luminous intensity distribution curve of a lighting fixture with a yellow luminous area",
            ]
            
            inputs = processor(text=text_list, images=image, return_tensors="pt", padding=True)
            
            with torch.no_grad():
                outputs = model(**inputs)
                logits_per_image = outputs.logits_per_image
                probs = logits_per_image.softmax(dim=1)
            
            max_prob_idx = probs.argmax().item()
            max_prob = probs[0][max_prob_idx].item()
            
            return {
                "is_product": max_prob_idx == 0,
                "is_distribution": max_prob_idx == 1,
                "confidence": max_prob,
                "predicted_label": text_list[max_prob_idx]
            }
            
        except Exception as e:
            return {
                "is_product": False,
                "is_distribution": False,
                "confidence": 0.0,
                "predicted_label": "error"
            }
    
    async def _run_classify(self, config: Dict[str, Any]):
        image_dir = config.get("image_dir", "")
        output_dir = config.get("output_dir", os.path.join(self.output_dir, "classified"))
        
        if not image_dir or not os.path.exists(image_dir):
            self._add_log(f"图像目录不存在: {image_dir}", "error")
            self.classify_running = False
            return
        
        os.makedirs(output_dir, exist_ok=True)
        
        self._add_log("开始CLIP图像分类...", "info")
        
        image_files = []
        for root, _, files in os.walk(image_dir):
            for file in files:
                if file.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.gif', '.webp')):
                    image_files.append(os.path.join(root, file))
        
        self.classify_status["total_images"] = len(image_files)
        self._add_log(f"找到 {len(image_files)} 张图片", "info")
        
        clip_model, clip_processor = self._init_clip_model()
        
        product_dir = os.path.join(output_dir, "product_images")
        curve_dir = os.path.join(output_dir, "curve_images")
        extra_dir = os.path.join(output_dir, "extra_images")
        os.makedirs(product_dir, exist_ok=True)
        os.makedirs(curve_dir, exist_ok=True)
        os.makedirs(extra_dir, exist_ok=True)
        
        for i, image_file in enumerate(image_files):
            if not self.classify_running:
                break
            
            self._add_log(f"正在分类: {os.path.basename(image_file)}", "info")
            
            try:
                if clip_model and clip_processor and PIL_AVAILABLE:
                    classification = self._classify_image_with_clip(image_file, clip_model, clip_processor)
                    
                    if classification["is_product"]:
                        self.classify_status["product_images"] += 1
                        target_dir = product_dir
                    elif classification["is_distribution"]:
                        self.classify_status["curve_images"] += 1
                        target_dir = curve_dir
                    else:
                        target_dir = extra_dir
                    
                    dest_path = os.path.join(target_dir, os.path.basename(image_file))
                    if image_file != dest_path:
                        shutil.copy2(image_file, dest_path)
                    
                    self._add_log(f"分类结果: {os.path.basename(image_file)} -> {os.path.basename(target_dir)} (置信度: {classification['confidence']:.2f})", "success")
                else:
                    filename_lower = os.path.basename(image_file).lower()
                    if "curve" in filename_lower or "配光" in filename_lower or "distribution" in filename_lower:
                        self.classify_status["curve_images"] += 1
                        shutil.copy2(image_file, os.path.join(curve_dir, os.path.basename(image_file)))
                    else:
                        self.classify_status["product_images"] += 1
                        shutil.copy2(image_file, os.path.join(product_dir, os.path.basename(image_file)))
                    self._add_log(f"模拟分类: {os.path.basename(image_file)}", "success")
                
            except Exception as e:
                self._add_log(f"分类错误 {os.path.basename(image_file)}: {str(e)}", "error")
            
            self.classify_status["processed"] = i + 1
            self.classify_status["progress"] = int(((i + 1) / len(image_files)) * 100) if image_files else 100
        
        self._add_log("图像分类完成!", "success")
        self.classify_running = False


def get_data_collect_service() -> DataCollectService:
    return DataCollectService()
