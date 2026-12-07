from datetime import timedelta
from ipaddress import ip_address
from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from django.utils.crypto import salted_hmac
from .models import LoginAttempt


def keys_for(request, email):
    origin = request.META.get('REMOTE_ADDR', 'unknown')
    # O ingress do Render acrescenta o IP real à direita. Ignorar valores enviados à esquerda.
    # Fora dessa implantação controlada, conservar o endereço fornecido pelo servidor WSGI.
    if getattr(settings, 'ON_RENDER', False):
        forwarded = request.META.get('HTTP_X_FORWARDED_FOR', '').split(',')[-1].strip()
        try:
            origin = str(ip_address(forwarded))
        except ValueError:
            pass
    return [salted_hmac('login-throttle', value, algorithm='sha256').hexdigest()
            for value in ('account:' + email.strip().casefold(), 'origin:' + origin)]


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
