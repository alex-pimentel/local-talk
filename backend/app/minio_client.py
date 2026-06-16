"""
MinIO client for persistent audio file storage.
Uses S3-compatible API for upload and retrieval.
"""

import logging
import os
import tempfile
import time
import uuid

from .config import settings

log = logging.getLogger("localtalk")

_client = None


def _get_client():
    global _client
    if _client is None:
        try:
            from minio import Minio

            _client = Minio(
                settings.minio_endpoint.replace("http://", "").replace("https://", ""),
                access_key=settings.minio_access_key,
                secret_key=settings.minio_secret_key,
                secure=settings.minio_endpoint.startswith("https"),
            )
            if not _client.bucket_exists(settings.minio_bucket):
                _client.make_bucket(settings.minio_bucket)
                log.info("created MinIO bucket: %s", settings.minio_bucket)
            log.info("MinIO client ready — %s/%s", settings.minio_endpoint, settings.minio_bucket)
        except Exception as e:
            log.warning("MinIO not available, falling back to local storage: %s", e)
            os.makedirs(settings.minio_bucket, exist_ok=True)
            return None
    return _client


def upload_audio(file_path: str) -> str | None:
    client = _get_client()
    audio_id = f"{uuid.uuid4().hex}_{int(time.time())}"
    object_name = f"audio/{audio_id}.wav"

    if client:
        try:
            client.fput_object(settings.minio_bucket, object_name, file_path)
            log.info("uploaded audio to MinIO: %s", object_name)
            return audio_id
        except Exception as e:
            log.warning("MinIO upload failed, using local fallback: %s", e)

    local_dir = settings.minio_bucket
    os.makedirs(local_dir, exist_ok=True)
    dest = os.path.join(local_dir, f"{audio_id}.wav")
    import shutil

    shutil.copy2(file_path, dest)
    log.info("saved audio locally: %s", dest)
    return audio_id


def get_audio(audio_id: str) -> str | None:
    client = _get_client()
    object_name = f"audio/{audio_id}.wav"

    if client:
        try:
            tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".wav")  # noqa: SIM115
            client.fget_object(settings.minio_bucket, object_name, tmp.name)
            return tmp.name
        except Exception as e:
            log.warning("MinIO download failed, checking local storage: %s", e)

    local_path = os.path.join(settings.minio_bucket, f"{audio_id}.wav")
    if os.path.exists(local_path):
        return local_path

    return None
