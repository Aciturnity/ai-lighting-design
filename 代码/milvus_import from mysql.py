import mysql.connector
import pandas as pd
from pymilvus import connections, FieldSchema, CollectionSchema, DataType, Collection, utility
from langchain_community.embeddings import HuggingFaceBgeEmbeddings  # 更新导入路径
import torch
import warnings
warnings.filterwarnings('ignore')

class MilvusDataImporter:
    def __init__(self):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.embeddings = None
        self.init_embeddings()
    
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
        """使用备用嵌入方案"""
        print("使用备用嵌入方案...")
        try:
            from sentence_transformers import SentenceTransformer
            self.embeddings_model = SentenceTransformer('all-MiniLM-L6-v2')
            self.embedding_dim = 384
        except:
            # 最后的手段：使用随机向量
            self.embedding_dim = 768
            print("使用随机向量生成器")

    def generate_vectors(self, texts):
        """为文本生成向量"""
        if hasattr(self, 'embeddings') and self.embeddings:
            # 使用 HuggingFaceBgeEmbeddings
            print("使用 BGE 模型生成向量...")
            try:
                embeddings = self.embeddings.embed_documents(texts)
                return embeddings
            except Exception as e:
                print(f"BGE 模型生成向量失败: {e}")
                return self.generate_backup_vectors(texts)
        else:
            return self.generate_backup_vectors(texts)

    def generate_backup_vectors(self, texts):
        """备用向量生成方案"""
        if hasattr(self, 'embeddings_model'):
            # 使用 sentence-transformers
            print("使用备用模型生成向量...")
            embeddings = self.embeddings_model.encode(texts, convert_to_tensor=False)
            return embeddings.tolist()
        else:
            # 生成随机向量
            print("生成随机向量...")
            import numpy as np
            np.random.seed(42)
            return [np.random.rand(self.embedding_dim).tolist() for _ in range(len(texts))]

    def fetch_mysql_data(self):
        """从 MySQL 获取数据"""
        mysql_config = {
            'host': 'localhost',
            'user': 'root',
            'password': '123456',
            'database': 'lamp_products'
        }
        
        try:
            conn = mysql.connector.connect(**mysql_config)
            
            query = """
            SELECT 
                p.product_id, p.model, p.product_number, p.brand, p.creation_info, 
                p.description, p.source_file, p.price,
                pa.housing_material, pa.installation_method, pa.adjustability,
                pd.length_mm, pd.width_mm, pd.height_mm,
                oa.light_source_type, oa.rated_power_w, oa.total_luminous_flux_lm,
                oa.efficacy_lm_w, oa.color_temperature_k, oa.cri_ra, 
                oa.light_output_ratio, oa.sdim, oa.ugr,
                ea.system_power_w, ea.power_factor, ea.protection_class,
                pra.ip_rating, pra.lifespan_hours
            FROM products p
            LEFT JOIN physical_attributes pa ON p.product_id = pa.product_id
            LEFT JOIN product_dimensions pd ON pa.id = pd.physical_id
            LEFT JOIN optical_attributes oa ON p.product_id = oa.product_id
            LEFT JOIN electrical_attributes ea ON p.product_id = ea.product_id
            LEFT JOIN protection_attributes pra ON p.product_id = pra.product_id
            """
            
            df = pd.read_sql(query, conn)
            print(f"成功获取 {len(df)} 条数据")
            return df
            
        except Exception as e:
            print(f"数据库连接错误: {e}")
            return None
        finally:
            if 'conn' in locals():
                conn.close()

    def create_milvus_collection(self, embedding_dim=1024):
        """创建 Milvus 集合"""
        connections.connect("default", host="localhost", port="19530")
        
        # 检查集合是否存在，如果存在则删除
        if utility.has_collection("lighting_products"):
            utility.drop_collection("lighting_products")
        
        # 定义字段
        fields = [
            FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=True),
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
            
            FieldSchema(name="description_vector", dtype=DataType.FLOAT_VECTOR, dim=embedding_dim)
        ]
        
        schema = CollectionSchema(fields, "灯具产品数据库")
        collection = Collection("lighting_products", schema)
        return collection

    def insert_data_to_milvus(self, collection, data_df, description_vectors):
        """插入数据到 Milvus"""
        entities = [
            data_df['product_id'].fillna(0).astype(int).tolist(),
            data_df['model'].fillna('').astype(str).tolist(),
            data_df['product_number'].fillna('').astype(str).tolist(),
            data_df['brand'].fillna('').astype(str).tolist(),
            data_df['creation_info'].fillna('').astype(str).tolist(),
            data_df['description'].fillna('').astype(str).tolist(),
            data_df['source_file'].fillna('').astype(str).tolist(),
            data_df['price'].fillna(0).astype(float).tolist(),
            
            data_df['housing_material'].fillna('').astype(str).tolist(),
            data_df['installation_method'].fillna('').astype(str).tolist(),
            data_df['adjustability'].fillna('').astype(str).tolist(),
            
            data_df['length_mm'].fillna(0).astype(float).tolist(),
            data_df['width_mm'].fillna(0).astype(float).tolist(),
            data_df['height_mm'].fillna(0).astype(float).tolist(),
            
            data_df['light_source_type'].fillna('').astype(str).tolist(),
            data_df['rated_power_w'].fillna(0).astype(float).tolist(),
            data_df['total_luminous_flux_lm'].fillna(0).astype(float).tolist(),
            data_df['efficacy_lm_w'].fillna(0).astype(float).tolist(),
            data_df['color_temperature_k'].fillna(0).astype(int).tolist(),
            data_df['cri_ra'].fillna(0).astype(int).tolist(),
            data_df['light_output_ratio'].fillna(0).astype(float).tolist(),
            data_df['sdim'].fillna(0).astype(float).tolist(),
            data_df['ugr'].fillna(0).astype(float).tolist(),
            
            data_df['system_power_w'].fillna(0).astype(float).tolist(),
            data_df['power_factor'].fillna(0).astype(float).tolist(),
            data_df['protection_class'].fillna('').astype(str).tolist(),
            
            data_df['ip_rating'].fillna('').astype(str).tolist(),
            data_df['lifespan_hours'].fillna(0).astype(int).tolist(),
            
            description_vectors
        ]
        
        mr = collection.insert(entities)
        return mr

    def main(self):
        # 1. 从 MySQL 获取数据
        print("正在从 MySQL 获取数据...")
        data_df = self.fetch_mysql_data()
        
        if data_df is None or len(data_df) == 0:
            print("获取数据失败或数据为空")
            return
        
        print(f"获取到 {len(data_df)} 条数据")
        
        # 2. 生成文本向量
        print("正在生成文本向量...")
        descriptions = data_df['description'].fillna('').astype(str).tolist()
        
        # 测试前几条
        sample_descriptions = descriptions[:3]
        sample_vectors = self.generate_vectors(sample_descriptions)
        embedding_dim = len(sample_vectors[0]) if sample_vectors else 1024
        print(f"向量维度: {embedding_dim}")
        
        # 生成所有向量
        description_vectors = self.generate_vectors(descriptions)
        
        # 3. 创建 Milvus 集合
        print("正在创建 Milvus 集合...")
        collection = self.create_milvus_collection(embedding_dim)
        
        # 4. 插入数据
        print("正在插入数据到 Milvus...")
        mr = self.insert_data_to_milvus(collection, data_df, description_vectors)
        
        # 5. 创建索引
        print("正在创建索引...")
        index_params = {
            "index_type": "IVF_FLAT",
            "metric_type": "L2",
            "params": {"nlist": 128}
        }
        collection.create_index("description_vector", index_params)
        
        # 6. 加载集合到内存
        print("正在加载集合到内存...")
        collection.load()
        
        print(f"数据导入完成！插入了 {mr.insert_count} 条记录")
        
        # 7. 验证导入结果
        print("验证导入结果...")
        print(f"集合中的实体数量: {collection.num_entities}")
        
        # 执行一个简单的查询来验证
        result = collection.query(
            expr="product_id > 0", 
            output_fields=["product_id", "model"],
            limit=5
        )
        print("前5条记录:", result)

if __name__ == "__main__":
    importer = MilvusDataImporter()
    importer.main()