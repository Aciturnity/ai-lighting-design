# -*- coding: utf-8 -*-
"""
Milvus 英文字段迁移 + 中文映射表
本地 Milvus：localhost 19530
"""
from pymilvus import connections, Collection, FieldSchema, CollectionSchema, DataType, utility

# ---------- 0. 连接 ----------
connections.connect("default", host="localhost", port="19530")

# ---------- 1. 中文映射表 ----------
FIELD_ZH = {
    "product_model": "产品型号",
    "product_number": "产品编号",
    "brand": "品牌",
    "creation_info": "创建信息",
    "description": "说明",
    "source_file": "源文件路径",
    "price_cny": "价格(元)",

    "housing_material": "外壳材质",
    "install_method": "安装方式",
    "adjustability": "可调性",
    "length_mm": "长度(毫米)",
    "width_mm": "宽度(毫米)",
    "height_mm": "高度(毫米)",

    "light_source_type": "光源种类",
    "rated_power_w": "额定光源功率(瓦)",
    "total_lum_lm": "总光通量(流明)",
    "efficacy_lm_w": "光效(流明/瓦)",
    "cct_k": "色温(K)",
    "cri_ra": "显色指数(RA)",
    "lor_pct": "光输出比(%)",
    "sdim": "SDIM值",
    "ugr": "统一眩光值(UGR)",

    "sys_power_w": "系统功率(瓦)",
    "power_factor": "功率因数",
    "protection_class": "保护类别",

    "ip_rating": "防护等级(IP)",
    "life_hours": "使用寿命(小时)",

    "product_img_path": "产品图片路径",
    "curve_img_path": "配光曲线图片路径",
    "desc_vector": "说明向量"
}
# 反向查询：中文 → 英文
ZH_FIELD = {v: k for k, v in FIELD_ZH.items()}

# ---------- 2. 工具函数 ----------
def print_zh(fields=None):
    """打印英文-中文对照表"""
    if fields is None:
        fields = FIELD_ZH.keys()
    for en in fields:
        print(f"{en:<20} → {FIELD_ZH[en]}")

def export_zh_json(path="field_map.json"):
    import json
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(FIELD_ZH, f, ensure_ascii=False, indent=2)
    print("已导出中文映射表：", path)

# ---------- 3. 迁移类 ----------
class EnToZhMigrator:
    def __init__(self, old="lighting_products_with_images", new="lighting_products_enzh"):
        self.old_coll = old
        self.new_coll = new

    # ---- 3.1 读旧库 ----
    def read_old(self, batch_size=1000):
        coll = Collection(self.old_coll)
        coll.load()
        out_fields = [
            "id", "product_id", "model", "product_number", "brand",
            "creation_info", "description", "source_file", "price",
            "housing_material", "installation_method", "adjustability",
            "length_mm", "width_mm", "height_mm", "light_source_type",
            "rated_power_w", "total_luminous_flux_lm", "efficacy_lm_w",
            "color_temperature_k", "cri_ra", "light_output_ratio",
            "sdim", "ugr", "system_power_w", "power_factor",
            "protection_class", "ip_rating", "lifespan_hours",
            "product_image_path", "curve_image_path", "description_vector"
        ]
        all_data = []
        offset = 0
        while True:
            batch = coll.query(expr="", offset=offset, limit=batch_size, output_fields=out_fields)
            if not batch:
                break
            all_data.extend(batch)
            offset += batch_size
        coll.release()
        return all_data

    # ---- 3.2 建英文字段新库 ----
    def create_en_collection(self, dim=1024):
        if utility.has_collection(self.new_coll):
            utility.drop_collection(self.new_coll)

        fields = [
            FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=True),
            FieldSchema(name="product_model", dtype=DataType.VARCHAR, max_length=255),
            FieldSchema(name="product_number", dtype=DataType.VARCHAR, max_length=255),
            FieldSchema(name="brand", dtype=DataType.VARCHAR, max_length=255),
            FieldSchema(name="creation_info", dtype=DataType.VARCHAR, max_length=2000),
            FieldSchema(name="description", dtype=DataType.VARCHAR, max_length=2000),
            FieldSchema(name="source_file", dtype=DataType.VARCHAR, max_length=500),
            FieldSchema(name="price_cny", dtype=DataType.DOUBLE),

            FieldSchema(name="housing_material", dtype=DataType.VARCHAR, max_length=255),
            FieldSchema(name="install_method", dtype=DataType.VARCHAR, max_length=255),
            FieldSchema(name="adjustability", dtype=DataType.VARCHAR, max_length=255),
            FieldSchema(name="length_mm", dtype=DataType.DOUBLE),
            FieldSchema(name="width_mm", dtype=DataType.DOUBLE),
            FieldSchema(name="height_mm", dtype=DataType.DOUBLE),

            FieldSchema(name="light_source_type", dtype=DataType.VARCHAR, max_length=255),
            FieldSchema(name="rated_power_w", dtype=DataType.DOUBLE),
            FieldSchema(name="total_lum_lm", dtype=DataType.DOUBLE),
            FieldSchema(name="efficacy_lm_w", dtype=DataType.DOUBLE),
            FieldSchema(name="cct_k", dtype=DataType.INT64),
            FieldSchema(name="cri_ra", dtype=DataType.INT64),
            FieldSchema(name="lor_pct", dtype=DataType.DOUBLE),
            FieldSchema(name="sdim", dtype=DataType.DOUBLE),
            FieldSchema(name="ugr", dtype=DataType.DOUBLE),

            FieldSchema(name="sys_power_w", dtype=DataType.DOUBLE),
            FieldSchema(name="power_factor", dtype=DataType.DOUBLE),
            FieldSchema(name="protection_class", dtype=DataType.VARCHAR, max_length=50),

            FieldSchema(name="ip_rating", dtype=DataType.VARCHAR, max_length=50),
            FieldSchema(name="life_hours", dtype=DataType.INT64),

            FieldSchema(name="product_img_path", dtype=DataType.VARCHAR, max_length=500),
            FieldSchema(name="curve_img_path", dtype=DataType.VARCHAR, max_length=500),

            FieldSchema(name="desc_vector", dtype=DataType.FLOAT_VECTOR, dim=dim)
        ]
        schema = CollectionSchema(fields, "灯具产品库（英文字段+中文映射）")
        return Collection(self.new_coll, schema)

    # ---- 3.3 字段重映射（旧英文字段 → 新英文字段，可微调） ----
    @staticmethod
    def remap(old: dict):
        # 如字段名完全一致，可直接返回 old；此处示例保留微调空间
        return {
            "product_model": old["model"],
            "product_number": old["product_number"],
            "brand": old["brand"],
            "creation_info": old["creation_info"],
            "description": old["description"],
            "source_file": old["source_file"],
            "price_cny": old["price"],

            "housing_material": old["housing_material"],
            "install_method": old["installation_method"],
            "adjustability": old["adjustability"],
            "length_mm": old["length_mm"],
            "width_mm": old["width_mm"],
            "height_mm": old["height_mm"],

            "light_source_type": old["light_source_type"],
            "rated_power_w": old["rated_power_w"],
            "total_lum_lm": old["total_luminous_flux_lm"],
            "efficacy_lm_w": old["efficacy_lm_w"],
            "cct_k": old["color_temperature_k"],
            "cri_ra": old["cri_ra"],
            "lor_pct": old["light_output_ratio"],
            "sdim": old["sdim"],
            "ugr": old["ugr"],

            "sys_power_w": old["system_power_w"],
            "power_factor": old["power_factor"],
            "protection_class": old["protection_class"],

            "ip_rating": old["ip_rating"],
            "life_hours": old["lifespan_hours"],

            "product_img_path": old.get("product_image_path", ""),
            "curve_img_path": old.get("curve_image_path", ""),
            "desc_vector": old["description_vector"]
        }

    # ---- 3.4 迁移主流程 ----
    def migrate(self, batch_size=1000, index_nlist=1024):
        print("① 读取旧集合...")
        old_data = self.read_old(batch_size)
        print(f"共 {len(old_data)} 条记录")

        print("② 创建英文字段新集合...")
        new_coll = self.create_en_collection()

        print("③ 批量写入...")
        for i in range(0, len(old_data), batch_size):
            batch = [self.remap(d) for d in old_data[i:i + batch_size]]
            new_coll.insert(batch)
            print(f"已写入 {min(i + batch_size, len(old_data))}/{len(old_data)}")
        new_coll.flush()

        print("④ 创建向量索引...")
        idx_param = {"index_type": "IVF_FLAT", "metric_type": "L2", "params": {"nlist": index_nlist}}
        new_coll.create_index("desc_vector", idx_param)
        utility.wait_for_index_building_complete(self.new_coll)

        new_coll.load()
        print(f"⑤ 完成！新集合《{self.new_coll}》已加载，记录数：{new_coll.num_entities}")
        return new_coll


# ---------- 4. 一键执行 ----------
if __name__ == "__main__":
    migrator = EnToZhMigrator(old="lighting_products_with_images", new="lighting_products_enzh")
    coll = migrator.migrate()

    # # 演示：打印映射表 + 导出文件
    # print("\n英文→中文对照表：")
    # print_zh()
    # export_zh_json()          # 生成 field_map.json

    # 演示：中文过滤表达式
    expr = "rated_power_w >= 30 and cct_k <= 4000"
    print(f"\n过滤示例：{expr}")
    res = coll.query(expr=expr, output_fields=["product_model", "price_cny"], limit=2)
    for r in res:
        print({FIELD_ZH.get(k, k): v for k, v in r.items()})