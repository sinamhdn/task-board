import uuid
from fileinput import filename
from io import BytesIO
from pathlib import Path
from pickletools import optimize

import boto3
from app.settings import settings
from fastapi import UploadFile
from PIL import Image, ImageOps


def upload_profile_images_to_s3(file: UploadFile) -> str | None:
    """
    Uploads a file to S3 and returns its public URL.
    """
    s3_client = boto3.client(
        "s3",
        endpoint_url=settings.s3_endpoint_url,
        aws_access_key_id=settings.s3_access_key_id,
        aws_secret_access_key=settings.s3_secret_access_key,
        region_name="eu-east-1",
    )
    try:
        if file.filename is None:
            return None
        file_extension = file.filename.split(".")[-1]
        unique_filename = f"{uuid.uuid4()}.{file_extension}"
        s3_client.upload_fileobj(
            file.file,
            settings.s3_bucket_name,
            unique_filename,
            ExtraArgs={
                "ContentType": file.content_type,
                "ACL": "public-read",  # Set the file to be publicly readable
            },
        )
        return f"{settings.s3_public_url}/{unique_filename}"
    except Exception as e:
        print(f"Error uploading to S3: {e}")
        raise


def _process_image(source, path: Path) -> str:
    with Image.open(source) as original:
        img = ImageOps.exif_transpose(original)
        img = ImageOps.fit(img, (300, 300), method=Image.Resampling.LANCZOS)
        if img.mode in ("RGBA", "LA", "P"):
            img = img.convert("RGB")
        filename = f"{uuid.uuid4().hex}.jpg"
        filepath = path / filename
        path.mkdir(parents=True, exist_ok=True)
        img.save(filepath, "JPEG", quality=85, optimize=True)
    return filename


def save_profile_image_bytes(
    file: bytes, path: Path = Path("media/profile_pics")
) -> str:
    return _process_image(BytesIO(file), path)


def save_profile_image_upload_file(
    file: UploadFile, path: Path = Path("media/profile_pics")
) -> str:
    file.file.seek(0)  # defensively ensure we're at the start
    return _process_image(file.file, path)


def delete_profile_image(
    filename: str | None, path: Path = Path("media/profile_pics")
) -> None:
    if filename is None:
        return
    filepath = path / filename
    if filepath.exists():
        filepath.unlink()
