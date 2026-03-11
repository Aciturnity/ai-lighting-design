import os
import time
import random
import asyncio
import re
from playwright.async_api import async_playwright, expect
from dotenv import load_dotenv

# 加载.env文件
load_dotenv()

# ======================== 防反爬配置========================
OUTPUT_DIR = r"D:\Backup\Desktop\code\pdf of lighting design"
MAX_PAGES = 1000                # 增大最大爬取页数
START_PAGE = 100                 # 起始页码
SINGLE_DOWNLOAD_DELAY = (10, 15) # 单篇文献下载间隔（秒）- 缩短
BATCH_REST_DELAY = (0, 0)       # 批量下载后休息时间改为0秒（不再需要）
PAGE_TURN_DELAY = (0, 0)        # 页面跳转间隔改为0秒
ACCOUNT_SWITCH_DELAY = (5, 10)  # 账号切换延迟（秒）- 缩短
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36"
# ========================================================================

os.makedirs(OUTPUT_DIR, exist_ok=True)

class AccountManager:
    """管理多个账号及其状态（新增全局进度跟踪）"""
    def __init__(self):
        self.accounts = self.load_accounts()
        self.current_account_index = 0
        self.max_retries = 5  # 每个账号最大重试次数
        self.account_retries = {acc['username']: 0 for acc in self.accounts}
        self.account_states = {acc['username']: {
            'is_blocked': False,
            'download_count': 0
        } for acc in self.accounts}
        
        # 新增全局进度状态
        self.global_page = START_PAGE
        self.global_article_index = 0
        
    def load_accounts(self):
        """从环境变量加载多个账号"""
        accounts = []
        accounts_str = os.getenv("ACCOUNTS", "")
        for acc in accounts_str.split(','):
            if ':' in acc:
                user, pwd = acc.strip().split(':', 1)
                accounts.append({
                    'username': user.strip(),
                    'password': pwd.strip()
                })
        return accounts
    
    def get_current_account(self):
        """获取当前账号"""
        if not self.accounts:
            return None
        return self.accounts[self.current_account_index]
    
    def mark_account_blocked(self):
        """标记当前账号被锁定"""
        username = self.get_current_account()['username']
        self.account_states[username]['is_blocked'] = True
        print(f"⚠️ 账号 {username} 被锁定!")
    
    def next_account(self):
        """切换到下一个可用账号"""
        original_index = self.current_account_index
        
        # 尝试寻找下一个可用账号
        for _ in range(len(self.accounts)):
            self.current_account_index = (self.current_account_index + 1) % len(self.accounts)
            username = self.get_current_account()['username']
            
            # 如果账号未被锁定且重试次数未超限
            if not self.account_states[username]['is_blocked'] and \
               self.account_retries[username] < self.max_retries:
                print(f"切换到账号: {username}")
                return True
        
        # 所有账号都不可用
        self.current_account_index = original_index
        return False
    
    def increment_retry(self):
        """增加当前账号的重试计数"""
        username = self.get_current_account()['username']
        self.account_retries[username] += 1
        print(f"账号 {username} 重试次数: {self.account_retries[username]}/{self.max_retries}")
        
        # 如果超过最大重试次数，标记为锁定
        if self.account_retries[username] >= self.max_retries:
            self.mark_account_blocked()
    
    def update_download_count(self):
        """更新账号下载数量"""
        username = self.get_current_account()['username']
        self.account_states[username]['download_count'] += 1
    
    # 新增获取全局进度的方法
    def get_global_progress(self):
        return self.global_page, self.global_article_index
    
    # 新增更新全局进度的方法
    def update_global_progress(self, page, index):
        self.global_page = page
        self.global_article_index = index
        print(f"✅ 更新全局进度: 页码={page}, 文献索引={index}")

    def all_accounts_blocked(self):
        """检查所有账号是否都被锁定"""
        return all(state['is_blocked'] for state in self.account_states.values())


def sanitize_filename(name):
    return re.sub(r'[\\/:*?"<>|]', '_', name)

async def random_long_delay(delay_range):
    """带随机长延迟的等待（模拟人类耐心）"""
    delay = random.uniform(*delay_range)
    print(f"\n[防反爬] 等待 {delay:.1f} 秒...")
    await asyncio.sleep(delay)

async def check_anti_crawl(page):
    """检测是否触发反爬（关键）"""
    try:
        # 检测"全文获取异常"提示
        alert_text = await page.text_content('body', timeout=3000)
        if "全文获取异常" in alert_text or "请次日再试" in alert_text:
            print("\n⚠️ 检测到反爬提示！已被限制访问！")
            await page.screenshot(path=os.path.join(OUTPUT_DIR, "anti_crawl_alert.png"), full_page=True)
            return True
            
        # 检测验证码页面
        if await page.query_selector('img[src*="captcha"]') or await page.query_selector('#captcha'):
            print("\n⚠️ 检测到验证码！")
            await page.screenshot(path=os.path.join(OUTPUT_DIR, "captcha_detected.png"), full_page=True)
            return True
            
        return False
    except:
        return False

async def remove_overlays(page):
    """移除可能的遮挡层"""
    await page.evaluate('''() => {
        // 移除遮罩层
        const overlays = document.querySelectorAll('.layui-layer-shade, #layui-layer-shade1');
        overlays.forEach(el => el.remove());
        
        // 移除广告层
        const ads = document.querySelectorAll('.ad, .popup');
        ads.forEach(el => el.remove());
        
        // 移除固定位置的元素
        const fixedElements = document.querySelectorAll('[style*="fixed"]');
        fixedElements.forEach(el => {
            el.style.display = 'none';
        });
    }''')
    await asyncio.sleep(0.5)



async def load_page_with_retry(page, url, max_retries=3):
    """带重试机制的页面加载函数"""
    for attempt in range(max_retries):
        try:
            # 使用更智能的等待策略
            await page.goto(url, timeout=60000, wait_until="domcontentloaded")
            
            # 添加自定义等待条件
            await page.wait_for_load_state('networkidle', timeout=60000)
            
            # 检查关键元素是否存在
            await page.wait_for_selector('body', state='visible', timeout=30000)
            
            # 额外等待以确保页面完全稳定
            await asyncio.sleep(3)
            return True
        except Exception as e:
            print(f"页面加载失败(尝试 {attempt+1}/{max_retries}): {str(e)}")
            if attempt < max_retries - 1:
                print("尝试刷新页面...")
                await page.reload()
                await asyncio.sleep(5)
    
    print(f"页面加载失败，超过最大重试次数({max_retries})")
    await page.screenshot(path=os.path.join(OUTPUT_DIR, "page_load_error.png"))
    return False

async def verify_login_status(page, username: str) -> bool:
    """增强登录状态验证（多指标检查）"""
    try:
        # 检查用户名显示元素（完整版）
        user_info_full = page.locator(f'//a[contains(@href, "/User/Index")]/span[contains(text(), "{username[:3]}")]')
        if await user_info_full.count() > 0 and await user_info_full.is_visible():
            print(f"✅ 用户信息可见: {await user_info_full.text_content()}")
            return True
        
        # 检查用户名显示元素（简化版）
        user_info = page.locator('//a[contains(@href, "/User/Index")]/span')
        if await user_info.count() > 0 and await user_info.is_visible():
            print(f"✅ 用户名元素可见: {await user_info.text_content()}")
            return True
        
        # 检查登录按钮是否被替换为用户名
        user_menu = page.locator('//a[contains(@href, "javascript:void(0)") and @title]')
        if await user_menu.count() > 0 and await user_menu.is_visible():
            user_text = await user_menu.text_content()
            if "登录" not in user_text and "注册" not in user_text:
                print(f"✅ 用户菜单可见: {user_text}")
                return True
        
        # 检查VIP标识或用户图标
        vip_icon = page.locator('i.icon-vip, i.icon-user, i.icon-login')
        if await vip_icon.count() > 0 and await vip_icon.is_visible():
            print(f"✅ VIP/用户图标可见")
            return True
        
        # 检查页面顶部是否有用户名显示
        user_display = page.locator('#headerUserInfo span')
        if await user_display.count() > 0 and await user_display.is_visible():
            print(f"✅ 顶部用户信息可见: {await user_display.text_content()}")
            return True
        
        # 最后尝试：检查URL是否包含登录相关路径
        current_url = page.url
        if "User/Login" not in current_url and "passport" not in current_url:
            print("✅ 未检测到登录URL")
            return True
        
        # 所有检查都失败
        print("❌ 登录状态验证失败: 未找到有效用户信息")
        return False
    except Exception as e:
        print(f"登录状态验证出错: {str(e)}")
        return False
    
async def auto_login(page, username: str, password: str) -> bool:
    max_retries = 5  # 最大重试次数
    retry_count = 0
    
    while retry_count < max_retries:
        try:
            print("\n=== 开始自动登录流程 ===")
            
            # 移除可能的遮挡层
            await remove_overlays(page)
            
            # ---------------------- 步骤1：打开登录弹窗（分层定位策略） ----------------------
            # 页面顶部的登录按钮（排除IP登录按钮）
            login_selector = "//a[contains(text(), '登录') and not(contains(text(), 'IP'))]"
            
            # 添加额外的检查：确认页面已完全加载
            await page.wait_for_load_state('networkidle', timeout=30000)
            
            try:
                # 双重检查登录按钮可见性
                page_login_btn = page.locator(login_selector)
                if await page_login_btn.count() == 0:
                    raise Exception("登录按钮未找到")
                    
                await page_login_btn.wait_for(state='visible', timeout=10000)
                await page_login_btn.scroll_into_view_if_needed()
            except:
                if retry_count < max_retries - 1:
                    print("⚠️ 登录按钮不可见或未找到，尝试刷新页面...")
                    await page.reload()
                    await asyncio.sleep(3)
                    retry_count += 1
                    continue
                else:
                    print("⚠️ 多次尝试后仍无法找到登录按钮")
                    return False
            
            # 使用JS点击避免被遮挡
            await page.evaluate('''(element) => {
                element.scrollIntoView({behavior: 'smooth', block: 'center'});
                element.click();
            }''', await page_login_btn.element_handle())
            print("[1/8] 已点击页面登录按钮，打开登录弹窗")
            
            # ---------------------- 步骤2：等待登录弹窗容器加载 ----------------------
            login_modal = page.locator('//div[contains(@class, "layui-tab-item") and contains(@class, "layui-show")]')
            await login_modal.wait_for(state='visible', timeout=15000)
            print("[2/8] 登录弹窗容器已加载")
            
            # ---------------------- 步骤3：输入账号 ----------------------
            username_input = login_modal.locator('input#txtLoginUserName')
            await username_input.wait_for(state='visible', timeout=10000)
            await username_input.scroll_into_view_if_needed()
            await asyncio.sleep(random.uniform(0.5, 1.0))
            
            # 先清空再输入
            await username_input.click(click_count=3)  # 全选已有文本
            await username_input.press('Backspace')
            await username_input.type(username, delay=random.uniform(100, 300))  # 模拟打字
            print(f"[3/8] 已输入账号：{username}")
            
            # ---------------------- 步骤4：输入密码 ----------------------
            password_input = login_modal.locator('input#txtLoginUserPassword')
            await password_input.wait_for(state='visible', timeout=10000)
            await password_input.scroll_into_view_if_needed()
            await asyncio.sleep(random.uniform(0.5, 1.0))
            
            await password_input.click(click_count=3)  # 全选已有文本
            await password_input.press('Backspace')
            await password_input.type(password, delay=random.uniform(100, 300))  # 模拟打字
            print("[4/8] 已输入密码")
            
            # ---------------------- 步骤5：点击智能验证按钮 ----------------------
            verify_btn = login_modal.locator('div#sc_login div#rectMask')
            await verify_btn.wait_for(state='visible', timeout=15000)
            await verify_btn.scroll_into_view_if_needed()
            await asyncio.sleep(random.uniform(0.5, 1.5))
            
            # 使用JS点击确保执行
            await page.evaluate('''(element) => {
                element.click();
            }''', await verify_btn.element_handle())
            print("[5/8] 已点击智能验证按钮")
            
            # ---------------------- 步骤6：勾选用户服务协议 ----------------------
            agreement_checkbox = login_modal.locator('input[name="like1[writeLoginUser]"] + div.layui-form-checkbox')
            await agreement_checkbox.wait_for(state='visible', timeout=10000)
            await agreement_checkbox.scroll_into_view_if_needed()
            
            # 检查是否已经勾选
            checkbox_class = await agreement_checkbox.get_attribute('class')
            if 'layui-form-checked' not in checkbox_class:
                # 使用JS点击确保执行
                await page.evaluate('''(element) => {
                    element.click();
                }''', await agreement_checkbox.element_handle())
                print("[6/8] 已勾选用户服务协议")
            else:
                print("[6/8] 用户服务协议已勾选，无需操作")
            
            # ---------------------- 步骤7：点击登录按钮 ----------------------
            modal_login_btn = login_modal.locator('button#normalLogin')
            await modal_login_btn.wait_for(state='visible', timeout=10000)
            await expect(modal_login_btn).to_be_enabled(timeout=10000)
            await modal_login_btn.scroll_into_view_if_needed()
            
            # 使用JS点击确保执行
            await page.evaluate('''(element) => {
                element.click();
            }''', await modal_login_btn.element_handle())
            print("[7/8] 已点击登录按钮，等待结果")
            
            # ---------------------- 步骤8：检查登录结果 ----------------------
            # 等待登录弹窗消失（核心判断）
            modal_closed = False
            try:
                await login_modal.wait_for(state='hidden', timeout=20000)
                print("登录弹窗已关闭")
                modal_closed = True
            except:
                print("登录弹窗未关闭")
            
            # 关键：检查是否有错误提示（如"账号密码错误"）
            error_msg = page.locator('//div[contains(@class, "layui-layer-myskin")]//div[contains(text(), "错误")]')
            if await error_msg.is_visible(timeout=5000):
                print(f"❌ 登录失败：{await error_msg.text_content()}")
                return False
            
            # 等待页面稳定（重要）
            await asyncio.sleep(3)
            
            # 增强型登录验证（必须通过才视为成功）
            logged_in = await verify_login_status(page, username)
            
            # 如果验证通过，返回成功
            if logged_in:
                print("=== 登录成功！ ===")
                return True
            
            # 如果弹窗未关闭，刷新页面并重新尝试登录
            if not modal_closed:
                print("⚠️ 登录弹窗未关闭，刷新页面并重新尝试登录")
                await page.reload()
                await asyncio.sleep(3)
                # 再次尝试登录
                retry_count += 1
                if retry_count < max_retries:
                    print(f"重新尝试登录 ({retry_count}/{max_retries})")
                    continue
                else:
                    print("⚠️ 多次尝试后仍无法完成登录")
                    return False
            
            # 登录失败或验证未通过
            print("❌ 登录状态验证失败")
            return False
            
        except Exception as e:
            print(f"登录过程中出错: {str(e)}")
            retry_count += 1
            if retry_count < max_retries:
                print(f"⚠️ 登录失败，尝试重新登录 ({retry_count}/{max_retries})")
                # 刷新页面并等待
                await page.reload()
                await asyncio.sleep(5)
            else:
                timestamp = time.strftime('%Y%m%d%H%M%S')
                await page.screenshot(path=os.path.join(OUTPUT_DIR, f"login_error_{timestamp}.png"), full_page=True)
                return False
    
    return False

async def perform_search(page):
    """执行搜索操作"""
    try:
        print("\n=== 开始搜索文献 ===")
        await asyncio.sleep(random.uniform(1, 3))
        
        # 移除可能的遮挡层
        await remove_overlays(page)
        
        # 定位搜索输入框
        search_input = page.locator('#searchKeywords')
        await search_input.wait_for(state='visible', timeout=15000)
        await search_input.scroll_into_view_if_needed()
        
        # 清空并输入关键词
        await search_input.fill("")
        await search_input.type("照明设计", delay=random.uniform(200, 400))
        
        # 点击搜索按钮
        search_btn = page.locator('#btnSearch')
        await search_btn.wait_for(state='visible', timeout=10000)
        await asyncio.sleep(random.uniform(1, 2))
        
        # 使用JS点击确保执行
        await page.evaluate('''(element) => {
            element.click();
        }''', await search_btn.element_handle())
        
        # 等待搜索结果加载
        await page.wait_for_url("**/Qikan/Search/Index**", timeout=30000)
        await page.wait_for_load_state('networkidle', timeout=30000)
        print("搜索结果页面加载完成")
        return True
        
    except Exception as e:
        print(f"搜索出错: {str(e)}")
        await page.screenshot(path=os.path.join(OUTPUT_DIR, "search_error.png"), full_page=True)
        return False

async def jump_to_page(page, target_page):
    """跳转到指定页码，并等待列表内容真正更新"""
    if target_page == 1:
        print("目标页为1，无需跳转")
        return True

    try:
        print(f"\n=== 跳转到第 {target_page} 页 ===")
        await asyncio.sleep(random.uniform(1, 2))
        
        # 移除可能的遮挡层
        await remove_overlays(page)
        
        # 定位页码输入框
        page_input = page.locator('#footerpager input.layui-input')
        await page_input.wait_for(state='visible', timeout=15000)
        await page_input.scroll_into_view_if_needed()
        
        # 清除原页码并输入新页码
        await page_input.fill("")
        await page_input.type(str(target_page), delay=random.uniform(100, 250))
        await asyncio.sleep(random.uniform(0.8, 1.5))

        # 移除遮罩层（防止点击被拦截）
        await remove_overlays(page)
        
        # 定位确认按钮
        confirm_btn = page.locator('#footerpager button.layui-laypage-btn')
        await confirm_btn.wait_for(state='visible', timeout=15000)
        await confirm_btn.scroll_into_view_if_needed()
        
        # 使用JS点击确保执行
        await page.evaluate('''(element) => {
            element.scrollIntoView({behavior: 'smooth', block: 'center'});
            element.click();
        }''', await confirm_btn.element_handle())

        # 等待列表内容刷新
        await page.wait_for_function(
            '''() => {
                const firstArticle = document.querySelector("#remark > dl:first-child dt > a");
                return firstArticle && firstArticle.textContent.trim() !== "";
            }''',
            timeout=20000
        )
        
        # 额外等待页面稳定
        await asyncio.sleep(random.uniform(2, 3))
        print(f"✅ 成功跳转到第 {target_page} 页")
        return True

    except Exception as e:
        print(f"❌ 页码跳转失败: {str(e)}")
        await page.screenshot(path=os.path.join(OUTPUT_DIR, "page_jump_error.png"), full_page=True)
        return False

    # 新增方法：更新页内索引
def increment_article_index(self):
        state = self.get_current_state()
        state['article_index'] += 1
        
    # 新增方法：重置页内索引并翻页
def move_to_next_page(self):
        state = self.get_current_state()
        state['current_page'] += 1
        state['article_index'] = 0
        print(f"账号 {self.get_current_account()['username']} 翻页至 {state['current_page']}")

async def process_one_article(page, account_manager):
    """处理单篇文献下载（新方法：每次只处理一篇）"""
    try:
        # 获取全局进度
        current_page, article_index = account_manager.get_global_progress()
        
        # 移除可能的遮挡层
        await remove_overlays(page)
        
        # 检查反爬
        if await check_anti_crawl(page):
            account_manager.mark_account_blocked()
            return False
            
        # 获取文献列表
        articles = page.locator('#remark > dl')
        article_count = await articles.count()
        
        if article_count == 0:
            print("当前页面未找到文献条目")
            # 更新全局状态：下一页，第0篇
            account_manager.update_global_progress(current_page + 1, 0)
            return False
            
        # 检查索引是否超出范围
        if article_index >= article_count:
            print(f"⚠️ 当前页只有 {article_count} 篇文献，索引 {article_index} 超出范围")
            # 更新全局状态：下一页，第0篇
            account_manager.update_global_progress(current_page + 1, 0)
            return False
            
        article = articles.nth(article_index)
        print(f"\n处理第 {current_page} 页的第 {article_index + 1} 篇文献")
        
        # 获取文献标题
        title_elem = article.locator('dt > a').first
        title = await title_elem.text_content() if await title_elem.count() > 0 else f"未命名文献_{current_page}_{article_index}"
        title = title.strip()
        safe_title = sanitize_filename(title)
        save_path = os.path.join(OUTPUT_DIR, f"{safe_title}.pdf")
        
        # 检查文件是否已存在
        if os.path.exists(save_path) and os.path.getsize(save_path) > 1024:
            print(f"文件已存在，跳过: {save_path}")
            # 更新索引后返回
            account_manager.update_global_progress(current_page, article_index + 1)
            return False  # 跳过不算成功下载

        # 检查是否有下载标志（关键修改点） - 如果没有下载标志则跳过
        if not await article.locator('dt > span > i').count() > 0:
            print("无下载标志，跳过")
            # 更新索引后返回
            account_manager.update_global_progress(current_page, article_index + 1)
            return False  # 跳过不算成功下载

        # 定位下载按钮
        download_texts = ["免费下载", "下载", "PDF下载", "下载PDF"]
        download_btn = None
        
        for text in download_texts:
            btn = article.locator(f'a:text-is("{text}")')
            if await btn.count() > 0:
                download_btn = btn
                break
        
        if not download_btn:
            print("未找到有效下载按钮")
            # 更新索引后返回
            account_manager.update_global_progress(current_page, article_index + 1)
            return False

        print("开始下载...")
        
        # 移除可能的遮挡层
        await remove_overlays(page)
        
        try:
            # 点击下载按钮
            async with page.expect_download(timeout=60000) as download_info:
                await page.evaluate('''(element) => {
                    element.scrollIntoView({behavior: 'smooth', block: 'center'});
                    element.click();
                }''', await download_btn.element_handle())
                
                # 监控下载过程
                start_time = time.time()
                while time.time() - start_time < 30:
                    if await check_anti_crawl(page):
                        account_manager.mark_account_blocked()
                        print("下载过程中触发反爬！")
                        return False
                    await asyncio.sleep(2)

            download = await download_info.value
            await download.save_as(save_path)
            
            # 验证下载结果
            if os.path.exists(save_path) and os.path.getsize(save_path) > 1024:
                print(f"✅ 下载成功: {save_path}")
                # 更新全局状态：当前页，下一篇
                account_manager.update_global_progress(current_page, article_index + 1)
                return True
        except Exception as e:
            print(f"下载失败: {str(e)}")
        
        print(f"❌ 下载失败: {title}")
        if os.path.exists(save_path):
            os.remove(save_path)
        # 更新索引后返回
        account_manager.update_global_progress(current_page, article_index + 1)
        return False
    except Exception as e:
        print(f"处理文献出错: {str(e)}")
        await page.screenshot(path=os.path.join(OUTPUT_DIR, f"error_article.png"))
        return False

                
 
async def navigate_to_next_page(page, current_page):
    """翻到下一页"""
    try:
        print(f"\n=== 尝试翻到第 {current_page + 1} 页 ===")
        await asyncio.sleep(random.uniform(1, 2))
        
        # 移除可能的遮挡层
        await remove_overlays(page)
        
        # 定位下一页按钮
        next_btn = page.locator('#footerpager a:has-text("下一页")')

        if not await next_btn.count() > 0:
            print("未找到下一页按钮，已到最后一页")
            return False
        
        # 使用JS点击确保执行
        await page.evaluate('''(element) => {
            element.scrollIntoView({behavior: 'smooth', block: 'center'});
            element.click();
        }''', await next_btn.element_handle())
        
        # 等待页面刷新
        await page.wait_for_load_state('networkidle', timeout=30000)
        await random_long_delay(PAGE_TURN_DELAY)
        return True
        
    except Exception as e:
        print(f"翻页失败: {str(e)}")
        return False

async def main():
    """主函数（修复版）- 修改为单篇下载模式"""
    account_manager = AccountManager()
    
    if not account_manager.accounts:
        print("⚠️ 未配置任何账号！请在.env文件中添加ACCOUNTS配置")
        return
    
    print(f"检测到 {len(account_manager.accounts)} 个可用账号")
    print(f"起始全局进度: 页码={account_manager.global_page}, 文献索引={account_manager.global_article_index}")
    
    async with async_playwright() as p:
        # 创建浏览器实例（共享浏览器进程）
        browser = await p.chromium.launch(
            headless=False,
            args=[
                f"--user-agent={USER_AGENT}",
                "--disable-blink-features=AutomationControlled",
                "--window-size=1200,800",
                "--start-maximized",
                "--disable-features=site-per-process"
            ],
            slow_mo=100  # 全局操作延迟
        )
        
        total_downloads = 0
        iteration_count = 0
        
        try:
            while True:
                iteration_count += 1
                print(f"\n=== 开始第 {iteration_count} 轮爬取 ===")
                
                # 获取当前账号
                account = account_manager.get_current_account()
                if account is None:
                    print("⚠️ 没有可用的账号")
                    break
                    
                username = account['username']
                account_state = account_manager.account_states[username]
                
                # 检查账号是否被锁定
                if account_state['is_blocked']:
                    print(f"账号 {username} 已被锁定，尝试切换账号")
                    if not account_manager.next_account():
                        print("⚠️ 所有账号都不可用！")
                        break
                    continue
                
                # 创建新的浏览器上下文（每次使用全新的上下文）
                context = await browser.new_context(
                    accept_downloads=True,
                    viewport={"width": 1200, "height": 800},
                    permissions=["notifications"],
                    locale="zh-CN",
                    # 禁用缓存确保每次都是新会话
                    storage_state=None
                )
                
                # 注入js隐藏webdriver特征
                await context.add_init_script("""() => {
                    Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
                    delete window.cdc_adoQpoasnfa76pfcZLmcfl_Array;
                }""")
                
                page = await context.new_page()
                
                try:
                    print(f"\n=== 使用账号: {username} ===")
                    current_page, article_index = account_manager.get_global_progress()
                    print(f"全局进度: 第 {current_page} 页, 第 {article_index + 1} 篇")
                    
                    # 检查是否达到最大页数
                    if MAX_PAGES and current_page - START_PAGE + 1 > MAX_PAGES:
                        print(f"已达到最大爬取页数 {MAX_PAGES}")
                        break
                    
                    # 访问首页
                    await page.goto("https://qikan.cqvip.com/index.html", timeout=60000)
                    await page.wait_for_load_state('networkidle')
                    
                    # 登录
                    logged_in = await auto_login(page, account['username'], account['password'])
                    if not logged_in:
                        print(f"⚠️ 登录失败，账号 {username} 可能被限制")
                        account_manager.increment_retry()
                        await random_long_delay(ACCOUNT_SWITCH_DELAY)
                        await context.close()
                        if not account_manager.next_account():
                            print("⚠️ 所有账号都不可用！")
                            break
                        continue
                    
                    # 执行搜索
                    if not await perform_search(page):
                        print(f"⚠️ 搜索失败，账号 {username}")
                        account_manager.increment_retry()
                        await random_long_delay(ACCOUNT_SWITCH_DELAY)
                        await context.close()
                        if not account_manager.next_account():
                            print("⚠️ 所有账号都不可用！")
                            break
                        continue
                    
                    # 跳转到当前全局页码
                    if not await jump_to_page(page, current_page):
                        print(f"⚠️ 跳转页面失败，账号 {username}")
                        account_manager.increment_retry()
                        await random_long_delay(ACCOUNT_SWITCH_DELAY)
                        await context.close()
                        if not account_manager.next_account():
                            print("⚠️ 所有账号都不可用！")
                            break
                        continue
                    
                    # 处理单篇文献直到成功下载一篇或需要翻页
                    success = False
                    while not success:
                        # 检查是否达到最大页数
                        if MAX_PAGES and current_page - START_PAGE + 1 > MAX_PAGES:
                            print(f"已达到最大爬取页数 {MAX_PAGES}")
                            break
                        
                        # 获取文献列表
                        articles = page.locator('#remark > dl')
                        article_count = await articles.count()
                        
                        # 如果索引超出当前页文献数量，尝试翻页
                        if article_index >= article_count:
                            print(f"当前页只有 {article_count} 篇文献，需要翻页")
                            # 尝试翻页
                            if await navigate_to_next_page(page, current_page):
                                # 翻页成功后更新全局进度
                                current_page += 1
                                article_index = 0
                                account_manager.update_global_progress(current_page, article_index)
                                print(f"✅ 已翻到第 {current_page} 页，从第1篇开始")
                            else:
                                print("无法翻页，可能已是最后一页")
                                # 无法翻页则标记账号为锁定
                                account_manager.mark_account_blocked()
                                break
                        
                        # 处理当前文献
                        success = await process_one_article(page, account_manager)
                        if success:
                            total_downloads += 1
                            account_manager.update_download_count()
                            print(f"✅ 账号 {username} 成功下载一篇文献")
                        else:
                            # 更新当前进度（process_one_article 内部已更新）
                            current_page, article_index = account_manager.get_global_progress()
                    
                    # 单篇休息（仅在成功下载后休息）
                    if success:
                        await random_long_delay(SINGLE_DOWNLOAD_DELAY)
                
                except Exception as e:
                    print(f"处理账号 {username} 时出错: {str(e)}")
                    account_manager.increment_retry()
                    # 保存错误截图
                    await page.screenshot(path=os.path.join(OUTPUT_DIR, f"error_{username}_{int(time.time())}.png"))
                
                # 无论是否成功，关闭当前上下文
                await context.close()
                
                # 切换到下一个账号（只有在成功下载一篇后才切换）
                if success:
                    if not account_manager.next_account():
                        print("⚠️ 所有账号都不可用！")
                        break
                else:
                    # 如果账号被锁定，切换到下一个账号
                    if account_state['is_blocked']:
                        if not account_manager.next_account():
                            print("⚠️ 所有账号都不可用！")
                            break
            
            print(f"\n===== 爬取结束 =====")
            print(f"总下载文献数: {total_downloads}")
            
            # 打印各账号状态
            print("\n账号状态汇总:")
            for username, state in account_manager.account_states.items():
                print(f"- {username}: 下载数量={state['download_count']}, "
                      f"状态={'锁定' if state['is_blocked'] else '正常'}")
            
            # 打印最终全局进度
            final_page, final_index = account_manager.get_global_progress()
            print(f"最终全局进度: 页码={final_page}, 文献索引={final_index}")
            
        except Exception as e:
            print(f"主程序出错: {str(e)}")
            # 保存错误截图
            await page.screenshot(path=os.path.join(OUTPUT_DIR, "main_error.png"), full_page=True)
        finally:
            print("\n[防反爬] 程序结束前等待10秒再关闭浏览器...")
            await asyncio.sleep(10)
            await browser.close()
if __name__ == "__main__":
    # 运行主程序
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("程序被手动终止")