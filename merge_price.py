import json
import os
from pathlib import Path

def merge_price_info():
    base_path = Path(__file__).parent
    
    light_products_path = base_path / "light_products"
    products_export_path = base_path / "products_export"
    
    if not light_products_path.exists():
        print(f"❌ light_products 文件夹不存在: {light_products_path}")
        return
    
    if not products_export_path.exists():
        print(f"❌ products_export 文件夹不存在: {products_export_path}")
        return
    
    updated_count = 0
    no_price_count = 0
    not_found_count = 0
    
    print("="*50)
    print("开始合并价格信息...")
    print("="*50)
    
    for json_file in light_products_path.glob("*.json"):
        filename = json_file.stem
        
        products_export_file = products_export_path / filename / f"{filename}.json"
        
        if products_export_file.exists():
            try:
                with open(products_export_file, 'r', encoding='utf-8') as f:
                    export_data = json.load(f)
                
                basic_info = export_data.get("产品基础信息", {})
                price = basic_info.get("价格")
                
                if price is not None:
                    with open(json_file, 'r', encoding='utf-8') as f:
                        light_product = json.load(f)
                    
                    if "产品基础信息" not in light_product:
                        light_product["产品基础信息"] = {}
                    
                    light_product["产品基础信息"]["价格"] = price
                    
                    with open(json_file, 'w', encoding='utf-8') as f:
                        json.dump(light_product, f, ensure_ascii=False, indent=4)
                    
                    updated_count += 1
                    print(f"✅ 已更新: {filename} - 价格: ¥{price}")
                else:
                    no_price_count += 1
                    print(f"⚠️  无价格: {filename}")
            except Exception as e:
                print(f"❌ 处理文件失败 {filename}: {e}")
        else:
            not_found_count += 1
            print(f"❌ 未找到对应文件: {filename}")
    
    print("\n" + "="*50)
    print(f"处理完成!")
    print(f"✅ 成功更新: {updated_count} 个文件")
    print(f"⚠️  无价格信息: {no_price_count} 个文件")
    print(f"❌ 未找到对应文件: {not_found_count} 个文件")
    print("="*50)

if __name__ == "__main__":
    merge_price_info()
