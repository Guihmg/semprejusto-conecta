from datetime import timedelta
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from django.utils.crypto import salted_hmac
from .models import LoginAttempt


def keys_for(request, email):
    # REMOTE_ADDR vem do servidor. Cabeçalhos de proxy não são confiados automaticamente.
    return [salted_hmac('login-throttle', value, algorithm='sha256').hexdigest()
            for value in ('account:' + email.strip().casefold(), 'origin:' + request.META.get('REMOTE_ADDR', 'unknown'))]


def is_locked(keys):
    return LoginAttempt.objects.filter(key__in=keys, locked_until__gt=timezone.now()).exists()


@transaction.atomic
def record_failure(keys):
    now = timezone.now()
    LoginAttempt.objects.filter(last_failure__lt=now - timedelta(days=1)).delete()
    for key in keys:
        attempt, _ = LoginAttempt.objects.get_or_create(key=key, defaults={'last_failure': now})
        if attempt.locked_until and attempt.locked_until <= now:
            attempt.failures = 0
            attempt.locked_until = None
            attempt.save(update_fields=['failures', 'locked_until'])
        LoginAttempt.objects.filter(pk=key).update(failures=F('failures') + 1, last_failure=now)
        attempt.refresh_from_db()
        if attempt.failures >= 5:
            LoginAttempt.objects.filter(pk=key).update(locked_until=now + timedelta(minutes=15))


def clear_failures(keys):
    LoginAttempt.objects.filter(key__in=keys).delete()
