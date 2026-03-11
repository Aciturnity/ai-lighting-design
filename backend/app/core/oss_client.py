"""
阿里云OSS客户端
"""

import os
import uuid
from typing import Optional, Tuple
from datetime import datetime
from PIL import Image
import io

import oss2
from oss2.exceptions import OssError

try:
    from backend.app.config.settings import settings
except ModuleNotFoundError:
    from app.config.settings import settings

class OSSClient:
    """阿里云OSS客户端"""

    def __init__(self):
        """初始化OSS客户端"""
        self.auth = oss2.Auth(
            settings.OSS_ACCESS_KEY_ID,
            settings.OSS_ACCESS_KEY_SECRET
        )
        self.bucket = oss2.Bucket(
            self.auth,
            settings.OSS_ENDPOINT,
            settings.OSS_BUCKET_NAME
        )
        self.base_url = settings.OSS_BASE_URL

    def generate_unique_filename(self, original_filename: str, directory: str = "") -> str:
        """
        生成唯一文件名

        Args:
            original_filename: 原始文件名
            directory: 目录前缀

        Returns:
            str: 唯一文件名
        """
        file_ext = os.path.splitext(original_filename)[1]
        unique_name = f"{uuid.uuid4().hex}{file_ext}"

        if directory:
            return f"{directory}{unique_name}"
        return unique_name

    def _ext_from_content_type(self, content_type: Optional[str]) -> str:
        ct = (content_type or "").lower()
        if "image/jpeg" in ct or "/jpg" in ct:
            return ".jpg"
        if "image/png" in ct:
            return ".png"
        if "image/webp" in ct:
            return ".webp"
        if "image/gif" in ct:
            return ".gif"
        if "image/bmp" in ct:
            return ".bmp"
        return ".jpg"

    def upload_file(
        self,
        file_data: bytes,
        file_path: str,
        content_type: Optional[str] = None
    ) -> bool:
        """
        上传文件到OSS

        Args:
            file_data: 文件数据
            file_path: 文件路径
            content_type: 文件类型

        Returns:
            bool: 是否上传成功
        """
        try:
            # 设置文件类型
            headers = {}
            if content_type:
                headers['Content-Type'] = content_type

            # 上传文件
            result = self.bucket.put_object(
                file_path,
                file_data,
                headers=headers
            )

            return result.status == 200

        except OssError as e:
            print(f"OSS上传失败: {e}")
            return False

    def generate_thumbnail(
        self,
        original_image_data: bytes,
        thumbnail_size: Tuple[int, int] = (300, 300),
        quality: int = 85
    ) -> bytes:
        """
        生成缩略图

        Args:
            original_image_data: 原始图片数据
            thumbnail_size: 缩略图尺寸
            quality: 图片质量

        Returns:
            bytes: 缩略图数据
        """
        try:
            # 打开图片
            image = Image.open(io.BytesIO(original_image_data))

            # 转换为RGB模式（处理RGBA模式）
            if image.mode in ('RGBA', 'LA', 'P'):
                image = image.convert('RGB')

            # 计算缩略图尺寸（保持宽高比）
            image.thumbnail(thumbnail_size, Image.Resampling.LANCZOS)

            # 创建新的白色背景图片
            if image.size[0] != thumbnail_size[0] or image.size[1] != thumbnail_size[1]:
                thumb = Image.new('RGB', thumbnail_size, (255, 255, 255))

                # 计算居中位置
                offset = (
                    (thumbnail_size[0] - image.size[0]) // 2,
                    (thumbnail_size[1] - image.size[1]) // 2
                )
                thumb.paste(image, offset)
                image = thumb

            # 保存缩略图
            thumb_io = io.BytesIO()
            image.save(thumb_io, format='JPEG', quality=quality, optimize=True)
            return thumb_io.getvalue()

        except Exception as e:
            print(f"生成缩略图失败: {e}")
            return original_image_data

    def upload_image_with_thumbnail(
        self,
        original_image_data: bytes,
        original_filename: str,
        directory: str = ""
    ) -> Tuple[bool, str, Optional[str]]:
        """
        上传图片并生成缩略图

        Args:
            original_image_data: 原始图片数据
            original_filename: 原始文件名
            directory: 目录前缀

        Returns:
            Tuple[bool, str, Optional[str]]: (是否成功, 文件路径, 缩略图路径)
        """
        try:
            # 生成唯一文件名
            file_path = self.generate_unique_filename(original_filename, directory)
            thumbnail_path = self.generate_unique_filename(
                original_filename,
                settings.OSS_THUMBNAILS_DIR
            )

            # 生成缩略图
            thumbnail_data = self.generate_thumbnail(original_image_data)

            # 上传原图
            original_success = self.upload_file(
                original_image_data,
                file_path,
                content_type=self._get_content_type(original_filename)
            )

            # 上传缩略图
            thumbnail_success = self.upload_file(
                thumbnail_data,
                thumbnail_path,
                content_type='image/jpeg'
            )

            if original_success and thumbnail_success:
                return True, file_path, thumbnail_path
            else:
                return False, "", None

        except Exception as e:
            print(f"上传图片失败: {e}")
            return False, "", None

    def upload_image_bytes_with_thumbnail(
        self,
        original_image_data: bytes,
        content_type: Optional[str] = 'image/jpeg',
        directory: str = ""
    ) -> Tuple[bool, str, Optional[str]]:
        try:
            file_ext = self._ext_from_content_type(content_type)
            filename = f"{uuid.uuid4().hex}{file_ext}"
            file_path = f"{directory}{filename}" if directory else filename
            thumbnail_path = self.generate_unique_filename("thumb.jpg", settings.OSS_THUMBNAILS_DIR)

            thumbnail_data = self.generate_thumbnail(original_image_data)

            original_success = self.upload_file(
                original_image_data,
                file_path,
                content_type=content_type,
            )

            thumbnail_success = self.upload_file(
                thumbnail_data,
                thumbnail_path,
                content_type=content_type
            )

            if original_success and thumbnail_success:
                return True, file_path, thumbnail_path
            else:
                return False, "", None
        except Exception as e:
            print(f"上传图片失败: {e}")
            return False, "", None

    def delete_file(self, file_path: str) -> bool:
        """
        删除OSS文件

        Args:
            file_path: 文件路径

        Returns:
            bool: 是否删除成功
        """
        try:
            result = self.bucket.delete_object(file_path)
            return result.status == 204

        except OssError as e:
            print(f"删除OSS文件失败: {e}")
            return False

    def get_file_url(self, file_path: str) -> str:
        """
        获取文件URL

        Args:
            file_path: 文件路径

        Returns:
            str: 文件URL
        """
        return f"{self.base_url}/{file_path}"

    def _get_content_type(self, filename: str) -> str:
        """
        根据文件名获取Content-Type

        Args:
            filename: 文件名

        Returns:
            str: Content-Type
        """
        ext = os.path.splitext(filename)[1].lower()
        content_types = {
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.png': 'image/png',
            '.gif': 'image/gif',
            '.webp': 'image/webp',
            '.bmp': 'image/bmp',
        }
        return content_types.get(ext, 'application/octet-stream')

# 创建OSS客户端实例
oss_client = OSSClient()
