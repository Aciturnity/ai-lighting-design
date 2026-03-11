import sys
import os

# Add backend directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine, text
try:
    from app.config.settings import settings
except ImportError:
    sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
    from backend.app.config.settings import settings

def create_store_table():
    print(f"Connecting to {settings.DATABASE_URL}")
    engine = create_engine(settings.DATABASE_URL)
    
    create_table_sql = """
    CREATE TABLE IF NOT EXISTS store_info (
        id INT AUTO_INCREMENT PRIMARY KEY,
        user_id INT,
        store_id VARCHAR(255) NOT NULL COMMENT '菠萝平台Store ID',
        store_name VARCHAR(255) NOT NULL COMMENT '商户名称',
        qrcode_url VARCHAR(500) COMMENT '二维码图片链接',
        service_type VARCHAR(255) COMMENT '产品服务类型',
        created_at DATETIME NOT NULL,
        updated_at DATETIME NOT NULL,
        INDEX idx_store_user_id (user_id),
        FOREIGN KEY (user_id) REFERENCES users(id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """
    
    with engine.connect() as conn:
        try:
            conn.execute(text(create_table_sql))
            print("Created table store_info")
        except Exception as e:
            print(f"Error creating table: {e}")
            
        conn.commit()
        print("Migration completed.")

if __name__ == "__main__":
    create_store_table()
