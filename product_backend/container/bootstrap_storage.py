"""Create the local all-in-one MinIO bucket and keep its policy private."""

import os

from botocore.exceptions import ClientError

from projects.upload_storage import UploadStorage


def main() -> None:
    bucket = os.environ['DJANGO_UPLOAD_BUCKET']
    endpoint = os.environ['DJANGO_UPLOAD_S3_ENDPOINT']
    client = UploadStorage(bucket, endpoint, endpoint).client(endpoint)
    try:
        client.head_bucket(Bucket=bucket)
    except ClientError as exc:
        if exc.response['ResponseMetadata']['HTTPStatusCode'] != 404:
            raise
        try:
            client.create_bucket(Bucket=bucket)
        except client.exceptions.BucketAlreadyOwnedByYou:
            pass
    try:
        client.delete_bucket_policy(Bucket=bucket)
    except ClientError as exc:
        if exc.response['Error']['Code'] != 'NoSuchBucketPolicy':
            raise


if __name__ == '__main__':
    main()
