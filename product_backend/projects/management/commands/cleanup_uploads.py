from django.core.management.base import BaseCommand
from django.core.management.base import CommandError

from projects.upload_storage import StorageUnavailableError
from projects.uploads import cleanup_uploads


class Command(BaseCommand):
    help = 'Remove expired staging data and uncommitted verified objects.'

    def add_arguments(self, parser):
        parser.add_argument('--limit', type=int, default=100)

    def handle(self, *args, **options):
        if options['limit'] < 1:
            raise CommandError('Limit must be positive.')
        try:
            removed, failed = cleanup_uploads(options['limit'])
        except StorageUnavailableError as exc:
            raise CommandError('Upload storage unavailable.') from exc
        self.stdout.write(f'Cleaned {removed} upload sessions. Failed: {failed}.')
        if failed:
            raise CommandError('Failed sessions remain eligible for retry.')
