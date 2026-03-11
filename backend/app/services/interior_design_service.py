"""
室内设计生成服务
整合RAG灯具推荐与AI图片生成功能
支持豆包API生图
"""

import os
import json
import asyncio
import io
import base64
import httpx
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from PIL import Image, ImageOps
from volcenginesdkarkruntime import Ark

try:
    from backend.app.config.settings import settings
    from backend.app.core.oss_client import oss_client
    from backend.app.services.lighting_rag_service import get_lighting_rag_service
except ModuleNotFoundError:
    from app.config.settings import settings
    from app.core.oss_client import oss_client
    from app.services.lighting_rag_service import get_lighting_rag_service


class InteriorDesignService:
    """室内设计生成服务"""
    
    def __init__(self):
        self.model_api_url = "http://47.112.108.141:9000"
        self.rag_service = get_lighting_rag_service()
        self.ark_client = None
        self._init_ark_client()
    
    def _init_ark_client(self):
        """初始化豆包API客户端"""
        api_key = settings.HUO_SHAN_FANG_ZHOU_API_KEY
        if api_key:
            self.ark_client = Ark(
                base_url="https://ark.cn-beijing.volces.com/api/v3",
                api_key=api_key,
                timeout=300
            )
    
    async def generate_design(
        self,
        user_requirement: str,
        room_type: Optional[str] = None,
        area_sqm: Optional[float] = None,
        style_preference: Optional[str] = None,
        selected_fixtures: Optional[List[int]] = None,
        reference_image_url: Optional[str] = None,
        top_k: int = 5
    ) -> Dict[str, Any]:
        """
        生成室内设计方案
        
        Args:
            user_requirement: 用户需求描述
            room_type: 房间类型
            area_sqm: 面积(平方米)
            style_preference: 风格偏好
            selected_fixtures: 已选灯具ID列表
            reference_image_url: 参考图片URL
            top_k: 推荐灯具数量
            
        Returns:
            完整的设计方案，包含推荐灯具和效果图
        """
        result = {
            "user_requirement": user_requirement,
            "room_type": room_type,
            "area_sqm": area_sqm,
            "style_preference": style_preference,
            "recommended_fixtures": [],
            "design_suggestion": None,
            "generated_images": [],
            "status": "pending",
            "error_message": None,
            "created_at": datetime.now().isoformat()
        }
        
        try:
            if selected_fixtures:
                result["recommended_fixtures"] = self._get_fixtures_by_ids(selected_fixtures)
            else:
                rec_result = self.rag_service.recommend_fixtures(
                    user_requirement=user_requirement,
                    room_type=room_type,
                    area_sqm=area_sqm,
                    style_preference=style_preference,
                    top_k=top_k
                )
                result["recommended_fixtures"] = rec_result.get("fixtures", [])
                result["design_suggestion"] = rec_result.get("design_suggestion")
            
            design_prompt = self._build_design_prompt(
                user_requirement,
                room_type,
                style_preference,
                result["recommended_fixtures"]
            )
            
            generated_images = await self._generate_images(
                prompt=design_prompt,
                reference_image_url=reference_image_url,
                fixture_images=self._get_fixture_images(result["recommended_fixtures"])
            )
            
            result["generated_images"] = generated_images
            result["status"] = "completed"
            
        except Exception as e:
            result["status"] = "failed"
            result["error_message"] = str(e)
        
        return result
    
    def _get_fixtures_by_ids(self, fixture_ids: List[int]) -> List[Dict[str, Any]]:
        """根据ID获取灯具信息"""
        fixtures = []
        for fid in fixture_ids:
            detail = self.rag_service.get_product_detail(fid)
            if detail:
                fixtures.append(detail)
        return fixtures
    
    def _build_design_prompt(
        self,
        user_requirement: str,
        room_type: Optional[str],
        style_preference: Optional[str],
        fixtures: List[Dict[str, Any]]
    ) -> str:
        """构建设计提示词"""
        room_desc = {
            "living_room": "现代客厅",
            "bedroom": "温馨卧室",
            "kitchen": "明亮厨房",
            "bathroom": "舒适浴室",
            "study": "安静书房",
            "office": "专业办公室",
            "restaurant": "优雅餐厅",
            "retail": "商业展示空间"
        }
        
        room_name = room_desc.get(room_type, "室内空间")
        
        style_desc = ""
        if style_preference:
            style_map = {
                "modern": "现代简约风格",
                "minimalist": "极简风格",
                "nordic": "北欧风格",
                "industrial": "工业风格",
                "chinese": "中式风格",
                "luxury": "轻奢风格"
            }
            style_desc = style_map.get(style_preference, style_preference)
        
        fixture_desc = ""
        if fixtures:
            fixture_list = []
            for f in fixtures[:5]:
                model = f.get("product_model", "")
                brand = f.get("brand", "")
                params = f.get("parameters", {})
                power = params.get("power_w")
                cct = params.get("cct_k")
                
                desc = f"{model}"
                if brand:
                    desc = f"{brand} {desc}"
                if power:
                    desc += f" {power}W"
                if cct:
                    desc += f" {cct}K"
                fixture_list.append(desc)
            fixture_desc = "推荐灯具: " + ", ".join(fixture_list)
        
        prompt = f"""室内灯光设计效果图
空间类型: {room_name}
设计风格: {style_desc or '现代简约'}
用户需求: {user_requirement}
{fixture_desc}

请生成一张专业的室内灯光设计效果图，要求:
1. 清晰展示灯具的布置位置和照明效果
2. 体现灯光营造的氛围和层次感
3. 符合现代室内设计美学
4. 光影效果自然真实"""
        
        return prompt
    
    def _get_fixture_images(self, fixtures: List[Dict[str, Any]]) -> List[str]:
        """获取灯具图片URL列表"""
        images = []
        for f in fixtures:
            img_url = f.get("image_url")
            if img_url:
                images.append(img_url)
        return images
    
    async def _generate_images(
        self,
        prompt: str,
        reference_image_url: Optional[str] = None,
        fixture_images: List[str] = None,
        num_images: int = 1
    ) -> List[Dict[str, Any]]:
        """
        生成设计效果图
        
        Args:
            prompt: 设计提示词
            reference_image_url: 参考图片URL
            fixture_images: 灯具图片URL列表
            num_images: 生成图片数量
            
        Returns:
            生成的图片信息列表
        """
        results = []
        
        try:
            if reference_image_url:
                images = await self._generate_with_reference(
                    prompt, reference_image_url, num_images
                )
                results.extend(images)
            
            if fixture_images and not results:
                for fixture_img in fixture_images[:1]:
                    try:
                        images = await self._generate_with_reference(
                            prompt, fixture_img, 1
                        )
                        results.extend(images)
                        break
                    except Exception as e:
                        print(f"使用灯具图片生成失败: {str(e)}")
                        continue
            
            if not results:
                pass
                
        except Exception as e:
            print(f"生成图片失败: {str(e)}")
        
        return results
    
    async def _generate_with_reference(
        self,
        prompt: str,
        reference_url: str,
        num_images: int = 1
    ) -> List[Dict[str, Any]]:
        """使用参考图片生成"""
        results = []
        
        try:
            image_data = await self._download_image(reference_url)
            processed_image = await self._process_image(image_data)
            
            for _ in range(num_images):
                result = await self._call_model_api(prompt, processed_image)
                if result:
                    results.append(result)
                    
        except Exception as e:
            print(f"参考图片生成失败: {str(e)}")
        
        return results
    
    async def _download_image(self, url: str) -> bytes:
        """下载图片"""
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "image/webp,image/*,*/*;q=0.8"
        }
        
        if "byteimg.com" in url or "doubao.com" in url:
            headers["Referer"] = "https://www.doubao.com/"
        elif "xhscdn.com" in url:
            headers["Referer"] = "https://www.xiaohongshu.com/"
        
        timeout = httpx.Timeout(30.0, connect=5.0, read=20.0)
        async with httpx.AsyncClient(timeout=timeout, verify=False, follow_redirects=True) as client:
            resp = await client.get(url, headers=headers)
            resp.raise_for_status()
            return resp.content
    
    async def _process_image(self, image_data: bytes) -> str:
        """处理图片并返回base64编码"""
        def _process():
            img = Image.open(io.BytesIO(image_data))
            img = ImageOps.exif_transpose(img)
            img = img.convert("RGB")
            
            allowed_sizes = [
                (1024, 1024), (1280, 720), (720, 1280),
                (960, 1280), (1280, 960)
            ]
            
            orig_w, orig_h = img.size
            best_size = allowed_sizes[0]
            min_diff = float("inf")
            orig_ratio = orig_w / orig_h
            
            for w, h in allowed_sizes:
                target_ratio = w / h
                diff = abs(orig_ratio - target_ratio)
                if diff < min_diff:
                    min_diff = diff
                    best_size = (w, h)
            
            target_w, target_h = best_size
            
            if (orig_w, orig_h) != (target_w, target_h):
                scale = max(target_w / orig_w, target_h / orig_h)
                new_w = int(orig_w * scale)
                new_h = int(orig_h * scale)
                
                img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
                
                left = (new_w - target_w) // 2
                top = (new_h - target_h) // 2
                right = left + target_w
                bottom = top + target_h
                
                img = img.crop((left, top, right, bottom))
            
            buffer = io.BytesIO()
            img.save(buffer, format="PNG")
            return base64.b64encode(buffer.getvalue()).decode('utf-8')
        
        return await asyncio.to_thread(_process)
    
    async def _call_model_api(self, prompt: str, image_base64: str) -> Optional[Dict[str, Any]]:
        """调用模型API生成图片"""
        timeout = httpx.Timeout(180.0, connect=10.0, read=180.0)
        
        async with httpx.AsyncClient(timeout=timeout) as client:
            try:
                payload = {
                    "prompt": prompt,
                    "image_base64": image_base64,
                    "num_inference_steps": 8,
                    "guidance_scale": 1.5,
                    "seed": -1
                }
                
                resp = await client.post(f"{self.model_api_url}/edit", json=payload)
                resp.raise_for_status()
                data = resp.json()
                task_id = data["task_id"]
                
                for _ in range(180):
                    await asyncio.sleep(1)
                    try:
                        status_res = await client.get(f"{self.model_api_url}/status/{task_id}")
                        status_data = status_res.json()
                        status_val = status_data.get("status")
                        
                        if status_val == "completed":
                            result_url = status_data["result"]["image_url"]
                            
                            oss_url = await self._upload_to_oss(result_url)
                            
                            return {
                                "original_url": result_url,
                                "oss_url": oss_url,
                                "generated_at": datetime.now().isoformat()
                            }
                        elif status_val in ["failed", "canceled"]:
                            raise Exception(f"模型生成失败: {status_val}")
                    except Exception as e:
                        if "模型生成失败" in str(e):
                            raise
                        continue
                
                raise Exception("模型生成超时")
                
            except Exception as e:
                print(f"调用模型API失败: {str(e)}")
                raise
    
    async def _upload_to_oss(self, image_url: str) -> Optional[str]:
        """上传图片到OSS"""
        try:
            image_data = await self._download_image(image_url)
            
            success, file_path, _ = await asyncio.to_thread(
                oss_client.upload_image_bytes_with_thumbnail,
                image_data,
                "image/png",
                settings.OSS_MATERIALS_DIR
            )
            
            if success:
                return oss_client.get_file_url(file_path)
        except Exception as e:
            print(f"上传OSS失败: {str(e)}")
        
        return None
    
    async def generate_from_doubao(
        self,
        user_requirement: str,
        reference_image_url: str = None,
        fixture_ids: Optional[List[int]] = None,
        room_type: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        基于豆包图片裂变功能生成设计
        
        这是改造后的豆包图片裂变接口，
        支持接收灯具推荐清单作为输入
        """
        fixtures = []
        if fixture_ids:
            fixtures = self._get_fixtures_by_ids(fixture_ids)
        else:
            rec_result = self.rag_service.recommend_fixtures(
                user_requirement=user_requirement,
                room_type=room_type,
                top_k=3
            )
            fixtures = rec_result.get("fixtures", [])
        
        prompt = self._build_design_prompt(
            user_requirement,
            room_type,
            None,
            fixtures
        )
        
        default_room_images = {
            "office": "https://img.zcool.cn/community/01e8d95e3a6f95a801213f26c19c18.jpg@1280w_1l_2o_100sh.jpg",
            "living_room": "https://img.zcool.cn/community/01e68e5e3a6f95a801213f269fb7c3.jpg@1280w_1l_2o_100sh.jpg",
            "bedroom": "https://img.zcool.cn/community/016c7a5e3a6f95a801213f26c8a8c4.jpg@1280w_1l_2o_100sh.jpg",
            "restaurant": "https://img.zcool.cn/community/01f5b85e3a6f96a801213f269f8c4c.jpg@1280w_1l_2o_100sh.jpg",
            "retail": "https://img.zcool.cn/community/0169f35e3a6f96a801213f26c1a8c2.jpg@1280w_1l_2o_100sh.jpg"
        }
        
        if not reference_image_url:
            reference_image_url = default_room_images.get(room_type, default_room_images["office"])
        
        try:
            generated_images = await self._generate_with_reference(
                prompt, reference_image_url, num_images=1
            )
            
            return {
                "success": True,
                "fixtures": fixtures,
                "generated_images": generated_images,
                "message": "设计生成成功"
            }
        except Exception as e:
            return {
                "success": False,
                "fixtures": fixtures,
                "generated_images": [],
                "error_message": str(e)
            }
    
    async def generate_design_image_with_doubao(
        self,
        final_design: Dict[str, Any],
        fixture_images: List[str] = None,
        model_id: str = "doubao-seedream-3-0-t2i-250415"
    ) -> Dict[str, Any]:
        """
        使用豆包API根据最终设计方案生成室内设计效果图
        
        Args:
            final_design: 最终设计方案，包含各区域的灯具推荐和设计理念
            fixture_images: 灯具图片URL列表
            model_id: 豆包生图模型ID
            
        Returns:
            生成结果，包含图片URL等信息
        """
        if not self.ark_client:
            return {
                "success": False,
                "error_message": "豆包API未配置，请检查HUO_SHAN_FANG_ZHOU_API_KEY设置"
            }
        
        try:
            prompt = self._build_doubao_prompt(final_design)
            
            image_urls = fixture_images or []
            if final_design:
                for region_name, region_data in final_design.items():
                    if isinstance(region_data, dict) and "推荐灯具" in region_data:
                        for fixture in region_data.get("推荐灯具", []):
                            img_url = fixture.get("image_url")
                            if img_url and img_url not in image_urls:
                                image_urls.append(img_url)
            
            result = await self._call_doubao_image_api(
                prompt=prompt,
                image_urls=image_urls[:4],
                model_id=model_id
            )
            
            return result
            
        except Exception as e:
            return {
                "success": False,
                "error_message": f"生成失败: {str(e)}"
            }
    
    def _build_doubao_prompt(self, final_design: Dict[str, Any]) -> str:
        """
        根据最终设计方案构建豆包生图提示词
        
        Args:
            final_design: 最终设计方案
            
        Returns:
            构建好的提示词
        """
        prompt_parts = ["请帮我生成一张专业的室内灯光设计效果图。\n"]
        
        if not final_design:
            prompt_parts.append("设计一个现代简约风格的室内空间，灯光温馨舒适。\n")
            return "".join(prompt_parts)
        
        for region_name, region_data in final_design.items():
            if region_name == "项目总预算（元）":
                continue
                
            if not isinstance(region_data, dict):
                continue
            
            prompt_parts.append(f"\n【{region_name}】\n")
            
            if "照度要求(lux)" in region_data:
                prompt_parts.append(f"- 照度要求: {region_data['照度要求(lux)']} lux\n")
            
            if "设计理念" in region_data:
                prompt_parts.append(f"- 设计理念: {region_data['设计理念']}\n")
            
            if "推荐灯具" in region_data and region_data["推荐灯具"]:
                prompt_parts.append("- 推荐灯具:\n")
                for fixture in region_data["推荐灯具"]:
                    model = fixture.get("产品型号", "")
                    params = fixture.get("灯具参数", {})
                    quantity = fixture.get("灯具数量", 1)
                    
                    fixture_desc = f"  * {model}"
                    if params:
                        power = params.get("额定光源功率(瓦)")
                        cct = params.get("色温(K)")
                        cri = params.get("显色指数(RA)")
                        install = params.get("安装方式")
                        
                        param_parts = []
                        if power:
                            param_parts.append(f"{power}W")
                        if cct:
                            param_parts.append(f"{cct}K")
                        if cri:
                            param_parts.append(f"Ra{cri}")
                        if install:
                            param_parts.append(install)
                        
                        if param_parts:
                            fixture_desc += f" ({', '.join(param_parts)})"
                    
                    fixture_desc += f" x {quantity}盏\n"
                    prompt_parts.append(fixture_desc)
        
        prompt_parts.append("\n设计要求:\n")
        prompt_parts.append("1. 清晰展示灯具的布置位置和照明效果\n")
        prompt_parts.append("2. 体现灯光营造的氛围和层次感\n")
        prompt_parts.append("3. 符合现代室内设计美学，光影效果自然真实\n")
        prompt_parts.append("4. 确保照度均匀，避免眩光\n")
        prompt_parts.append("5. 展示灯具与室内装修风格的协调统一\n")
        
        return "".join(prompt_parts)
    
    async def _call_doubao_image_api(
        self,
        prompt: str,
        image_urls: List[str] = None,
        model_id: str = "doubao-seedream-3-0-t2i-250415"
    ) -> Dict[str, Any]:
        """
        调用豆包图片生成API
        
        Args:
            prompt: 生图提示词
            image_urls: 参考图片URL列表
            model_id: 模型ID
            
        Returns:
            生成结果
        """
        try:
            content = []
            
            content.append({
                "type": "text",
                "text": prompt
            })
            
            if image_urls:
                for img_url in image_urls:
                    content.append({
                        "type": "image_url",
                        "image_url": {"url": img_url}
                    })
            
            def _call_api():
                completion = self.ark_client.chat.completions.create(
                    model=model_id,
                    messages=[
                        {
                            "role": "user",
                            "content": content
                        }
                    ]
                )
                return completion
            
            completion = await asyncio.to_thread(_call_api)
            
            if completion.choices and len(completion.choices) > 0:
                message = completion.choices[0].message
                
                if hasattr(message, 'content') and message.content:
                    for item in message.content:
                        if hasattr(item, 'type') and item.type == "image_url":
                            image_url = item.image_url.url
                            
                            oss_url = await self._upload_to_oss(image_url)
                            
                            return {
                                "success": True,
                                "image_url": oss_url or image_url,
                                "original_url": image_url,
                                "generated_at": datetime.now().isoformat()
                            }
            
            return {
                "success": False,
                "error_message": "未生成图片"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error_message": f"豆包API调用失败: {str(e)}"
            }


interior_design_service = None


def get_interior_design_service() -> InteriorDesignService:
    """获取室内设计服务实例"""
    global interior_design_service
    if interior_design_service is None:
        interior_design_service = InteriorDesignService()
    return interior_design_service
