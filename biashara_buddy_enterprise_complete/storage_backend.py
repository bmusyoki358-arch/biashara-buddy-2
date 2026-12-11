"""Local and S3-compatible public image storage for Biashara Buddy."""
import os
from pathlib import Path
from urllib.parse import quote

class ImageStorage:
    def __init__(self, local_dir):
        self.local_dir = Path(local_dir)
        self.bucket = os.getenv("S3_BUCKET", "").strip()
        self.public_base = os.getenv("S3_PUBLIC_BASE_URL", "").rstrip("/")
        self.endpoint = os.getenv("S3_ENDPOINT_URL", "").strip() or None
        self.region = os.getenv("S3_REGION", "us-east-1")
        self.client = None
        if self.bucket:
            if not self.public_base:
                raise RuntimeError("S3_PUBLIC_BASE_URL is required when S3_BUCKET is configured.")
            try:
                import boto3
            except ImportError as exc:
                raise RuntimeError("Install boto3 to use S3-compatible image storage.") from exc
            self.client = boto3.client("s3", endpoint_url=self.endpoint, region_name=self.region)

    @property
    def cloud_enabled(self):
        return self.client is not None

    def save(self, filename, fileobj, content_type):
        if self.cloud_enabled:
            key = f"biashara-buddy/{filename}"
            self.client.upload_fileobj(fileobj, self.bucket, key, ExtraArgs={"ContentType": content_type, "CacheControl": "public, max-age=86400"})
            return f"{self.public_base}/{quote(key)}"
        self.local_dir.mkdir(parents=True, exist_ok=True)
        fileobj.save(self.local_dir / filename)
        return f"/uploads/{filename}"

    def health(self):
        if not self.cloud_enabled:
            return {"backend": "local", "configured": True}
        try:
            self.client.head_bucket(Bucket=self.bucket)
            return {"backend": "s3", "configured": True}
        except Exception:
            return {"backend": "s3", "configured": True, "reachable": False}
