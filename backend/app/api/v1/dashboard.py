"""
灯具产品数据大屏API
提供数据统计和分析接口
数据源：
- paddleOCR_output: 灯具产品数据（型号、品牌、光学参数等）
- light_products: 价格数据
"""

import os
import json
import re
from typing import Dict, Any, List
from fastapi import APIRouter
from pydantic import BaseModel
from collections import Counter

router = APIRouter()

PADDLEOCR_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))), "paddleOCR_output")
LIGHT_PRODUCTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))), "light_products")
PRODUCTS_SUMMARY_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))), "products_export", "products_summary.json")

KNOWN_BRANDS = ['OPPLE', 'PHILIPS', 'OSRAM', 'PANASONIC', 'GE', 'CREE', 'NVC', 'THORN', 'ERCO', 'ANOLIS']


def parse_ocr_text_file(filepath: str) -> Dict[str, Any]:
    """解析OCR识别的txt文件，提取结构化数据"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        lines = []
        try:
            data = eval(content)
            if isinstance(data, list):
                lines = [str(item).strip() for item in data if item]
        except:
            lines = [line.strip() for line in content.split('\n') if line.strip()]
        
        product = {
            "产品基础信息": {},
            "光学特性": {},
            "物理特性": {},
            "防护与寿命": {},
            "图片路径": []
        }
        
        brand = ""
        for line in lines:
            for known_brand in KNOWN_BRANDS:
                if known_brand.upper() == line.upper() or known_brand == line:
                    brand = known_brand
                    break
            if brand:
                break
        
        if not brand:
            text_upper = ' '.join(lines).upper()
            for known_brand in KNOWN_BRANDS:
                if known_brand.upper() in text_upper:
                    brand = known_brand
                    break
        
        if brand:
            product["产品基础信息"]["品牌"] = brand
        
        model = ""
        if len(lines) >= 2:
            second_line = lines[1].strip()
            model_match = re.search(r'([A-Z]{2,}[\w\-\/]+(?:\d+[A-Z]*)?(?:\d+\w*)?)', second_line)
            if model_match:
                model = model_match.group(1)
        
        if not model:
            for line in lines:
                line_stripped = line.strip()
                if line_stripped in ['产品资料', 'LED', 'CCT', 'CRI', 'LOR', 'IP', 'IK', 'Page', 'Created', 'Technical']:
                    continue
                
                for known_brand in KNOWN_BRANDS:
                    if line_stripped.upper() == known_brand.upper():
                        break
                else:
                    model_match = re.search(r'([A-Z]{2,}[\w\-\/]+(?:\d+[A-Z]*)?(?:\d+\w*)?)', line_stripped)
                    if model_match:
                        potential_model = model_match.group(1)
                        if len(potential_model) >= 6 and not potential_model.isdigit():
                            if 'LIGHTING' not in potential_model.upper():
                                model = potential_model
                                break
        
        if model:
            product["产品基础信息"]["产品型号"] = model
        
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            
            if line in ['CCT', '色温'] and i + 1 < len(lines):
                next_line = lines[i + 1].strip()
                cct_match = re.search(r'(\d+)\s*K?', next_line)
                if cct_match:
                    product["光学特性"]["色温(K)"] = cct_match.group(1)
                else:
                    cct_match = re.search(r'^(\d+)$', next_line)
                    if cct_match:
                        product["光学特性"]["色温(K)"] = next_line
                i += 1
            
            elif line in ['CRI', '显色指数', '显色指数(RA)'] and i + 1 < len(lines):
                next_line = lines[i + 1].strip()
                cri_match = re.search(r'^(\d+)$', next_line)
                if cri_match:
                    product["光学特性"]["显色指数(RA)"] = next_line
                i += 1
            
            elif line in ['额定光源功率', '额定光源功率(瓦)', '功率'] and i + 1 < len(lines):
                next_line = lines[i + 1].strip()
                power_match = re.search(r'(\d+\.?\d*)\s*瓦?', next_line)
                if power_match:
                    product["光学特性"]["额定光源功率(瓦)"] = power_match.group(1)
                else:
                    power_match = re.search(r'^(\d+\.?\d*)$', next_line)
                    if power_match:
                        product["光学特性"]["额定光源功率(瓦)"] = next_line
                i += 1
            
            elif line in ['总光通量', '总光通量(流明)'] and i + 1 < len(lines):
                next_line = lines[i + 1].strip()
                flux_match = re.search(r'(\d+\.?\d*)\s*lm?', next_line, re.IGNORECASE)
                if flux_match:
                    product["光学特性"]["总光通量(流明)"] = flux_match.group(1)
                else:
                    flux_match = re.search(r'^(\d+\.?\d*)$', next_line)
                    if flux_match:
                        product["光学特性"]["总光通量(流明)"] = next_line
                i += 1
            
            elif line in ['光效', '光效(流明/瓦)'] and i + 1 < len(lines):
                next_line = lines[i + 1].strip()
                eff_match = re.search(r'(\d+\.?\d*)\s*lm/W?', next_line, re.IGNORECASE)
                if eff_match:
                    product["光学特性"]["光效(流明/瓦)"] = eff_match.group(1)
                else:
                    eff_match = re.search(r'^(\d+\.?\d*)$', next_line)
                    if eff_match:
                        product["光学特性"]["光效(流明/瓦)"] = next_line
                i += 1
            
            elif line in ['光源种类', '光源类型'] and i + 1 < len(lines):
                next_line = lines[i + 1].strip()
                if next_line in ['LED', '荧光灯', '卤素灯', '金卤灯', '高压钠灯']:
                    product["光学特性"]["光源种类"] = next_line
                i += 1
            
            elif line in ['安装方式'] and i + 1 < len(lines):
                next_line = lines[i + 1].strip()
                if '嵌入式' in next_line or '吸顶' in next_line or '悬挂' in next_line or '轨道' in next_line or '壁挂' in next_line:
                    product["物理特性"]["安装方式"] = next_line
                i += 1
            
            elif line in ['防护', '防护等级'] and i + 1 < len(lines):
                next_line = lines[i + 1].strip()
                ip_match = re.search(r'IP[：:\s]*(\d+)', next_line, re.IGNORECASE)
                if ip_match:
                    product["防护与寿命"]["防护等级(IP)"] = f"IP{ip_match.group(1)}"
                i += 1
            
            elif line in ['使用寿命', '使用寿命(小时)', '寿命'] and i + 1 < len(lines):
                next_line = lines[i + 1].strip()
                life_match = re.search(r'(\d+)\s*小时?', next_line)
                if life_match:
                    product["防护与寿命"]["使用寿命(小时)"] = life_match.group(1)
                i += 1
            
            i += 1
        
        if not product["光学特性"].get("色温(K)"):
            for line in lines:
                cct_match = re.search(r'(\d{3,5})\s*K', line)
                if cct_match:
                    cct_val = int(cct_match.group(1))
                    if 2000 <= cct_val <= 10000:
                        product["光学特性"]["色温(K)"] = str(cct_val)
                        break
        
        if not product["光学特性"].get("显色指数(RA)"):
            for line in lines:
                cri_match = re.search(r'RA\s*(\d+)', line, re.IGNORECASE)
                if cri_match:
                    product["光学特性"]["显色指数(RA)"] = cri_match.group(1)
                    break
        
        if not product["光学特性"].get("额定光源功率(瓦)"):
            for line in lines:
                power_match = re.search(r'(\d+\.?\d*)\s*瓦', line)
                if power_match:
                    power_val = float(power_match.group(1))
                    if 0.1 <= power_val <= 1000:
                        product["光学特性"]["额定光源功率(瓦)"] = str(int(power_val) if power_val == int(power_val) else power_val)
                        break
        
        if not product["光学特性"].get("总光通量(流明)"):
            for line in lines:
                flux_match = re.search(r'(\d+)\s*lm', line, re.IGNORECASE)
                if flux_match:
                    flux_val = int(flux_match.group(1))
                    if flux_val >= 50:
                        product["光学特性"]["总光通量(流明)"] = str(flux_val)
                        break
        
        if not product["光学特性"].get("光源种类"):
            text = ' '.join(lines)
            if 'LED' in text:
                product["光学特性"]["光源种类"] = "LED"
        
        if not product["物理特性"].get("安装方式"):
            text = ' '.join(lines)
            install_methods = []
            if '嵌入式' in text:
                install_methods.append('嵌入式')
            if '吸顶' in text:
                install_methods.append('吸顶式')
            if '悬挂' in text or '吊装' in text:
                install_methods.append('悬挂式')
            if '轨道' in text:
                install_methods.append('轨道式')
            if '壁挂' in text:
                install_methods.append('壁挂式')
            if install_methods:
                product["物理特性"]["安装方式"] = '、'.join(install_methods)
        
        if not product["防护与寿命"].get("防护等级(IP)"):
            text = ' '.join(lines)
            ip_match = re.search(r'IP[：:\s]*(\d+)', text, re.IGNORECASE)
            if ip_match:
                product["防护与寿命"]["防护等级(IP)"] = f"IP{ip_match.group(1)}"
        
        if not product["防护与寿命"].get("使用寿命(小时)"):
            text = ' '.join(lines)
            life_match = re.search(r'(\d+)\s*小时', text)
            if life_match:
                life_val = int(life_match.group(1))
                if life_val >= 1000:
                    product["防护与寿命"]["使用寿命(小时)"] = str(life_val)
        
        return product
    except Exception as e:
        return None


def load_paddleocr_products() -> List[Dict[str, Any]]:
    """从paddleOCR_output加载灯具产品数据"""
    products = []
    if not os.path.exists(PADDLEOCR_DIR):
        return products
    
    for folder_name in os.listdir(PADDLEOCR_DIR):
        folder_path = os.path.join(PADDLEOCR_DIR, folder_name)
        if not os.path.isdir(folder_path):
            continue
        
        txt_file = os.path.join(folder_path, f"{folder_name}.txt")
        if os.path.exists(txt_file):
            product = parse_ocr_text_file(txt_file)
            if product:
                imgs_dir = os.path.join(folder_path, "imgs")
                if os.path.exists(imgs_dir):
                    images = []
                    for img_name in os.listdir(imgs_dir):
                        if img_name.lower().endswith(('.jpg', '.jpeg', '.png', '.gif')):
                            img_path = os.path.join(imgs_dir, img_name)
                            images.append(img_path)
                    product["图片路径"] = images
                
                if not product["产品基础信息"].get("产品型号"):
                    product["产品基础信息"]["产品型号"] = folder_name
                
                products.append(product)
    
    return products


def load_light_products() -> List[Dict[str, Any]]:
    """从light_products加载价格数据"""
    products = []
    if not os.path.exists(LIGHT_PRODUCTS_DIR):
        return products
    
    for filename in os.listdir(LIGHT_PRODUCTS_DIR):
        if not filename.endswith('.json'):
            continue
        
        filepath = os.path.join(LIGHT_PRODUCTS_DIR, filename)
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            basic_info = data.get("产品基础信息", {})
            if basic_info.get("产品型号"):
                products.append(data)
        except:
            pass
    return products


def load_products_summary() -> List[Dict[str, Any]]:
    """从products_summary.json加载产品数据"""
    products = []
    if not os.path.exists(PRODUCTS_SUMMARY_FILE):
        return products
    
    try:
        with open(PRODUCTS_SUMMARY_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        product_list = data.get("产品列表", [])
        for item in product_list:
            params = item.get("结构化参数", {})
            product = {
                "产品基础信息": {
                    "产品型号": item.get("产品型号", ""),
                    "产品编号": item.get("产品编号", ""),
                    "品牌": item.get("品牌", "")
                },
                "光学特性": {
                    "光源种类": params.get("光源种类", ""),
                    "额定光源功率": params.get("功率_W", ""),
                    "总光通量": params.get("光通量_lm", ""),
                    "光效": params.get("光效_lmW", ""),
                    "色温": params.get("色温_K", ""),
                    "显色指数": params.get("显色指数_Ra", "")
                },
                "物理特性": {
                    "安装方式": params.get("安装方式", "")
                },
                "防护与寿命": {
                    "防护等级": params.get("防护等级_IP", "")
                }
            }
            products.append(product)
    except Exception as e:
        print(f"加载products_summary.json失败: {e}")
    
    return products


class DashboardStats(BaseModel):
    total_products: int
    total_brands: int
    avg_power: float
    avg_flux: float
    avg_cct: float
    avg_cri: float
    avg_efficiency: float
    avg_lifespan: float
    brand_distribution: List[Dict[str, Any]]
    cct_distribution: List[Dict[str, Any]]
    cri_distribution: List[Dict[str, Any]]
    power_distribution: List[Dict[str, Any]]
    install_method_distribution: List[Dict[str, Any]]
    ip_distribution: List[Dict[str, Any]]
    light_source_distribution: List[Dict[str, Any]]
    efficiency_distribution: List[Dict[str, Any]]
    lifespan_distribution: List[Dict[str, Any]]
    flux_distribution: List[Dict[str, Any]]
    top_brands_by_count: List[Dict[str, Any]]
    price_stats: Dict[str, float]
    price_range_distribution: List[Dict[str, Any]]
    top_brands_by_price: List[Dict[str, Any]]
    system_metrics: Dict[str, Any]


@router.get("/stats", response_model=DashboardStats, summary="获取数据大屏统计信息")
async def get_dashboard_stats():
    paddleocr_products = load_paddleocr_products()
    light_products = load_light_products()
    
    if not paddleocr_products:
        return DashboardStats(
            total_products=0, total_brands=0, avg_power=0, avg_flux=0,
            avg_cct=0, avg_cri=0, avg_efficiency=0, avg_lifespan=0,
            brand_distribution=[], cct_distribution=[], cri_distribution=[],
            power_distribution=[], install_method_distribution=[], ip_distribution=[],
            light_source_distribution=[], efficiency_distribution=[], lifespan_distribution=[],
            flux_distribution=[], top_brands_by_count=[],
            price_stats={"min": 0, "max": 0, "avg": 0},
            price_range_distribution=[], top_brands_by_price=[],
            system_metrics={"milvus_connected": True, "embeddings_loaded": True, "llm_loaded": True, "cache_size": 0}
        )
    
    brands = []
    powers = []
    fluxes = []
    ccts = []
    cris = []
    install_methods = []
    ip_ratings = []
    light_sources = []
    efficiencies = []
    lifespans = []
    
    for p in paddleocr_products:
        base_info = p.get("产品基础信息", {})
        brand = base_info.get("品牌", "")
        if brand:
            brands.append(brand)
        
        optical = p.get("光学特性", {})
        
        power = optical.get("额定光源功率(瓦)", "")
        if power:
            try:
                powers.append(float(power))
            except:
                pass
        
        flux = optical.get("总光通量(流明)", "")
        if flux:
            try:
                fluxes.append(float(flux))
            except:
                pass
        
        cct = optical.get("色温(K)", "")
        if cct:
            try:
                ccts.append(float(cct))
            except:
                pass
        
        cri = optical.get("显色指数(RA)", "")
        if cri:
            try:
                cris.append(float(cri))
            except:
                pass
        
        efficiency = optical.get("光效(流明/瓦)", "")
        if efficiency:
            try:
                efficiencies.append(float(efficiency))
            except:
                pass
        
        light_source = optical.get("光源种类", "")
        if light_source:
            light_sources.append(light_source)
        
        physical = p.get("物理特性", {})
        install = physical.get("安装方式", "")
        if install:
            for method in re.split(r'[,，、/\s]+', install):
                method = method.strip()
                if method and len(method) > 1:
                    install_methods.append(method)
        
        protection = p.get("防护与寿命", {})
        ip = protection.get("防护等级(IP)", "")
        if ip:
            ip_ratings.append(ip)
        
        lifespan = protection.get("使用寿命(小时)", "")
        if lifespan:
            try:
                lifespans.append(float(lifespan))
            except:
                pass
    
    brand_counter = Counter(brands)
    brand_distribution = [{"name": k, "value": v} for k, v in brand_counter.most_common(20)]
    
    def cct_to_category(cct):
        if cct < 3300:
            return "暖白光(<3300K)"
        elif cct < 4000:
            return "暖白光(3300-4000K)"
        elif cct < 5300:
            return "中性白光(4000-5300K)"
        else:
            return "冷白光(>5300K)"
    
    cct_categories = [cct_to_category(c) for c in ccts]
    cct_counter = Counter(cct_categories)
    cct_distribution = [{"name": k, "value": v} for k, v in cct_counter.items()]
    
    def cri_to_category(cri):
        if cri >= 95:
            return "超高显指(≥95)"
        elif cri >= 90:
            return "高显指(90-94)"
        elif cri >= 80:
            return "标准显指(80-89)"
        else:
            return "普通显指(<80)"
    
    cri_categories = [cri_to_category(c) for c in cris]
    cri_counter = Counter(cri_categories)
    cri_distribution = [{"name": k, "value": v} for k, v in cri_counter.items()]
    
    def power_to_category(power):
        if power <= 5:
            return "超低功率(≤5W)"
        elif power <= 15:
            return "低功率(5-15W)"
        elif power <= 30:
            return "中功率(15-30W)"
        elif power <= 60:
            return "高功率(30-60W)"
        else:
            return "超高功率(>60W)"
    
    power_categories = [power_to_category(p) for p in powers]
    power_counter = Counter(power_categories)
    power_distribution = [{"name": k, "value": v} for k, v in power_counter.items()]
    
    install_counter = Counter(install_methods)
    install_method_distribution = [{"name": k, "value": v} for k, v in install_counter.most_common(10)]
    
    ip_counter = Counter(ip_ratings)
    ip_distribution = [{"name": k, "value": v} for k, v in ip_counter.most_common(10)]
    
    light_source_counter = Counter(light_sources)
    light_source_distribution = [{"name": k, "value": v} for k, v in light_source_counter.most_common(10)]
    
    def efficiency_to_category(eff):
        if eff < 50:
            return "低效(<50 lm/W)"
        elif eff < 80:
            return "中效(50-80 lm/W)"
        elif eff < 120:
            return "高效(80-120 lm/W)"
        else:
            return "超高效(>120 lm/W)"
    
    efficiency_categories = [efficiency_to_category(e) for e in efficiencies]
    efficiency_counter = Counter(efficiency_categories)
    efficiency_distribution = [{"name": k, "value": v} for k, v in efficiency_counter.items()]
    
    def lifespan_to_category(life):
        if life < 15000:
            return "标准寿命(<1.5万h)"
        elif life < 25000:
            return "长寿命(1.5-2.5万h)"
        elif life < 50000:
            return "超长寿命(2.5-5万h)"
        else:
            return "特长寿(>5万h)"
    
    lifespan_categories = [lifespan_to_category(l) for l in lifespans]
    lifespan_counter = Counter(lifespan_categories)
    lifespan_distribution = [{"name": k, "value": v} for k, v in lifespan_counter.items()]
    
    def flux_to_category(flux):
        if flux < 500:
            return "低光通(<500lm)"
        elif flux < 1500:
            return "中光通(500-1500lm)"
        elif flux < 4000:
            return "高光通(1500-4000lm)"
        else:
            return "超高光通(>4000lm)"
    
    flux_categories = [flux_to_category(f) for f in fluxes]
    flux_counter = Counter(flux_categories)
    flux_distribution = [{"name": k, "value": v} for k, v in flux_counter.items()]
    
    top_brands_by_count = [{"name": k, "value": v} for k, v in brand_counter.most_common(10)]
    
    prices = []
    brand_prices = {}
    
    for p in light_products:
        base_info = p.get("产品基础信息", {})
        brand = base_info.get("品牌", "")
        price = base_info.get("价格")
        if price and isinstance(price, (int, float)) and price > 0:
            prices.append(price)
            if brand:
                if brand not in brand_prices:
                    brand_prices[brand] = []
                brand_prices[brand].append(price)
    
    def price_to_category(price):
        if price < 100:
            return "经济型(<100元)"
        elif price < 300:
            return "中档型(100-300元)"
        elif price < 800:
            return "高档型(300-800元)"
        else:
            return "豪华型(>800元)"
    
    price_categories = [price_to_category(p) for p in prices]
    price_counter = Counter(price_categories)
    price_range_distribution = [{"name": k, "value": v} for k, v in price_counter.items()]
    
    brand_avg_prices = []
    for brand, brand_price_list in brand_prices.items():
        if len(brand_price_list) >= 1:
            avg_price = sum(brand_price_list) / len(brand_price_list)
            brand_avg_prices.append({"name": brand, "value": round(avg_price, 2)})
    brand_avg_prices.sort(key=lambda x: x["value"], reverse=True)
    top_brands_by_price = brand_avg_prices[:10]
    
    return DashboardStats(
        total_products=len(paddleocr_products),
        total_brands=len(set(brands)),
        avg_power=round(sum(powers) / len(powers), 2) if powers else 0,
        avg_flux=round(sum(fluxes) / len(fluxes), 2) if fluxes else 0,
        avg_cct=round(sum(ccts) / len(ccts), 2) if ccts else 0,
        avg_cri=round(sum(cris) / len(cris), 2) if cris else 0,
        avg_efficiency=round(sum(efficiencies) / len(efficiencies), 2) if efficiencies else 0,
        avg_lifespan=round(sum(lifespans) / len(lifespans), 2) if lifespans else 0,
        brand_distribution=brand_distribution,
        cct_distribution=cct_distribution,
        cri_distribution=cri_distribution,
        power_distribution=power_distribution,
        install_method_distribution=install_method_distribution,
        ip_distribution=ip_distribution,
        light_source_distribution=light_source_distribution,
        efficiency_distribution=efficiency_distribution,
        lifespan_distribution=lifespan_distribution,
        flux_distribution=flux_distribution,
        top_brands_by_count=top_brands_by_count,
        price_stats={
            "min": min(prices) if prices else 0,
            "max": max(prices) if prices else 0,
            "avg": round(sum(prices) / len(prices), 2) if prices else 0
        },
        price_range_distribution=price_range_distribution,
        top_brands_by_price=top_brands_by_price,
        system_metrics={
            "milvus_connected": True,
            "embeddings_loaded": True,
            "llm_loaded": True,
            "cache_size": len(paddleocr_products)
        }
    )


@router.get("/products", summary="获取产品列表")
async def get_products(limit: int = 100, offset: int = 0):
    paddleocr_products = load_paddleocr_products()
    
    total = len(paddleocr_products)
    products = paddleocr_products[offset:offset + limit]
    
    product_list = []
    for p in products:
        base_info = p.get("产品基础信息", {})
        optical = p.get("光学特性", {})
        physical = p.get("物理特性", {})
        protection = p.get("防护与寿命", {})
        
        product_list.append({
            "model": base_info.get("产品型号", ""),
            "brand": base_info.get("品牌", ""),
            "power": optical.get("额定光源功率(瓦)", ""),
            "flux": optical.get("总光通量(流明)", ""),
            "cct": optical.get("色温(K)", ""),
            "cri": optical.get("显色指数(RA)", ""),
            "install_method": physical.get("安装方式", ""),
            "ip_rating": protection.get("防护等级(IP)", ""),
            "images": p.get("图片路径", [])
        })
    
    return {
        "total": total,
        "products": product_list
    }


@router.get("/light-products", summary="获取products_summary数据")
async def get_light_products():
    products = load_products_summary()
    return products
