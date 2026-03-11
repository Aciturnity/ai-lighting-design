import json
import re
from datetime import datetime
from typing import List, Dict, Any

import httpx
from sqlmodel import Session, select
from sqlalchemy import or_
from collections import defaultdict

try:
    from backend.app.models.note_publish_record import NotePublishRecord
    from backend.app.models.note_fission_info import NoteFissionInfo
    from backend.app.models.user import User
    from backend.app.config.settings import settings
except ModuleNotFoundError:
    from app.models.note_publish_record import NotePublishRecord
    from app.models.note_fission_info import NoteFissionInfo
    from app.models.user import User
    from app.config.settings import settings

async def batch_publish_to_boluo(
    db: Session,
    ids: List[int],
    store_id: int,
    current_user: User
) -> Dict[str, Any]:
    """
    批量发布到菠萝平台
    """
    if not ids:
        return {"success_count": 0, "fail_count": 0, "results": []}

    # 查询记录详情
    query = (
        select(
            NotePublishRecord, 
            NoteFissionInfo.title, 
            NoteFissionInfo.images_json,
            NoteFissionInfo.content,
            NoteFissionInfo.keywords
        )
        .join(NoteFissionInfo, NotePublishRecord.fission_id == NoteFissionInfo.id)
        .where(NotePublishRecord.id.in_(ids))
        .where(NotePublishRecord.user_id == current_user.id)
    )
    
    records = db.execute(query).all()
    
    results = []
    success_count = 0
    fail_count = 0
    
    url = "https://api2.boluo-ai.com/app-api/boluo/zc-work-open-platform/create"
    headers = {
        "Content-Type": "application/json",
        "appid": "sanqi",
        "sign": "1f19b022e30b5408cb903703a51c9326",
        "tenant-id": str(1)
    }
    
    async with httpx.AsyncClient() as client:
        for record, title, images_json, content, keywords in records:
            try:
                # 解析图片
                image_urls = []
                if images_json:
                    try:
                        image_urls = json.loads(images_json)
                    except:
                        pass
                
                boluo_images = [{"ossUrl": img} for img in image_urls]
                
                # 提取话题：从正文中提取以 # 开头的内容
                topics = []
                cleaned_content = content or ""
                if content:
                    found_topics = re.findall(r"#\w+", content)
                    if found_topics:
                        # 去除 # 号
                        topics = [t.lstrip('#') for t in found_topics]
                        # 从正文中移除话题
                        cleaned_content = re.sub(r"#\w+", "", content).strip()
                        
                        # 将话题拼接回正文，确保带有 # 号和空格，以便小红书识别
                        # 格式：正文 + 换行 + #话题1 #话题2
                        # if topics:
                        #     formatted_topics = " ".join([f"#{t}" for t in topics])
                        cleaned_content = f"{cleaned_content}"

                topics_str = ",".join(topics)
                
                # 构建 Payload
                payload = {
                    "storeId": store_id,
                    "workType": 2,
                    "title": title or "",
                    "content": cleaned_content,
                    "topics": topics_str,
                    "images": boluo_images,
                    "coverImg": boluo_images[0]["ossUrl"] if boluo_images else "",
                    "otherPlatformId": str(record.fission_id)
                }

                # payload = {
                #     "storeId": store_id,
                #     "workType": 2,
                #     "title": title or "",
                #     "content": "我是正文",
                #     "topics": "话题1,话题2,话题3,话题4,话题5",
                #     "images": boluo_images,
                #     "coverImg": boluo_images[0]["ossUrl"] if boluo_images else "",
                #     "otherPlatformId": str(record.fission_id)
                # }
                
                # 发送请求
                response = await client.post(url, json=payload, headers=headers, timeout=30.0)
                resp_data = response.json()

                is_success = False
                if response.status_code == 200:
                    if isinstance(resp_data, dict) and resp_data.get("code") == 0:
                        is_success = True
                    if resp_data.get("code") is not None and resp_data.get("code") != 0:
                        is_success = False
                    else:
                        is_success = True

                # 更新数据库状态
                if is_success:
                    record.boluo_status = 1 # 发布成功
                    record.boluo_store_id = str(store_id) # 记录一下 storeId
                    record.boluo_publish_time = datetime.now()
                    success_count += 1
                else:
                    record.boluo_status = 2 # 发布失败
                    fail_count += 1
                
                results.append({
                    "id": record.id,
                    "success": is_success,
                    "msg": str(resp_data)
                })
                
            except Exception as e:
                print(f"Error publishing record {record.id}: {e}")
                record.boluo_status = 2
                fail_count += 1
                results.append({
                    "id": record.id,
                    "success": False,
                    "msg": str(e)
                })
    
    db.commit()
    
    return {
        "success_count": success_count, 
        "fail_count": fail_count, 
        "results": results
    }

async def fetch_boluo_store_works(client: httpx.AsyncClient, store_id: str) -> Dict[str, str]:
    """
    获取菠萝店铺下的作品列表，返回 {otherPlatformId: otherWorkId} 的映射
    """
    try:
        print(f"Fetching boluo works for store_id: {store_id}")
        resp = await client.get(
            settings.BOLUO_PAGE_API_URL,
            params={
                "pageNo": 1,
                "pageSize": 100,
                "storeId": store_id
            },
            headers={
                "appid": settings.BOLUO_APPID,
                "sign": settings.BOLUO_SIGN,
                "tenant-id": settings.BOLUO_TENANT_ID,
                "Content-Type": "application/json",
                "User-Agent": "Apifox/1.0.0 (https://apifox.com)"
            },
            timeout=10.0
        )
        
        print(f"Boluo API Response Status: {resp.status_code}")
        if resp.status_code != 200:
            print(f"Boluo API Error Body: {resp.text}")
            return {}
            
        resp_data = resp.json()
        # print(f"Boluo API Response Data: {resp_data}") # 调试时可以打印完整数据，但可能会很多

        if resp_data.get("code") != 0 or not resp_data.get("data"):
            print(f"Boluo API Logic Error or Empty Data: {resp_data}")
            return {}
            
        data_list = resp_data["data"].get("list", [])
        print(f"Boluo API Returned List Size: {len(data_list)}")
        
        result_map = {}
        
        for item in data_list:
            other_platform_id = item.get("otherPlatformId")
            # print(f"Processing item id: {item.get('id')}, otherPlatformId: {other_platform_id}")
            
            if not other_platform_id:
                continue
                
            # 查找小红书渠道的 workId
            channels = item.get("fbTaskWorkChannel") or []
            other_work_id = None
            
            # 优先找 xhs 渠道
            if channels:
                for channel in channels:
                    if not channel: # 防御性编程，防止 channel 本身也是 None
                        continue
                    if channel.get("channelCode") == "xhs":
                        other_work_id = channel.get("otherWorkId")
                        if other_work_id:
                            break
            
            # 如果没找到 xhs 渠道，但有 channels，取第一个的 otherWorkId
            if not other_work_id and channels:
                first_channel = channels[0]
                if first_channel:
                     other_work_id = first_channel.get("otherWorkId")
            
            # print(f"  -> Found otherWorkId: {other_work_id}")

            if other_platform_id and other_work_id:
                result_map[str(other_platform_id)] = str(other_work_id)
        
        print(f"Final Result Map Size: {len(result_map)}")
        return result_map
        
    except Exception as e:
        print(f"Error fetching boluo store works for store {store_id}: {e}")
        return {}

async def sync_user_publish_status(
    db: Session,
    user_id: int
) -> Dict[str, Any]:
    """
    同步用户发布状态
    拉取最新的 publish_note_id
    """
    # 查找需要同步的记录：没有 publish_note_id 且 (有 temporary_id 或 菠萝已发布)
    query = select(NotePublishRecord).where(
        NotePublishRecord.user_id == user_id,
        NotePublishRecord.publish_note_id == None,
        or_(
            NotePublishRecord.temporary_id != None,
            NotePublishRecord.boluo_status == 1
        )
    )
    
    records = db.execute(query).scalars().all()
    sync_count = 0
    
    # 分组记录
    ad_records = []
    boluo_records_by_store = defaultdict(list)
    
    for record in records:
        # Case 1: 广告素材 (有 temporary_id)
        if record.temporary_id:
            ad_records.append(record)
        # Case 2: 菠萝平台 (boluo_status=1 且有 store_id)
        elif record.boluo_status == 1 and record.boluo_store_id:
            boluo_records_by_store[str(record.boluo_store_id)].append(record)
    
    # 模拟 HTTP 客户端
    async with httpx.AsyncClient() as client:
        # 1. 处理广告素材同步
        for record in ad_records:
            try:
                # 这里暂时直接用 AD_MATERIAL_GET_NOTE_ID_URL_DEV
                target_url = settings.AD_MATERIAL_GET_NOTE_ID_URL_DEV # TODO 上线切换线上
                
                resp = await client.post(
                    target_url,
                    params={"temporaryId": record.temporary_id},
                    headers={
                        "Content-Type": "application/json",
                        "exposeBiddingVersion": "v1",
                        "User-Agent": "Mozilla/5.0"
                    },
                    timeout=10.0
                )
                
                if resp.status_code == 200:
                    resp_data = resp.json()
                    if resp_data.get("code") == 0 and resp_data.get("data"):
                        data = resp_data["data"]
                        if isinstance(data, dict) and data.get("note_id"):
                            record.publish_note_id = str(data["note_id"])
                            record.status = 1 
                            sync_count += 1
                        
            except Exception as e:
                print(f"同步错误: {record.id}: {e}")

        # 2. 处理菠萝平台同步 (按店铺批量处理)
        for store_id, store_records in boluo_records_by_store.items():
            # 获取该店铺下的所有作品映射 {fission_id: note_id}
            work_map = await fetch_boluo_store_works(client, store_id)
            
            for record in store_records:
                if not record.fission_id:
                    continue
                    
                fission_id_str = str(record.fission_id)
                if fission_id_str in work_map:
                    record.publish_note_id = work_map[fission_id_str]
                    sync_count += 1
            
    if sync_count > 0:
        db.commit()
        
    return {"synced_count": sync_count}
