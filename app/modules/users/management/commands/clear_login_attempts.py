from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from modules.users.models import LoginAttempt


class Command(BaseCommand):
    help = 'Очистка старых попыток входа и регистрационных логов (старше 30 дней)'

    def handle(self, *args, **kwargs):
        threshold = timezone.now() - timedelta(days=30)
        deleted_count, _ = LoginAttempt.objects.filter(created_at__lt=threshold).delete()
        self.stdout.write(
            self.style.SUCCESS(f'Успешно удалено {deleted_count} старых записей из LoginAttempt.')
        )
