import datetime
import mysql.connector
import json
import os
from decimal import Decimal
import re

class MySQLImporter:
    def __init__(self, host='localhost', user='root', password='', database='lamp_products'):
        self.host = host
        self.user = user
        self.password = password
        self.database = database
        self.connection = None
        self.cursor = None
    
    def connect(self):
        """连接到MySQL数据库"""
        try:
            self.connection = mysql.connector.connect(
                host=self.host,
                user=self.user,
                password=self.password,
                database=self.database,
                charset='utf8mb4',
                collation='utf8mb4_unicode_ci'
            )
            self.cursor = self.connection.cursor()
            print("成功连接到MySQL数据库")
            return True
        except Exception as e:
            print(f"连接MySQL数据库失败: {str(e)}")
            return False
    
    def close(self):
        """关闭数据库连接"""
        if self.cursor:
            self.cursor.close()
        if self.connection:
            self.connection.close()
        print("数据库连接已关闭")
    
    def clean_numeric_value(self, value, default=None):
        """
        清理数值数据，处理空字符串、非数字值等
        """
        if value is None:
            return default
        
        # 如果是数字类型，直接返回
        if isinstance(value, (int, float, Decimal)):
            return float(value)
        
        # 如果是字符串，进行处理
        if isinstance(value, str):
            # 去除前后空格
            value = value.strip()
            
            # 处理空字符串
            if value == '':
                return default
            
            # 处理包含非数字字符的情况（如"59-than"）
            # 尝试提取数字部分
            numeric_match = re.search(r'[-+]?\d*\.?\d+', value)
            if numeric_match:
                try:
                    return float(numeric_match.group())
                except:
                    return default
            
            # 如果无法提取数字，返回默认值
            return default
        
        # 其他类型尝试转换
        try:
            return float(value)
        except:
            return default
    
    def clean_string_value(self, value, max_length=None):
        """
        清理字符串数据
        """
        if value is None:
            return None
        
        if isinstance(value, str):
            value = value.strip()
            if value == '':
                return None
            
            # 截断超长字符串
            if max_length and len(value) > max_length:
                return value[:max_length]
            
            return value
        
        return str(value)
    
    def import_json_to_mysql(self, json_base_dir):
        """从JSON文件导入数据到MySQL（带数据清洗）"""
        if not self.connection:
            print("请先连接到数据库")
            return False
        
        imported_count = 0
        error_count = 0
        error_details = []
        
        # 获取所有产品文件夹
        product_folders = [f for f in os.listdir(json_base_dir) 
                          if os.path.isdir(os.path.join(json_base_dir, f))]
        
        print(f"找到 {len(product_folders)} 个产品文件夹")
        
        for folder_name in product_folders:
            folder_path = os.path.join(json_base_dir, folder_name)
            
            # 查找JSON文件
            json_files = [f for f in os.listdir(folder_path) if f.endswith('.json')]
            
            for json_file in json_files:
                json_path = os.path.join(folder_path, json_file)
                
                try:
                    # 读取JSON文件
                    with open(json_path, 'r', encoding='utf-8') as f:
                        product_data = json.load(f)
                    
                    # 提取基础信息
                    base_info = product_data.get('产品基础信息', {})
                    
                    # 插入products表
                    self.cursor.execute("""
                        INSERT INTO products 
                        (model, product_number, brand, creation_info, description, source_file, price)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """, (
                        self.clean_string_value(base_info.get('产品型号'), 255),
                        self.clean_string_value(base_info.get('产品编号'), 255),
                        self.clean_string_value(base_info.get('品牌'), 255),
                        self.clean_string_value(base_info.get('创建信息')),
                        self.clean_string_value(base_info.get('说明')),
                        self.clean_string_value(base_info.get('源文件路径'), 500),
                        self.clean_numeric_value(base_info.get('价格'), 0.0)
                    ))
                    
                    # 获取刚插入的product_id
                    product_id = self.cursor.lastrowid
                    
                    # 插入物理特性
                    physical_info = product_data.get('物理特性', {})
                    if physical_info:
                        self.cursor.execute("""
                            INSERT INTO physical_attributes 
                            (product_id, housing_material, installation_method, adjustability)
                            VALUES (%s, %s, %s, %s)
                        """, (
                            product_id,
                            self.clean_string_value(physical_info.get('外壳材质'), 255),
                            self.clean_string_value(physical_info.get('安装方式'), 255),
                            self.clean_string_value(physical_info.get('可调性'), 255)
                        ))
                        
                        physical_id = self.cursor.lastrowid
                        
                        # 插入尺寸信息
                        dimensions = physical_info.get('形状与尺寸(毫米)', {})
                        if dimensions:
                            self.cursor.execute("""
                                INSERT INTO product_dimensions 
                                (physical_id, length_mm, width_mm, height_mm)
                                VALUES (%s, %s, %s, %s)
                            """, (
                                physical_id,
                                self.clean_numeric_value(dimensions.get('长度')),
                                self.clean_numeric_value(dimensions.get('宽度')),
                                self.clean_numeric_value(dimensions.get('高度'))
                            ))
                    
                    # 插入光学特性
                    optical_info = product_data.get('光学特性', {})
                    if optical_info:
                        self.cursor.execute("""
                            INSERT INTO optical_attributes 
                            (product_id, light_source_type, rated_power_w, total_luminous_flux_lm, 
                             efficacy_lm_w, color_temperature_k, cri_ra, light_output_ratio, sdim, ugr)
                            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """, (
                            product_id,
                            self.clean_string_value(optical_info.get('光源种类'), 255),
                            self.clean_numeric_value(optical_info.get('额定光源功率(瓦)')),
                            self.clean_numeric_value(optical_info.get('总光通量(流明)')),
                            self.clean_numeric_value(optical_info.get('光效(流明/瓦)')),
                            self.clean_numeric_value(optical_info.get('色温(K)')),
                            self.clean_numeric_value(optical_info.get('显色指数(RA)')),
                            self.clean_numeric_value(optical_info.get('光输出比(%)')),
                            self.clean_numeric_value(optical_info.get('SDIM值')),
                            self.clean_numeric_value(optical_info.get('统一眩光值(UGR)'))
                        ))
                    
                    # 插入电气特性
                    electrical_info = product_data.get('电气特性', {})
                    if electrical_info:
                        self.cursor.execute("""
                            INSERT INTO electrical_attributes 
                            (product_id, system_power_w, power_factor, protection_class)
                            VALUES (%s, %s, %s, %s)
                        """, (
                            product_id,
                            self.clean_numeric_value(electrical_info.get('系统功率(瓦)')),
                            self.clean_numeric_value(electrical_info.get('功率因数')),
                            self.clean_string_value(electrical_info.get('保护类别'), 50)
                        ))
                    
                    # 插入防护特性
                    protection_info = product_data.get('防护与寿命', {})
                    if protection_info:
                        self.cursor.execute("""
                            INSERT INTO protection_attributes 
                            (product_id, ip_rating, lifespan_hours)
                            VALUES (%s, %s, %s)
                        """, (
                            product_id,
                            self.clean_string_value(protection_info.get('防护等级(IP)'), 50),
                            self.clean_numeric_value(protection_info.get('使用寿命(小时)'))
                        ))
                    
                    self.connection.commit()
                    imported_count += 1
                    
                    if imported_count % 100 == 0:
                        print(f"已导入 {imported_count} 个产品")
                        
                except Exception as e:
                    error_count += 1
                    self.connection.rollback()
                    error_msg = f"导入文件 {json_file} 时出错: {str(e)}"
                    error_details.append(error_msg)
                    print(error_msg)
                    continue
        
        # 输出错误统计
        print(f"\n导入完成! 成功导入 {imported_count} 个产品，失败 {error_count} 个")
        
        # 如果有错误，保存错误日志
        if error_details:
            error_log_path = os.path.join(json_base_dir, "import_errors.log")
            with open(error_log_path, 'w', encoding='utf-8') as f:
                f.write(f"导入错误日志 - {datetime.now()}\n")
                f.write(f"成功: {imported_count}, 失败: {error_count}\n\n")
                for error in error_details:
                    f.write(error + "\n")
            print(f"错误详情已保存到: {error_log_path}")
        
        return True

def create_mysql_tables_with_nullable():
    """创建允许NULL值的MySQL表结构"""
    sql_script = """
-- 在MySQL中创建数据库
CREATE DATABASE IF NOT EXISTS lamp_products CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE lamp_products;

-- 创建products表
CREATE TABLE products (
    product_id INT AUTO_INCREMENT PRIMARY KEY,
    model VARCHAR(255),
    product_number VARCHAR(255),
    brand VARCHAR(255),
    creation_info TEXT,
    description TEXT,
    source_file VARCHAR(500),
    price DECIMAL(18,2) DEFAULT 0.00,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 创建physical_attributes表（允许NULL）
CREATE TABLE physical_attributes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    product_id INT,
    housing_material VARCHAR(255),
    installation_method VARCHAR(255),
    adjustability VARCHAR(255),
    FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE CASCADE
);

-- 创建product_dimensions表（允许NULL）
CREATE TABLE product_dimensions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    physical_id INT,
    length_mm DECIMAL(10,2) NULL,
    width_mm DECIMAL(10,2) NULL,
    height_mm DECIMAL(10,2) NULL,
    FOREIGN KEY (physical_id) REFERENCES physical_attributes(id) ON DELETE CASCADE
);

-- 创建optical_attributes表（允许NULL）
CREATE TABLE optical_attributes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    product_id INT,
    light_source_type VARCHAR(255),
    rated_power_w DECIMAL(10,2) NULL,
    total_luminous_flux_lm DECIMAL(10,2) NULL,
    efficacy_lm_w DECIMAL(10,2) NULL,
    color_temperature_k INT NULL,
    cri_ra INT NULL,
    light_output_ratio DECIMAL(5,2) NULL,
    sdim DECIMAL(5,2) NULL,
    ugr DECIMAL(5,2) NULL,
    FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE CASCADE
);

-- 创建electrical_attributes表（允许NULL）
CREATE TABLE electrical_attributes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    product_id INT,
    system_power_w DECIMAL(10,2) NULL,
    power_factor DECIMAL(5,2) NULL,
    protection_class VARCHAR(50),
    FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE CASCADE
);

-- 创建protection_attributes表（允许NULL）
CREATE TABLE protection_attributes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    product_id INT,
    ip_rating VARCHAR(50),
    lifespan_hours INT NULL,
    FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE CASCADE
);
    """
    return sql_script

def main():
    """主函数"""
    # MySQL数据库配置
    mysql_config = {
        'host': 'localhost',
        'user': 'root',
        'password': '123456',
        'database': 'lamp_products'
    }
    
    # JSON文件目录
    json_base_dir = r"C:\Users\MyPC\Downloads\products_export\products_export"
    
    # 创建导入器实例
    importer = MySQLImporter(**mysql_config)
    
    try:
        # 连接到MySQL
        if importer.connect():
            print("开始导入数据（带数据清洗功能）...")
            
            # 导入数据
            if os.path.exists(json_base_dir):
                importer.import_json_to_mysql(json_base_dir)
            else:
                print(f"JSON文件目录不存在: {json_base_dir}")
        else:
            print("无法连接到MySQL数据库，请检查配置")
    
    except Exception as e:
        print(f"导入过程中出错: {str(e)}")
    
    finally:
        importer.close()

if __name__ == "__main__":
    main()