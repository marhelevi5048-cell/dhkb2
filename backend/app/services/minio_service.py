import io
from datetime import timedelta
from typing import BinaryIO

from loguru import logger
from minio import Minio
from minio.error import S3Error

from app.core.config import settings


class MinioService:
    def __init__(self) -> None:
        self._client: Minio | None = None

    @property
    def client(self) -> Minio:
        if self._client is None:
            self._client = Minio(
                endpoint=settings.MINIO_ENDPOINT,
                access_key=settings.MINIO_ACCESS_KEY,
                secret_key=settings.MINIO_SECRET_KEY,
                secure=settings.MINIO_SECURE,
            )
        return self._client

    async def ensure_bucket(self) -> None:
        bucket = settings.MINIO_BUCKET_DOCUMENTS
        try:
            if not self.client.bucket_exists(bucket):
                self.client.make_bucket(bucket)
                logger.info(f"MinIO bucket 已创建: {bucket}")
            else:
                logger.info(f"MinIO bucket 已存在: {bucket}")
        except S3Error as e:
            logger.error(f"MinIO bucket 初始化失败: {e}")
            raise

    async def upload_file(
        self,
        file_obj: BinaryIO,
        object_name: str,
        content_type: str = "application/octet-stream",
        file_size: int = -1,
    ) -> str:
        """上传文件到 MinIO，返回 etag。"""
        bucket = settings.MINIO_BUCKET_DOCUMENTS
        try:
            file_obj.seek(0)
            result = self.client.put_object(
                bucket_name=bucket,
                object_name=object_name,
                data=file_obj,
                length=file_size,
                content_type=content_type,
            )
            logger.info(f"文件上传成功: {object_name} etag={result.etag}")
            return result.etag or ""
        except S3Error as e:
            logger.error(f"文件上传失败 [{object_name}]: {e}")
            raise

    async def get_presigned_url(
        self,
        object_name: str,
        expires_seconds: int | None = None,
    ) -> str:
        """获取文件预签名访问 URL。"""
        bucket = settings.MINIO_BUCKET_DOCUMENTS
        expire = expires_seconds or settings.MINIO_PRESIGNED_EXPIRE_SECONDS
        try:
            url = self.client.presigned_get_object(
                bucket_name=bucket,
                object_name=object_name,
                expires=timedelta(seconds=expire),
            )
            return url
        except S3Error as e:
            logger.error(f"生成 presigned URL 失败 [{object_name}]: {e}")
            raise

    async def delete_object(self, object_name: str) -> None:
        bucket = settings.MINIO_BUCKET_DOCUMENTS
        try:
            self.client.remove_object(bucket_name=bucket, object_name=object_name)
            logger.info(f"文件已删除: {object_name}")
        except S3Error as e:
            logger.error(f"文件删除失败 [{object_name}]: {e}")
            raise

    async def object_exists(self, object_name: str) -> bool:
        bucket = settings.MINIO_BUCKET_DOCUMENTS
        try:
            self.client.stat_object(bucket_name=bucket, object_name=object_name)
            return True
        except S3Error:
            return False

    async def stat_object(self, object_name: str) -> dict:
        bucket = settings.MINIO_BUCKET_DOCUMENTS
        try:
            stat = self.client.stat_object(bucket_name=bucket, object_name=object_name)
            return {
                "size": stat.size,
                "etag": stat.etag,
                "content_type": stat.content_type,
                "last_modified": stat.last_modified,
            }
        except S3Error as e:
            logger.error(f"获取文件信息失败 [{object_name}]: {e}")
            raise

    async def get_object_bytes(self, object_name: str) -> bytes:
        """读取 MinIO 文件内容。"""
        bucket = settings.MINIO_BUCKET_DOCUMENTS
        response = None
        try:
            response = self.client.get_object(bucket_name=bucket, object_name=object_name)
            return response.read()
        except S3Error as e:
            logger.error(f"读取文件失败 [{object_name}]: {e}")
            raise
        finally:
            if response is not None:
                response.close()
                response.release_conn()

    async def check_connection(self) -> bool:
        try:
            self.client.list_buckets()
            return True
        except Exception as e:
            logger.error(f"MinIO 连接检查失败: {e}")
            return False


minio_service = MinioService()
