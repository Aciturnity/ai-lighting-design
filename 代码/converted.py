import os
import json
import re
import logging
import traceback
import requests
import time
import sys
from typing import Dict, Any, List, Set, Optional

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('lamp_extraction.log'),
        logging.StreamHandler()
    ]
)

# 本地 LLM API 配置
LLM_API_URL = "http://127.0.0.1:1234/v1/chat/completions"
API_KEY = "1"  # 如果不需要认证可以使用任意值

def is_empty_json(data: Dict[str, Any]) -> bool:
    """检查JSON数据是否为空或不完整"""
    if not data:
        return True
    
    # 检查产品基础信息是否为空
    basic_info = data.get("产品基础信息", {})
    if not basic_info.get("产品型号") and not basic_info.get("品牌"):
        return True
    
    # 检查其他部分是否大部分为空
    empty_count = 0
    total_fields = 0
    
    for section in ["物理特性", "光学特性", "电气特性", "防护与寿命"]:
        section_data = data.get(section, {})
        for key, value in section_data.items():
            total_fields += 1
            if key == "形状与尺寸(毫米)":
                for dim in value.values():
                    if not dim:
                        empty_count += 1
            elif not value:
                empty_count += 1
    
    # 如果超过70%的字段为空，则认为是不完整的数据
    if total_fields > 0 and empty_count / total_fields > 0.7:
        return True
    
    return False

def extract_info_from_md(file_path: str, retry_count: int = 0) -> Optional[Dict[str, Any]]:
    """处理单个Markdown文件,包含详细的错误处理"""
    try:
        # 直接读取Markdown文件内容
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 修改后的系统提示词（包含数值格式要求）
        system_prompt = """
您是一个专业的数据提取专家,请严格从灯具技术文档中提取结构化参数并输出JSON格式。

【重要：OCR数据格式说明】
输入数据通常是Python列表格式的OCR识别结果，例如：
['产品资料', 'LED MTD0700312/15-皓工-3.5W-3000K-棱镜', '140045259', 'OPPLE', 'IP', '20', ...]

解析规则：
1. 产品型号：通常是列表中第二个元素（索引1），是完整的产品标识字符串，不要截取或修改
   - 正确：'LED MTD0700312/15-皓工-3.5W-3000K-棱镜'
   - 错误：'MTD0700312/15' 或 'LED MTD0700312/15'
   
2. 品牌：是列表中独立的品牌名称元素，如'OPPLE'、'飞利浦'、'欧司朗'等
   - 不要从产品型号中提取品牌（型号中的'皓工'等可能是系列名或供应商名，不是品牌）
   - 品牌通常出现在列表前几个位置，是单独的元素
   
3. 产品编号：列表中可能是纯数字的元素，如'140045259'

输出必须完全遵循以下结构,若缺少信息按以下结构自行添加：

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
4. 不要包含任何额外说明,仅输出JSON
5. 确保所有数值都以字符串格式存储（如"35"而不是数值35)
6. 输出必须是一个完整的JSON对象,不要有多余内容
7. 避免在字符串中使用特殊转义字符（如\\、$等）
8. 尽可能从文档中提取信息，不要留空
9. 产品型号必须保持完整，不要截取或拆分
10. 品牌必须是列表中独立的品牌名元素，不要从型号中推断
"""

        # 预处理文本
        def preprocess_content(text):
            # 统一分隔符
            text = re.sub(r'[::]', ':', text)
            # 压缩多余空格
            text = re.sub(r'\s+', ' ', text)
            # 移除可能导致解析问题的特殊字符
            text = re.sub(r'[\x00-\x1F\x7F-\x9F]', ' ', text)
            # 移除美元符号
            text = re.sub(r'\$', '', text)
            return text.strip()

        # 准备API请求
        payload = {
            "model": "qwen3-4b-instruct-2507",
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": preprocess_content(content)}
            ],
            "temperature": 0.1,
            "max_tokens": 2500  # 增加令牌数量确保完整输出
        }

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {API_KEY}"
        }

        try:
            # 发送请求到本地LLM
            response = requests.post(LLM_API_URL, json=payload, headers=headers, timeout=180)  # 增加超时时间
            
            if response.status_code != 200:
                logging.error(f"API请求失败: {response.status_code} - {response.text}")
                return None
                
            # 提取响应内容
            response_data = response.json()
            if 'choices' not in response_data or len(response_data['choices']) == 0:
                logging.error(f"无效的API响应: {response_data}")
                return None
                
            json_str = response_data['choices'][0]['message']['content'].strip()
            
            # 清洗JSON响应
            for marker in ["```json", "```", "JSON", "json", "`"]:
                json_str = json_str.replace(marker, '')
            
            # 修复常见的JSON问题
            json_str = fix_json_common_issues(json_str)
            
            # 尝试解析JSON
            try:
                data = json.loads(json_str)
                
                # 验证基本结构
                required_sections = ["产品基础信息", "物理特性", "光学特性", "电气特性", "防护与寿命"]
                for section in required_sections:
                    if section not in data:
                        logging.warning(f"缺少必要部分 '{section}'，尝试继续处理")
                        
                return data
            except json.JSONDecodeError as e:
                # 尝试修复不完整的JSON
                fixed_json = attempt_fix_json(json_str)
                if fixed_json:
                    try:
                        data = json.loads(fixed_json)
                        logging.warning(f"JSON修复成功: {file_path}")
                        return data
                    except:
                        pass
                
                # 记录详细的错误信息
                logging.error(f"JSON解析失败: {file_path}")
                logging.error(f"错误详情: {str(e)}")
                logging.error(f"响应内容: {json_str[:1000]}")
                
                # 如果还有重试次数，则重试
                if retry_count < 2:
                    logging.info(f"第{retry_count+1}次重试: {file_path}")
                    time.sleep(2)  # 等待2秒再重试
                    return extract_info_from_md(file_path, retry_count + 1)
                
                return None
                
        except requests.exceptions.Timeout:
            logging.error(f"API请求超时: {file_path}")
            return None
        except requests.exceptions.RequestException as e:
            logging.error(f"API请求错误: {file_path}\n{str(e)}")
            return None
    
    except Exception as e:
        logging.error(f"处理文件错误: {file_path}\n错误详情: {str(e)}\n{traceback.format_exc()}")
        return None

def fix_json_common_issues(json_str: str) -> str:
    """修复JSON字符串中的常见问题"""
    try:
        # 修复无效转义序列（如\%）
        json_str = re.sub(r'\\([^"\\/bfnrtu])', r'\1', json_str)
        
        # 修复未转义的双引号
        json_str = re.sub(r'([^\\])"([^"\\])', r'\1\"\2', json_str)
        
        # 修复美元符号问题
        json_str = json_str.replace('$', '')
        
        # 修复布尔值问题
        json_str = json_str.replace(': true', ': "true"')
        json_str = json_str.replace(': false', ': "false"')
        json_str = json_str.replace(': null', ': "null"')
        
        # 修复尾随逗号
        json_str = re.sub(r',\s*([}\]])', r'\1', json_str)
        
        # 修复缺失逗号
        json_str = re.sub(r'("\s*)(\n\s*")', r'\1,\2', json_str)
        
        # 修复中文引号问题
        json_str = json_str.replace('“', '"').replace('”', '"')
        
        # 修复不匹配的括号
        open_braces = json_str.count('{')
        close_braces = json_str.count('}')
        if open_braces > close_braces:
            json_str += '}' * (open_braces - close_braces)
        elif close_braces > open_braces:
            # 移除多余的闭括号
            json_str = re.sub(r'}[^{]*$', '}', json_str)
        
        return json_str
    except Exception:
        return json_str

def attempt_fix_json(json_str: str) -> Optional[str]:
    """尝试修复不完整的JSON响应"""
    try:
        # 尝试添加缺失的括号
        open_braces = json_str.count('{')
        close_braces = json_str.count('}')
        
        # 添加缺失的结束括号
        if open_braces > close_braces:
            missing = open_braces - close_braces
            fixed_json = json_str + '}' * missing
            return fixed_json
        
        # 尝试找到最后一个有效的JSON对象
        last_brace = json_str.rfind('}')
        if last_brace != -1:
            possible_json = json_str[:last_brace+1]
            try:
                json.loads(possible_json)
                return possible_json
            except:
                pass
                
        # 尝试添加结束括号到最外层对象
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

def find_existing_json_files(output_folder: str) -> Dict[str, Dict[str, Any]]:
    """查找并加载所有已存在的JSON文件"""
    existing_files = {}
    
    for root, _, files in os.walk(output_folder):
        for file in files:
            if file.endswith('.json'):
                file_path = os.path.join(root, file)
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                    existing_files[file_path] = data
                except:
                    # 如果JSON文件损坏，标记为需要重新处理
                    existing_files[file_path] = None
                    
    return existing_files

def find_md_files(input_folder: str) -> List[str]:
    """查找所有Markdown文件"""
    md_files = []
    for root, _, files in os.walk(input_folder):
        for file in files:
            if file.lower().endswith('.md'):
                md_files.append(os.path.join(root, file))
    return md_files

def get_corresponding_json_path(md_path: str, input_folder: str, output_folder: str) -> str:
    """获取Markdown文件对应的JSON路径"""
    # 保持相对路径结构
    rel_path = os.path.relpath(os.path.dirname(md_path), input_folder)
    output_subdir = os.path.join(output_folder, rel_path)
    os.makedirs(output_subdir, exist_ok=True)
    
    # 生成输出文件名
    base_name = os.path.basename(md_path)
    # 移除文件扩展名并添加.json
    if base_name.endswith('.md'):
        output_file = base_name[:-3] + '.json'
    else:
        output_file = base_name + '.json'
    
    return os.path.join(output_subdir, output_file)

def process_folder(input_folder: str, output_folder: str):
    """批量处理文件夹中的所有Markdown文件"""
    # 确保输出目录存在
    os.makedirs(output_folder, exist_ok=True)
    
    # 查找所有Markdown文件
    md_files = find_md_files(input_folder)
    total_files = len(md_files)
    logging.info(f"找到 {total_files} 个Markdown文件需要处理")
    
    # 查找已存在的JSON文件
    existing_json_files = find_existing_json_files(output_folder)
    
    # 计数器
    processed = 0
    skipped = 0
    errors = 0
    reprocessed = 0
    
    # 文件处理进度统计
    start_total_time = time.time()
    last_log_time = start_total_time
    files_per_minute = 0
    
    # 加载上一次的进度（如果存在）
    progress_file = os.path.join(output_folder, "progress.json")
    last_processed_index = 0
    if os.path.exists(progress_file):
        try:
            with open(progress_file, 'r', encoding='utf-8') as f:
                progress = json.load(f)
                last_processed_index = progress.get("last_index", 0)
                logging.info(f"找到进度文件，将从上次处理的位置继续: {last_processed_index}/{total_files}")
        except:
            pass
    
    for i, input_path in enumerate(md_files):
        if i < last_processed_index:
            skipped += 1
            continue
        
        # 获取对应的JSON路径
        output_path = get_corresponding_json_path(input_path, input_folder, output_folder)
        
        # 检查是否需要重新处理
        need_process = True
        if output_path in existing_json_files:
            existing_data = existing_json_files[output_path]
            if existing_data is not None and not is_empty_json(existing_data):
                # 文件已存在且内容完整，跳过
                need_process = False
                skipped += 1
                if i % 100 == 0:  # 每100个文件记录一次跳过信息
                    logging.info(f"[{i+1}/{total_files}] 跳过已处理文件: {input_path}")
            else:
                # 文件存在但内容为空或不完整，需要重新处理
                reprocessed += 1
                logging.info(f"[{i+1}/{total_files}] 重新处理不完整文件: {input_path}")
        
        if not need_process:
            continue
        
        current_time = time.time()
        
        # 每分钟记录一次处理速度
        if current_time - last_log_time >= 60:
            mins = (current_time - start_total_time) / 60
            files_per_minute = max(1, processed / mins) if mins > 0 else 0
            last_log_time = current_time
        
        # 处理文件
        if i % 10 == 0 or i == len(md_files) - 1:  # 每10个文件或最后一个文件记录一次
            if files_per_minute > 0:
                eta = (total_files - i) / files_per_minute
                logging.info(f"[{i+1}/{total_files}] 处理中 - 速度: {files_per_minute:.1f} 文件/分钟 - 预计剩余时间: {eta:.1f} 分钟")
            else:
                logging.info(f"[{i+1}/{total_files}] 处理中")
        
        file_start_time = time.time()
        
        try:
            result = extract_info_from_md(input_path)
            if result:
                with open(output_path, 'w', encoding='utf-8') as f:
                    json.dump(result, f, indent=2, ensure_ascii=False)
                processed += 1
                elapsed = time.time() - file_start_time
                if i % 100 == 0:  # 每100个文件记录一次成功信息
                    logging.info(f"✓ 成功保存 ({elapsed:.1f}s): {output_path}")
            else:
                errors += 1
                logging.error(f"✗ 提取失败: {input_path}")
        except Exception as e:
            errors += 1
            logging.error(f"✗ 处理失败: {input_path}\n错误: {str(e)}")
        
        # 每100个文件保存一次进度
        if (i + 1) % 100 == 0 or (i + 1) == total_files:
            progress = {
                "processed": processed,
                "skipped": skipped,
                "reprocessed": reprocessed,
                "errors": errors,
                "total": total_files,
                "last_index": i + 1,  # 保存当前处理的索引
                "timestamp": time.time()
            }
            with open(progress_file, "w", encoding="utf-8") as f:
                json.dump(progress, f, indent=2, ensure_ascii=False)
    
    # 打印摘要
    total_time = (time.time() - start_total_time) / 60  # 转为分钟
    logging.info(f"\n处理完成! 总数: {total_files}, 成功: {processed}, 重新处理: {reprocessed}, 跳过: {skipped}, 失败: {errors}")
    logging.info(f"总耗时: {total_time:.1f} 分钟, 平均速度: {processed/total_time:.1f} 文件/分钟")
    
    # 删除进度文件
    if os.path.exists(progress_file):
        try:
            os.remove(progress_file)
            logging.info("已清除进度文件")
        except:
            pass

def check_api_connection() -> bool:
    """检查LLM API是否可用"""
    logging.info("测试本地LLM API连接...")
    try:
        # 创建一个简单的测试请求
        test_payload = {
            "model": "qwen3-4b-instruct-2507",  # 使用实际模型名称
            "messages": [{"role": "user", "content": "测试连接"}],
            "max_tokens": 5
        }
        
        # 设置较短超时
        response = requests.post(LLM_API_URL, json=test_payload, timeout=10)
        
        if response.status_code == 200:
            logging.info("LLM API连接成功!")
            return True
        else:
            logging.error(f"API返回异常状态: {response.status_code}")
            logging.error(f"响应内容: {response.text[:500]}")
            return False
    except requests.exceptions.ConnectionError as e:
        logging.error(f"无法连接到LLM API: {str(e)}")
        logging.error("请检查以下问题:")
        logging.error("1. 本地LLM服务是否已启动?")
        logging.error("2. 服务是否运行在正确端口 (127.0.0.1:1234)?")
        logging.error("3. 端口是否被防火墙阻挡?")
        return False
    except requests.exceptions.Timeout:
        logging.error("API连接超时,请检查服务是否响应缓慢或未启动")
        return False
    except Exception as e:
        logging.error(f"无法连接到LLM API: {str(e)}")
        logging.error("请确保本地LLM服务已启动并运行在 http://127.0.0.1:1234")
        return False

def main():
    try:
        # 配置路径
        INPUT_FOLDER = r"D:\Backup\桌面\lamp_products_md"  # 包含Markdown文件的根目录
        OUTPUT_FOLDER = r"D:\Backup\桌面\lamp_products_json"  # 结构化结果的输出目录
        
        # 检查API是否可用
        if not check_api_connection():
            logging.error("无法连接到LLM API,程序终止")
            sys.exit(1)
        
        # 开始批量处理
        process_folder(INPUT_FOLDER, OUTPUT_FOLDER)
        
        logging.info("处理完成! 所有结果保存在: " + OUTPUT_FOLDER)
        
    except KeyboardInterrupt:
        logging.warning("程序被用户中断")
        sys.exit(0)
    except Exception as e:
        logging.error(f"程序发生致命错误: {str(e)}")
        logging.error(traceback.format_exc())
        sys.exit(1)

if __name__ == "__main__":
    # 添加调试日志级别
    logging.getLogger().setLevel(logging.DEBUG)
    main()