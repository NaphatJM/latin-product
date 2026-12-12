from dataclasses import dataclass

import boto3  # type: ignore[import-untyped]
from botocore.config import Config  # type: ignore[import-untyped]
from botocore.exceptions import BotoCoreError  # type: ignore[import-untyped]
from botocore.exceptions import ClientError
from django.conf import settings


class StorageUnavailableError(Exception):
    pass


class ObjectMissingError(Exception):
    pass


@dataclass
class UploadStorage:
    bucket: str
    endpoint: str
    public_endpoint: str

    def client(self, endpoint: str):
        return boto3.client(
            's3',
            endpoint_url=endpoint,
            config=Config(
                signature_version='s3v4',
                s3={'addressing_style': 'path'},
                connect_timeout=3,
                read_timeout=10,
                retries={'total_max_attempts': 2},
            ),
        )

    def sign(self, method: str, key: str, ttl: int, **headers) -> str:
        try:
            return self.client(self.public_endpoint).generate_presigned_url(
                method,
                Params={'Bucket': self.bucket, 'Key': key, **headers},
                ExpiresIn=ttl,
            )
        except (BotoCoreError, ClientError) as exc:
            raise StorageUnavailableError from exc

    def read(self, key: str, limit: int) -> bytes:
        try:
            obj = self.client(self.endpoint).get_object(Bucket=self.bucket, Key=key)
            with obj['Body'] as stream:
                return stream.read(limit)
        except ClientError as exc:
            if exc.response.get('ResponseMetadata', {}).get('HTTPStatusCode') == 404:
                raise ObjectMissingError from exc
            raise StorageUnavailableError from exc
        except BotoCoreError as exc:
            raise StorageUnavailableError from exc

    def freeze(self, key: str, data: bytes, media_type: str) -> None:
        try:
            self.client(self.endpoint).put_object(
                Bucket=self.bucket,
                Key=key,
                Body=data,
                ContentType=media_type,
                IfNoneMatch='*',
            )
        except ClientError as exc:
            if exc.response.get('ResponseMetadata', {}).get('HTTPStatusCode') == 412:
                # A previous request may have written the object before its DB commit.
                if self.read(key, len(data) + 1) == data:
                    return
            raise StorageUnavailableError from exc
        except BotoCoreError as exc:
            raise StorageUnavailableError from exc

    def delete(self, key: str) -> None:
        try:
            self.client(self.endpoint).delete_object(Bucket=self.bucket, Key=key)
        except (BotoCoreError, ClientError) as exc:
            raise StorageUnavailableError from exc


def storage() -> UploadStorage:
    bucket, endpoint, public_endpoint = settings.UPLOAD_STORAGE
    if not bucket or not endpoint or not public_endpoint:
        raise StorageUnavailableError
    return UploadStorage(bucket, endpoint, public_endpoint)
