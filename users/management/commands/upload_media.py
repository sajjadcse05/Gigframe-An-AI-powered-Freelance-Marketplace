from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = (
        "Copies everything in the local media/ folder to the cloud storage "
        "bucket (Supabase), keeping the same file names so existing database "
        "records still point to the right files."
    )

    def handle(self, *args, **options):
        if not getattr(settings, "AWS_STORAGE_BUCKET_NAME", None):
            raise CommandError("Cloud storage isn't configured: set AWS_STORAGE_BUCKET_NAME and the other AWS_* values in .env first.")

        media_root = Path(settings.MEDIA_ROOT)
        files = [p for p in media_root.rglob("*") if p.is_file()]
        uploaded = skipped = 0
        failed = []
        for path in files:
            name = path.relative_to(media_root).as_posix()
            if default_storage.exists(name):
                skipped += 1
                continue
            try:
                with path.open("rb") as fh:
                    default_storage.save(name, File(fh))
            except Exception as exc:  # e.g. file bigger than the bucket's size limit
                failed.append(name)
                self.stderr.write(f"FAILED {name}: {exc}")
                continue
            uploaded += 1
            self.stdout.write(f"uploaded {name}")
        self.stdout.write(self.style.SUCCESS(f"Done: {uploaded} uploaded, {skipped} already there, {len(failed)} failed."))
        for name in failed:
            self.stdout.write(f"  not uploaded: {name}")
