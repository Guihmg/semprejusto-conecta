import os
from datetime import time, timedelta

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from core.models import Activity, Availability, User
from core.services import save_availability


class Command(BaseCommand):
    help = "Cria contas e atividade fictícias somente em ambiente local com DEBUG=True."

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("A demonstração só pode ser criada com DEBUG=True.")
        password = os.environ.get("DEMO_PASSWORD", "")
        if len(password) < 12:
            raise CommandError("Defina DEMO_PASSWORD com pelo menos 12 caracteres.")
        try:
            validate_password(password)
        except ValidationError as exc:
            raise CommandError(" ".join(exc.messages)) from exc
        accounts = [
            ("coordenacao@example.test", "Rafael Martins", User.Role.COORDINATOR),
            ("gabriel@example.test", "Gabriel Almeida", User.Role.VOLUNTEER),
            ("lucas@example.test", "Lucas Ribeiro", User.Role.VOLUNTEER),
            ("ana@example.test", "Ana Costa", User.Role.VOLUNTEER),
        ]
        users = []
        for email, name, role in accounts:
            user, created = User.objects.get_or_create(email=email, defaults={"first_name": name, "role": role, "maior_de_16": True})
            if not created and (user.first_name != name or user.role != role or not user.maior_de_16):
                raise CommandError(f"A conta {email} já existe com outros dados; demonstração cancelada.")
            if created:
                validate_password(password, user=user)
                user.set_password(password)
                user.save(update_fields=["password"])
            users.append(user)
        today = timezone.localdate()
        days = (6 - today.weekday()) % 7 or 7
        sunday = today + timedelta(days=days)
        for user in users[1:]:
            if not Availability.objects.filter(volunteer=user, date=sunday, start_time__lte=time(9), end_time__gte=time(12)).exists():
                save_availability(Availability(volunteer=user, date=sunday, start_time=time(9), end_time=time(12)))
        Activity.objects.get_or_create(
            name="Encontro comunitário de domingo", date=sunday,
            coordinator=users[0], defaults={
                "description": "Dados fictícios para validar o fluxo de organização dos voluntários.",
                "start_time": time(9), "end_time": time(12),
                "location": "Espaço comunitário", "required_volunteers": 3,
            },
        )
        self.stdout.write(self.style.SUCCESS("Demonstração local preparada. Contas fictícias:"))
        for email, _, _ in accounts:
            self.stdout.write(email)
        self.stdout.write("Use a senha definida em DEMO_PASSWORD nas contas recém-criadas. Senhas existentes não foram alteradas.")
        self.stdout.write(f"Atividade: {sunday:%d/%m/%Y}, das 09:00 às 12:00, no Espaço comunitário.")
