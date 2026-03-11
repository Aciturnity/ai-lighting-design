import os
import time
import requests
import shutil
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.edge.service import Service
from selenium.webdriver.edge.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from urllib.parse import urlparse

# 配置
BASE_URL = "https://luminaires.dialux.com/zh/search/list/query/a231?bf=UnbE2mVvSr-ARyJ5_vMIkw"
OUTPUT_DIR = r"D:\Backup\Desktop\code\products of atelje Lyktan"
EDGE_DRIVER_PATH = r"D:\Backup\Desktop\code\edgedriver_win32\msedgedriver.exe"
EDGE_DOWNLOAD_DIR = os.path.join(OUTPUT_DIR, "temp_downloads")
MAX_PAGES = None  # 设置为None爬取所有页面，或设置具体数字如5表示只爬5页

def setup_driver():
    """配置并返回Edge WebDriver"""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    os.makedirs(EDGE_DOWNLOAD_DIR, exist_ok=True)

    edge_options = Options()
    edge_options.add_argument("--headless")
    edge_options.add_argument("--disable-gpu")
    edge_options.add_argument("--window-size=1920x1080")
    edge_options.add_experimental_option("prefs", {
        "download.default_directory": EDGE_DOWNLOAD_DIR,
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "safebrowsing.enabled": True
    })

    service = Service(executable_path=EDGE_DRIVER_PATH)
    try:
        return webdriver.Edge(service=service, options=edge_options)
    except Exception as e:
        print(f"初始化WebDriver时出错: {str(e)}")
        os.system("taskkill /f /im msedge.exe")
        return webdriver.Edge(service=service, options=edge_options)

def sanitize_filename(name):
    """清理文件名中的非法字符"""
    invalid_chars = '<>:"/\\|?*\n\r\t'
    return ''.join(char if char not in invalid_chars else '_' for char in name)[:200]

def get_latest_downloaded_file(download_dir):
    """获取最新下载的文件"""
    try:
        files = [f for f in os.listdir(download_dir) 
                if not f.endswith('.crdownload') and os.path.isfile(os.path.join(download_dir, f))]
        return max([os.path.join(download_dir, f) for f in files], key=os.path.getctime) if files else None
    except Exception:
        return None

def is_valid_url(url):
    """检查URL是否有效"""
    try:
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except ValueError:
        return False

def download_pdf(driver, product_dir, product_id):
    """处理PDF下载"""
    try:
        # 尝试直接构造PDF URL
        pdf_url = f"https://luminaires.dialux.com/zh/article/pdf/{product_id}"
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Referer': driver.current_url
        }
        
        # 增加重试机制
        max_retries = 3
        for attempt in range(max_retries):
            try:
                response = requests.get(pdf_url, headers=headers, stream=True, timeout=15)
                if response.status_code == 200:
                    pdf_filename = os.path.join(product_dir, f"{product_id}.pdf")
                    with open(pdf_filename, 'wb') as f:
                        for chunk in response.iter_content(1024):
                            f.write(chunk)
                    return True, pdf_filename
                time.sleep(2)  # 等待后重试
            except requests.exceptions.RequestException as e:
                if attempt == max_retries - 1:
                    raise
                time.sleep(3)
        
        return False, "PDF下载失败"
    except Exception as e:
        return False, f"PDF下载失败: {str(e)}"

def download_zip(driver, product_dir, product_id):
    """下载ZIP文件"""
    try:
        os.makedirs(EDGE_DOWNLOAD_DIR, exist_ok=True)
        
        # 清空临时下载目录
        for f in os.listdir(EDGE_DOWNLOAD_DIR):
            try:
                os.remove(os.path.join(EDGE_DOWNLOAD_DIR, f))
            except:
                pass
        
        # 切换到DOWNLOADS标签页
        downloads_tab = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.ID, "downtab"))
        )
        driver.execute_script("arguments[0].click();", downloads_tab)
        time.sleep(2)
        
        # 点击下载按钮
        zip_button = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, '//*[@id="btn_dl_Ldc"]/span'))
        )
        driver.execute_script("arguments[0].click();", zip_button)
        
        # 等待下载完成
        max_wait = 30
        waited = 0
        while waited < max_wait:
            time.sleep(1)
            downloaded_file = get_latest_downloaded_file(EDGE_DOWNLOAD_DIR)
            if downloaded_file and not downloaded_file.endswith('.crdownload'):
                break
            waited += 1
        
        if downloaded_file:
            zip_filename = os.path.join(product_dir, f"{product_id}.zip")
            if os.path.exists(zip_filename):
                os.remove(zip_filename)
            shutil.move(downloaded_file, zip_filename)
            return True, zip_filename
        return False, "ZIP下载超时或失败"
    except Exception as e:
        return False, f"ZIP下载失败: {str(e)}"

def get_all_product_links(driver, base_url):
    """获取所有页面的产品链接（智能终止版本）"""
    all_links = []
    page = 1
    max_consecutive_failures = 3  # 最大允许连续失败次数
    consecutive_failures = 0
    last_page_count = 0  # 记录上一页的产品数量
    
    driver.get(base_url)
    time.sleep(5)  # 初始页面加载

    while True:
        if MAX_PAGES and page > MAX_PAGES:
            print(f"已达到最大爬取页数 {MAX_PAGES}")
            break
            
        print(f"\n正在处理第 {page} 页")
        
        try:
            # 等待并收集本页产品链接
            product_elements = WebDriverWait(driver, 15).until(
                EC.presence_of_all_elements_located((By.XPATH, '//*[@id="searchResult"]/a'))
            )
            current_page_links = [elem.get_attribute('href') for elem in product_elements]
            current_count = len(current_page_links)
            
            # 终止条件1：当前页没有产品
            if current_count == 0:
                print("当前页没有产品，已到达最后一页")
                break
                
            # 终止条件2：连续两次页面产品数量相同且与上一页完全相同（可能是重复页）
            if current_count == last_page_count and current_page_links == all_links[-current_count:]:
                print("检测到重复页面内容，已到达最后一页")
                break
                
            all_links.extend(current_page_links)
            print(f"第 {page} 页找到 {current_count} 个产品")
            last_page_count = current_count
            consecutive_failures = 0  # 重置连续失败计数器
            
            # 尝试翻页
            try:
                next_button = WebDriverWait(driver, 15).until(
                    EC.presence_of_element_located((By.XPATH, '//*[@id="nextButton"]'))
                )
                
                # 终止条件3：下一页按钮被禁用
                if "disabled" in next_button.get_attribute("class"):
                    print("下一页按钮已禁用，已到达最后一页")
                    break
                    
                # 确保按钮可见并点击
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", next_button)
                time.sleep(1)
                driver.execute_script("arguments[0].click();", next_button)
                
                # 等待页面刷新 - 检查旧元素是否消失
                WebDriverWait(driver, 20).until(
                    EC.staleness_of(product_elements[0])
                )
                
                # 等待新页面内容加载
                WebDriverWait(driver, 20).until(
                    EC.presence_of_element_located((By.XPATH, '//*[@id="searchResult"]/a'))
                )
                
                page += 1
                time.sleep(3)  # 缓冲时间
                
            except Exception as e:
                print(f"翻页时出错: {str(e)}")
                consecutive_failures += 1
                if consecutive_failures >= max_consecutive_failures:
                    print(f"连续 {max_consecutive_failures} 次翻页失败，停止爬取")
                    break
                    
                # 恢复措施：刷新当前页
                driver.get(driver.current_url)
                time.sleep(5)
                
        except Exception as e:
            print(f"处理第 {page} 页时出错: {str(e)}")
            consecutive_failures += 1
            if consecutive_failures >= max_consecutive_failures:
                print(f"连续 {max_consecutive_failures} 次处理失败，停止爬取")
                break
                
            # 恢复措施：返回首页重新开始
            if page > 1:
                driver.get(base_url)
                time.sleep(5)
            else:
                driver.refresh()
                time.sleep(5)
                
    return all_links
    
def main():
    try:
        os.system("taskkill /f /im msedgedriver.exe")
    except:
        pass
    
    driver = None
    try:
        driver = setup_driver()
        
        # 获取所有产品链接
        print("\n开始收集所有产品链接...")
        all_product_links = get_all_product_links(driver, BASE_URL)
        print(f"\n总共找到 {len(all_product_links)} 个产品")
        
        # 处理每个产品
        for i, product_url in enumerate(all_product_links, 1):
            print(f"\n正在处理第 {i} 个产品: {product_url}")
            
            try:
                driver.get(product_url)
                WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.TAG_NAME, 'h1'))
                )
                
                # 从URL提取产品ID
                product_id = product_url.split('/')[-1]
                product_dir = os.path.join(OUTPUT_DIR, product_id)
                
                # 创建产品目录
                os.makedirs(product_dir, exist_ok=True)
                
                # 下载PDF
                pdf_success, pdf_result = download_pdf(driver, product_dir, product_id)
                print(f"PDF: {'成功' if pdf_success else '失败'} - {pdf_result}")
                
                # 下载ZIP
                zip_success, zip_result = download_zip(driver, product_dir, product_id)
                print(f"ZIP: {'成功' if zip_success else '失败'} - {zip_result}")
                
            except Exception as e:
                print(f"处理产品 {product_url} 时出错: {str(e)}")
                
    except Exception as e:
        print(f"主程序出错: {str(e)}")
    finally:
        if driver:
            driver.quit()
        if os.path.exists(EDGE_DOWNLOAD_DIR):
            shutil.rmtree(EDGE_DOWNLOAD_DIR, ignore_errors=True)
        print("\n爬取完成! 所有文件已保存到:", OUTPUT_DIR)

if __name__ == "__main__":
    main()