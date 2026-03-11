import os
import pandas as pd
from pymilvus import connections, utility, Collection, FieldSchema, CollectionSchema, DataType
from pymilvus import Index, IndexType
import re

class LightingProductManager:
    def __init__(self, image_base_path=r"D:\Backup\Desktop\code\灯具图片和配光曲线图"):
        self.image_base_path = image_base_path
        connections.connect("default", host="localhost", port="19530")
    
    def extract_product_key(self, source_file):
        """从source_file中提取产品唯一标识"""
        if pd.isna(source_file) or not source_file:
            return None
        
        try:
            # 从JSON文件路径中提取产品标识
            match = re.search(r'([^/\\]+)\.json$', source_file)
            if match:
                return match.group(1)
        except:
            pass
        return None
    
    def find_image_files(self, product_key):
        """根据产品标识查找对应的图片文件"""
        if not product_key:
            return None, None
        
        product_dir = os.path.join(self.image_base_path, product_key)
        if not os.path.exists(product_dir):
            return None, None
        
        product_image = None
        curve_image = None
        
        # 查找灯具图片和配光曲线图
        for file in os.listdir(product_dir):
            file_lower = file.lower()
            file_path = os.path.join(product_dir, file)
            
            if file_lower.endswith(('.jpg', '.jpeg', '.png', '.bmp', '.gif', '.webp')):
                if '配光曲线' in file or 'curve' in file_lower or 'distribution' in file_lower:
                    curve_image = file_path
                elif '灯具图片' in file or 'product' in file_lower or 'lighting' in file_lower:
                    product_image = file_path
                # 如果没有明确的标识，根据文件名模式判断
                elif product_key in file:
                    if '配光' in file or '曲线' in file or 'curve' in file_lower:
                        curve_image = file_path
                    else:
                        product_image = file_path
        
        return product_image, curve_image

    def get_all_entities(self, collection_name="lighting_products", batch_size=1000):
        """分批获取所有实体数据"""
        collection = Collection(collection_name)
        collection.load()
        
        all_results = []
        offset = 0
        
        # 定义需要查询的所有字段
        output_fields = [
            "id", "product_id", "model", "product_number", "brand", 
            "creation_info", "description", "source_file", "price",
            "housing_material", "installation_method", "adjustability",
            "length_mm", "width_mm", "height_mm", "light_source_type",
            "rated_power_w", "total_luminous_flux_lm", "efficacy_lm_w",
            "color_temperature_k", "cri_ra", "light_output_ratio", 
            "sdim", "ugr", "system_power_w", "power_factor", 
            "protection_class", "ip_rating", "lifespan_hours",
            "description_vector"
        ]
        
        while True:
            # 使用limit和offset分批查询
            results = collection.query(
                expr="id >= 0",  # 使用非空表达式
                offset=offset,
                limit=batch_size,
                output_fields=output_fields
            )
            
            if not results:
                break
                
            all_results.extend(results)
            offset += batch_size
            
            if len(results) < batch_size:
                break
        
        return all_results

    def create_index_for_collection(self, collection):
        """为集合创建索引"""
        print("正在为向量字段创建索引...")
        
        # 使用兼容的索引参数
        index_params = {
            "index_type": "IVF_FLAT",
            "metric_type": "L2", 
            "params": {"nlist": 1024}
        }
        
        # 为向量字段创建索引
        collection.create_index(
            field_name="description_vector",
            index_params=index_params
        )
        
        # 等待索引创建完成
        utility.wait_for_index_building_complete(collection.name)
        print("索引创建完成！")

    def create_new_collection_with_images(self, collection_name="lighting_products_with_images", embedding_dim=1024):
        """创建包含图片字段的新集合，并迁移所有数据"""
        # 检查新集合是否存在，如果存在则删除
        if utility.has_collection(collection_name):
            utility.drop_collection(collection_name)
        
        # 获取原始集合的所有数据
        print("正在从原始集合获取数据...")
        all_entities = self.get_all_entities()
        
        if not all_entities:
            print("原始集合中没有数据")
            return None
        
        print(f"获取到 {len(all_entities)} 条记录")
        
        # 创建包含图片字段的新schema
        fields = [
            FieldSchema(name="id", dtype=DataType.INT64, is_primary=True),
            FieldSchema(name="product_id", dtype=DataType.INT64),
            FieldSchema(name="model", dtype=DataType.VARCHAR, max_length=255),
            FieldSchema(name="product_number", dtype=DataType.VARCHAR, max_length=255),
            FieldSchema(name="brand", dtype=DataType.VARCHAR, max_length=255),
            FieldSchema(name="creation_info", dtype=DataType.VARCHAR, max_length=2000),
            FieldSchema(name="description", dtype=DataType.VARCHAR, max_length=2000),
            FieldSchema(name="source_file", dtype=DataType.VARCHAR, max_length=500),
            FieldSchema(name="price", dtype=DataType.DOUBLE),
            
            FieldSchema(name="housing_material", dtype=DataType.VARCHAR, max_length=255),
            FieldSchema(name="installation_method", dtype=DataType.VARCHAR, max_length=255),
            FieldSchema(name="adjustability", dtype=DataType.VARCHAR, max_length=255),
            
            FieldSchema(name="length_mm", dtype=DataType.DOUBLE),
            FieldSchema(name="width_mm", dtype=DataType.DOUBLE),
            FieldSchema(name="height_mm", dtype=DataType.DOUBLE),
            
            FieldSchema(name="light_source_type", dtype=DataType.VARCHAR, max_length=255),
            FieldSchema(name="rated_power_w", dtype=DataType.DOUBLE),
            FieldSchema(name="total_luminous_flux_lm", dtype=DataType.DOUBLE),
            FieldSchema(name="efficacy_lm_w", dtype=DataType.DOUBLE),
            FieldSchema(name="color_temperature_k", dtype=DataType.INT64),
            FieldSchema(name="cri_ra", dtype=DataType.INT64),
            FieldSchema(name="light_output_ratio", dtype=DataType.DOUBLE),
            FieldSchema(name="sdim", dtype=DataType.DOUBLE),
            FieldSchema(name="ugr", dtype=DataType.DOUBLE),
            
            FieldSchema(name="system_power_w", dtype=DataType.DOUBLE),
            FieldSchema(name="power_factor", dtype=DataType.DOUBLE),
            FieldSchema(name="protection_class", dtype=DataType.VARCHAR, max_length=50),
            
            FieldSchema(name="ip_rating", dtype=DataType.VARCHAR, max_length=50),
            FieldSchema(name="lifespan_hours", dtype=DataType.INT64),
            
            FieldSchema(name="product_image_path", dtype=DataType.VARCHAR, max_length=500),
            FieldSchema(name="curve_image_path", dtype=DataType.VARCHAR, max_length=500),
            
            FieldSchema(name="description_vector", dtype=DataType.FLOAT_VECTOR, dim=embedding_dim)
        ]
        
        new_schema = CollectionSchema(fields, "灯具产品数据库（包含图片路径）")
        new_collection = Collection(collection_name, new_schema)
        
        # 准备批量插入数据
        batch_size = 100
        total_entities = len(all_entities)
        
        print("开始迁移数据到新集合...")
        for i in range(0, total_entities, batch_size):
            batch_entities = all_entities[i:i + batch_size]
            migration_data = []
            
            for entity in batch_entities:
                source_file = entity.get('source_file', '')
                product_key = self.extract_product_key(source_file)
                product_image, curve_image = self.find_image_files(product_key)
                
                # 创建包含所有字段的新记录
                new_entity = {
                    'id': entity.get('id', 0),
                    'product_id': entity.get('product_id', 0),
                    'model': entity.get('model', ''),
                    'product_number': entity.get('product_number', ''),
                    'brand': entity.get('brand', ''),
                    'creation_info': entity.get('creation_info', ''),
                    'description': entity.get('description', ''),
                    'source_file': source_file,
                    'price': entity.get('price', 0.0),
                    
                    'housing_material': entity.get('housing_material', ''),
                    'installation_method': entity.get('installation_method', ''),
                    'adjustability': entity.get('adjustability', ''),
                    
                    'length_mm': entity.get('length_mm', 0.0),
                    'width_mm': entity.get('width_mm', 0.0),
                    'height_mm': entity.get('height_mm', 0.0),
                    
                    'light_source_type': entity.get('light_source_type', ''),
                    'rated_power_w': entity.get('rated_power_w', 0.0),
                    'total_luminous_flux_lm': entity.get('total_luminous_flux_lm', 0.0),
                    'efficacy_lm_w': entity.get('efficacy_lm_w', 0.0),
                    'color_temperature_k': entity.get('color_temperature_k', 0),
                    'cri_ra': entity.get('cri_ra', 0),
                    'light_output_ratio': entity.get('light_output_ratio', 0.0),
                    'sdim': entity.get('sdim', 0.0),
                    'ugr': entity.get('ugr', 0.0),
                    
                    'system_power_w': entity.get('system_power_w', 0.0),
                    'power_factor': entity.get('power_factor', 0.0),
                    'protection_class': entity.get('protection_class', ''),
                    
                    'ip_rating': entity.get('ip_rating', ''),
                    'lifespan_hours': entity.get('lifespan_hours', 0),
                    
                    'product_image_path': product_image or '',
                    'curve_image_path': curve_image or '',
                    
                    'description_vector': entity.get('description_vector', [])
                }
                migration_data.append(new_entity)
            
            # 插入批量数据
            if migration_data:
                new_collection.insert(migration_data)
                print(f"已迁移 {min(i + batch_size, total_entities)}/{total_entities} 条记录")
        
        print(f"成功迁移 {total_entities} 条记录到新集合 {collection_name}")
        
        # 刷新集合以确保数据已写入
        new_collection.flush()
        
        # 为向量字段创建索引
        self.create_index_for_collection(new_collection)
        
        # 加载集合到内存
        print("正在加载集合到内存...")
        new_collection.load()
        
        print("新集合创建并索引完成！")
        return new_collection

    def verify_image_links(self):
        """验证图片链接情况"""
        all_entities = self.get_all_entities()
        
        verification_results = []
        for entity in all_entities:
            source_file = entity.get('source_file', '')
            product_key = self.extract_product_key(source_file)
            product_image, curve_image = self.find_image_files(product_key)
            
            verification_results.append({
                'id': entity['id'],
                'source_file': source_file,
                'product_key': product_key,
                'product_image_found': product_image is not None,
                'curve_image_found': curve_image is not None,
                'product_image_path': product_image,
                'curve_image_path': curve_image
            })
        
        return pd.DataFrame(verification_results)

# 使用示例
if __name__ == "__main__":
    manager = LightingProductManager()
    
    # 方案1：验证图片链接情况
    print("验证图片链接情况...")
    verification_df = manager.verify_image_links()
    print("图片链接验证结果:")
    print(verification_df.head())
    print(f"\n总共验证了 {len(verification_df)} 条记录")
    print(f"找到灯具图片的记录: {len(verification_df[verification_df['product_image_found']])}")
    print(f"找到配光曲线图的记录: {len(verification_df[verification_df['curve_image_found']])}")
    
    # 方案3：创建包含图片字段的新集合并迁移所有数据
    print("\n创建新集合并迁移数据...")
    new_collection = manager.create_new_collection_with_images()
    print("新集合创建完成！")
    
    # 验证新集合
    if new_collection:
        print(f"新集合记录数量: {new_collection.num_entities}")
        print("新集合schema:")
        for field in new_collection.schema.fields:
            print(f"  {field.name}: {field.dtype}")
    
    print("\n操作完成！")