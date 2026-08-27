"""Thin S3-compatible (MinIO) storage wrapper. boto3 is sync — every call
here is wrapped in run_in_threadpool by callers so it doesn't block the
event loop; that's an acceptable trade for how infrequently exports run
(report generation, not a hot request path).
"""
import boto3
from botocore.client import Config
from botocore.exceptions import ClientError

from digitwin.config import get_settings


def _client(endpoint_url: str | None = None):
    settings = get_settings()
    return boto3.client(
        "s3",
        endpoint_url=endpoint_url or settings.s3_endpoint_url,
        aws_access_key_id=settings.s3_access_key,
        aws_secret_access_key=settings.s3_secret_key,
        config=Config(signature_version="s3v4"),
        region_name="us-east-1",
    )


def ensure_bucket() -> None:
    settings = get_settings()
    client = _client()
    try:
        client.head_bucket(Bucket=settings.s3_bucket)
    except ClientError:
        client.create_bucket(Bucket=settings.s3_bucket)


def upload_bytes(key: str, data: bytes, content_type: str) -> str:
    """Uploads `data` under `key` and returns a presigned GET URL (valid 1
    hour) — real storage, not a fabricated path. Bucket is created on
    first use since MinIO doesn't pre-provision one. The upload itself
    goes through the internal docker-network endpoint; the URL is signed
    against the public one so it's actually openable from a browser.
    """
    settings = get_settings()
    ensure_bucket()
    _client().put_object(Bucket=settings.s3_bucket, Key=key, Body=data, ContentType=content_type)
    return _client(endpoint_url=settings.s3_public_url).generate_presigned_url(
        "get_object", Params={"Bucket": settings.s3_bucket, "Key": key}, ExpiresIn=3600
    )
