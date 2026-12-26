from django.core.management.base import BaseCommand, CommandError

from organization.references import stage


class Command(BaseCommand):
    help = "Compare the bundled FBR extract. Use --stage to queue it without activating any units."

    def add_arguments(self, parser):
        parser.add_argument("--stage", action="store_true")

    def handle(self, *args, **options):
        try:
            result = stage(commit=options["stage"])
        except (OSError, ValueError) as exc:
            raise CommandError(
                "Invalid or missing public pack. Previous version retained."
            ) from exc
        self.stdout.write(str(result))
