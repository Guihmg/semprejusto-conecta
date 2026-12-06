from django.db import models


class LoginAttempt(models.Model):
    """Contadores auxiliares: sem armazenar e-mails ou endereços IP em claro."""
    key = models.CharField(max_length=64, primary_key=True)
    failures = models.PositiveIntegerField(default=0)
    last_failure = models.DateTimeField()
    locked_until = models.DateTimeField(null=True, blank=True)
