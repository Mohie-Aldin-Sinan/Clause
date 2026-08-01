import boto3
from botocore.exceptions import ClientError
from app.config import settings
import uuid
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

class StorageService:
    def __init__(self):
        self.local_storage_path = Path(settings.LOCAL_STORAGE_PATH)
        self.local_storage_path.mkdir(parents=True, exist_ok=True)

        # We handle the case where endpoints/keys might be empty in local dev
        if settings.AWS_ACCESS_KEY_ID and settings.AWS_ENDPOINT_URL:
            self.s3_client = boto3.client(
                's3',
                endpoint_url=settings.AWS_ENDPOINT_URL,
                aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                region_name=settings.AWS_REGION_NAME
            )
            self.bucket_name = settings.S3_BUCKET_NAME
        else:
            self.s3_client = None
            logger.warning("AWS/R2 credentials not set. Storage service will persist files locally.")

    async def upload_file(self, file: bytes, filename: str, content_type: str = "application/pdf") -> str:
        """
        Uploads a file and returns the unique key.
        """
        unique_filename = f"{uuid.uuid4()}_{filename}"
        
        if not self.s3_client:
            local_file_path = self.local_storage_path / unique_filename
            local_file_path.write_bytes(file)
            return unique_filename
            
        try:
            # Using synchronous put_object in an async function might block,
            # but for now we wrap it simply. In a true prod setting we might use aiobotocore
            self.s3_client.put_object(
                Bucket=self.bucket_name,
                Key=unique_filename,
                Body=file,
                ContentType=content_type
            )
            return unique_filename
        except ClientError as e:
            logger.error(f"Error uploading file: {e}")
            raise Exception("Failed to upload file")

    def download_file(self, file_key: str) -> bytes:
        if not self.s3_client:
            local_file_path = self.local_storage_path / file_key
            if not local_file_path.exists():
                raise FileNotFoundError(f"Stored file not found: {file_key}")
            return local_file_path.read_bytes()
        
        try:
            response = self.s3_client.get_object(Bucket=self.bucket_name, Key=file_key)
            return response['Body'].read()
        except ClientError as e:
            logger.error(f"Error downloading file {file_key}: {e}")
            raise Exception("Failed to download file")

storage_service = StorageService()
