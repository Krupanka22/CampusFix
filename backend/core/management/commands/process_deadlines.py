import time
from django.core.management.base import BaseCommand
from django.db import close_old_connections, DatabaseError
from core.services import monitor_deadlines


class Command(BaseCommand):
    help = "Create approaching/overdue SLA alerts, optionally continuously"

    def add_arguments(self, parser):
        parser.add_argument("--watch", action="store_true")
        parser.add_argument("--interval", type=int, default=60)

    def handle(self, *args, **options):
        try:
            while True:
                close_old_connections()
                try:
                    count = monitor_deadlines()
                    self.stdout.write(f"Created {count} SLA alerts.")
                    self.stdout.flush()
                except DatabaseError:
                    if not options["watch"]:
                        raise
                    self.stderr.write(
                        "SLA database scan failed; retrying on the next interval."
                    )
                if not options["watch"]:
                    break
                time.sleep(max(5, options["interval"]))
        except KeyboardInterrupt:
            pass
