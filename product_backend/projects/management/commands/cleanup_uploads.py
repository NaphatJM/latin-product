from django.core.management.base import BaseCommand
from django.core.management.base import CommandError

from projects.mock_photo import cleanup_unpublished_shells
from projects.upload_storage import StorageUnavailableError
from projects.uploads import cleanup_source_photos
from projects.uploads import cleanup_uploads


class Command(BaseCommand):
    help = 'Remove expired staging and post-job source files.'

    def add_arguments(self, parser):
        parser.add_argument('--limit', type=int, default=100)

    def handle(self, *args, **options):
        if options['limit'] < 1:
            raise CommandError('Limit must be positive.')
        try:
            removed, failed = cleanup_uploads(options['limit'])
            source_removed, source_failed = cleanup_source_photos(options['limit'])
            shell_removed, shell_failed = cleanup_unpublished_shells(options['limit'])
        except StorageUnavailableError as exc:
            raise CommandError('Upload storage unavailable.') from exc
        self.stdout.write(f'Cleaned {removed} upload sessions. Failed: {failed}.')
        self.stdout.write(f'Expired {source_removed} post-job source files. Failed: {source_failed}.')
        self.stdout.write(f'Reconciled {shell_removed} unpublished Mock shells. Failed: {shell_failed}.')
        if failed or source_failed or shell_failed:
            raise CommandError('Failed sessions remain eligible for retry.')
