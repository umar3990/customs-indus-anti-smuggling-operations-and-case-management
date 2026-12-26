from django.conf import settings
from django.contrib.auth.signals import user_logged_in
from django.db import models
from django.dispatch import receiver
from django.utils import timezone


class AccessState(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    generation = models.PositiveBigIntegerField(default=0)
    temporary = models.BooleanField(default=False)

    def __str__(self):
        return str(self.user)


@receiver(user_logged_in)
def start_session(sender, request, user, **kwargs):
    state, _ = AccessState.objects.get_or_create(user=user)
    request.session["generation"] = state.generation
    request.session["last_activity"] = timezone.now().timestamp()
