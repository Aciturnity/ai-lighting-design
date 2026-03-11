# -*- coding: utf-8 -*-
"""
Milvus 灯具产品库 - 批量插入新数据
支持从JSON文件批量导入，自动生成向量
"""
import json
import os
import numpy as np
from pymilvus import connections, Collection, utility
from langchain_community.embeddings import HuggingFaceBgeEmbeddings
import torch

class DataInserter:
    def __init__(self, collection_name="lighting_products_enzh", device="cpu"):
        self.collection_name = collection_name
        self.device = device
        self.embeddings = None
        self.init_embeddings()
        
        # 连接Milvus
        connections.connect("default", host="localhost", port="19530")
        self.coll = Collection(collection_name)
        self.coll.load()

    def init_embeddings(self):
        """初始化嵌入模型"""
        print(f"初始化嵌入模型，设备: {self.device}")
        try:
            # 使用本地模型路径
            local_model_path = r"C:\Users\MyPC\Downloads\BAAIbge-m3"
            
            self.embeddings = HuggingFaceBgeEmbeddings(
                model_name=local_model_path,
                model_kwargs={'device': self.device},
                encode_kwargs={
                    'normalize_embeddings': True,
                    'batch_size': 32
                },
            )
            print("嵌入模型加载成功！")
        except Exception as e:
            print(f"嵌入模型加载失败: {str(e)}")
            # 如果失败，使用备用方案
            self.use_backup_embeddings()
    
    def use_backup_embeddings(self):
        """使用备用嵌入模型"""
        try:
            print("尝试加载备用嵌入模型...")
            self.embeddings = HuggingFaceBgeEmbeddings(
                model_name="BAAI/bge-m3",
                model_kwargs={'device': self.device},
                encode_kwargs={
                    'normalize_embeddings': True,
                    'batch_size': 16
                },
            )
            print("备用嵌入模型加载成功！")
        except Exception as e:
            print(f"备用嵌入模型也加载失败: {str(e)}")
            raise Exception("无法加载任何嵌入模型")

    def generate_vector(self, text):
        """生成文本向量"""
        if not text or not isinstance(text, str):
            # 返回空向量或默认向量
            return [0.0] * 1024
        
        try:
            # 使用嵌入模型生成向量
            vector = self.embeddings.embed_query(text)
            return vector
        except Exception as e:
            print(f"生成向量失败: {str(e)}")
            return [0.0] * 1024

    def process_single_item(self, item):
        """处理单个数据项，生成向量"""
        # 生成描述向量
        description = item.get("description", "") or item.get("说明", "")
        item["desc_vector"] = self.generate_vector(description)
        
        # 确保所有字段都存在
        field_mapping = {
            "产品型号": "product_model",
            "产品编号": "product_number", 
            "品牌": "brand",
            "创建信息": "creation_info",
            "说明": "description",
            "源文件路径": "source_file",
            "价格(元)": "price_cny",
            "外壳材质": "housing_material",
            "安装方式": "install_method",
            "可调性": "adjustability",
            "长度(毫米)": "length_mm",
            "宽度(毫米)": "width_mm",
            "高度(毫米)": "height_mm",
            "光源种类": "light_source_type",
            "额定光源功率(瓦)": "rated_power_w",
            "总光通量(流明)": "total_lum_lm",
            "光效(流明/瓦)": "efficacy_lm_w",
            "色温(K)": "cct_k",
            "显色指数(RA)": "cri_ra",
            "光输出比(%)": "lor_pct",
            "SDIM值": "sdim",
            "统一眩光值(UGR)": "ugr",
            "系统功率(瓦)": "sys_power_w",
            "功率因数": "power_factor",
            "保护类别": "protection_class",
            "防护等级(IP)": "ip_rating",
            "使用寿命(小时)": "life_hours",
            "产品图片路径": "product_img_path",
            "配光曲线图片路径": "curve_img_path"
        }
        
        # 转换中文字段到英文字段
        processed_item = {}
        for zh_field, en_field in field_mapping.items():
            if zh_field in item:
                processed_item[en_field] = item[zh_field]
            elif en_field in item:
                processed_item[en_field] = item[en_field]
            else:
                # 设置默认值
                if en_field.endswith("_mm") or en_field.endswith("_w") or en_field.endswith("_lm") or en_field.endswith("_pct"):
                    processed_item[en_field] = 0.0
                elif en_field.endswith("_k") or en_field.endswith("_ra") or en_field.endswith("_hours"):
                    processed_item[en_field] = 0
                elif en_field == "price_cny":
                    processed_item[en_field] = 0.0
                else:
                    processed_item[en_field] = ""
        
        # 添加向量字段
        processed_item["desc_vector"] = item["desc_vector"]
        
        return processed_item

    def insert_batch_from_json(self, json_file_path, batch_size=100):
        """从JSON文件批量插入数据"""
        print(f"开始处理JSON文件: {json_file_path}")
        
        try:
            with open(json_file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except Exception as e:
            print(f"读取JSON文件失败: {str(e)}")
            return False
        
        if not isinstance(data, list):
            print("JSON文件内容应该是数组格式")
            return False
        
        print(f"找到 {len(data)} 条记录")
        
        # 分批处理
        successful_count = 0
        for i in range(0, len(data), batch_size):
            batch = data[i:i+batch_size]
            processed_batch = []
            
            print(f"处理第 {i//batch_size + 1} 批，共 {len(batch)} 条记录")
            
            for j, item in enumerate(batch):
                try:
                    processed_item = self.process_single_item(item)
                    processed_batch.append(processed_item)
                    print(f"  处理记录 {i+j+1}/{len(data)}")
                except Exception as e:
                    print(f"  处理记录 {i+j+1} 失败: {str(e)}")
            
            if processed_batch:
                try:
                    # 插入数据
                    insert_result = self.coll.insert(processed_batch)
                    self.coll.flush()
                    successful_count += len(processed_batch)
                    print(f"  成功插入 {len(processed_batch)} 条记录")
                except Exception as e:
                    print(f"  插入批处理失败: {str(e)}")
        
        print(f"处理完成，成功插入 {successful_count}/{len(data)} 条记录")
        return successful_count

    def insert_from_json_directory(self, directory_path, batch_size=100):
        """从目录中的所有JSON文件插入数据"""
        if not os.path.exists(directory_path):
            print(f"目录不存在: {directory_path}")
            return False
        
        total_successful = 0
        total_files = 0
        
        for filename in os.listdir(directory_path):
            if filename.endswith('.json'):
                json_path = os.path.join(directory_path, filename)
                successful = self.insert_batch_from_json(json_path, batch_size)
                if successful is not False:
                    total_successful += successful
                    total_files += 1
        
        print(f"处理完成，从 {total_files} 个文件中共插入 {total_successful} 条记录")
        return total_successful

# 使用示例
if __name__ == "__main__":
    # 初始化插入器
    inserter = DataInserter(device="cuda" if torch.cuda.is_available() else "cpu")
    
    # 插入单个JSON文件
    # inserter.insert_batch_from_json("path/to/your/data.json")
    
    # 插入目录中的所有JSON文件
    inserter.insert_from_json_directory("path/to/your/json/directory")