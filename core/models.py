from django.conf import settings
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Q
from django.db.models.functions import Lower
from django.utils import timezone


class UserManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Informe um e-mail.")
        email = self.normalize_email(email).strip().lower()
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", "coordenador")
        if extra_fields.get("is_staff") is not True or extra_fields.get("is_superuser") is not True:
            raise ValueError("O administrador precisa de is_staff e is_superuser.")
        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    class Role(models.TextChoices):
        COORDINATOR = "coordenador", "Coordenador"
        VOLUNTEER = "voluntario", "Voluntário"

    username = None
    email = models.EmailField("e-mail", unique=True)
    first_name = models.CharField("nome", max_length=150)
    role = models.CharField("perfil", max_length=15, choices=Role.choices, default=Role.VOLUNTEER)
    maior_de_16 = models.BooleanField("declara ter mais de 16 anos", default=False)

    objects = UserManager()
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name"]

    class Meta:
        ordering = ["first_name", "pk"]
        constraints = [
            models.CheckConstraint(condition=Q(role__in=["coordenador", "voluntario"]), name="user_valid_role"),
            models.UniqueConstraint(Lower("email"), name="user_email_case_insensitive"),
        ]

    def clean(self):
        super().clean()
        self.email = self.email.strip().lower()

    def save(self, *args, **kwargs):
        self.email = self.email.strip().lower()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.first_name or self.email


class Availability(models.Model):
    volunteer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="availabilities")
    date = models.DateField("data")
    start_time = models.TimeField("horário inicial")
    end_time = models.TimeField("horário final")

    class Meta:
        ordering = ["date", "start_time", "pk"]
        verbose_name = "disponibilidade"
        verbose_name_plural = "disponibilidades"
        indexes = [models.Index(fields=["date", "volunteer"], name="availability_date_user")]
        constraints = [
            models.CheckConstraint(condition=Q(end_time__gt=F("start_time")), name="availability_valid_interval"),
            models.UniqueConstraint(fields=["volunteer", "date", "start_time", "end_time"], name="availability_unique_interval"),
        ]

    def clean(self):
        super().clean()
        errors = {}
        if self.date and self.date < timezone.localdate():
            errors["date"] = "Escolha a data de hoje ou uma data futura."
        if self.start_time and self.end_time and self.end_time <= self.start_time:
            errors["end_time"] = "O horário final deve ser posterior ao inicial."
        if self.volunteer_id:
            if self.volunteer.role != User.Role.VOLUNTEER:
                errors["__all__"] = "A disponibilidade deve pertencer a um voluntário."
            if self.date and self.start_time and self.end_time:
                overlaps = Availability.objects.filter(
                    volunteer_id=self.volunteer_id, date=self.date,
                    start_time__lt=self.end_time, end_time__gt=self.start_time,
                ).exclude(pk=self.pk)
                if overlaps.exists():
                    errors["start_time"] = "Já existe uma disponibilidade sobreposta a esse período."
        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return f"{self.volunteer} — {self.date:%d/%m/%Y}, {self.start_time:%H:%M}–{self.end_time:%H:%M}"


class Activity(models.Model):
    class Status(models.TextChoices):
        PLANNED = "planejada", "Planejada"
        PUBLISHED = "publicada", "Publicada"
        COMPLETED = "concluida", "Concluída"
        CANCELLED = "cancelada", "Cancelada"

    name = models.CharField("nome", max_length=160)
    description = models.TextField("descrição", blank=True, max_length=2000)
    date = models.DateField("data")
    start_time = models.TimeField("horário inicial")
    end_time = models.TimeField("horário final")
    location = models.CharField("local", max_length=200)
    required_volunteers = models.PositiveIntegerField("vagas", validators=[MinValueValidator(3)])
    status = models.CharField("situação", max_length=12, choices=Status.choices, default=Status.PLANNED)
    coordinator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="activities")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["date", "start_time", "pk"]
        verbose_name = "atividade"
        verbose_name_plural = "atividades"
        indexes = [models.Index(fields=["date", "status"], name="activity_date_status")]
        constraints = [
            models.CheckConstraint(condition=Q(end_time__gt=F("start_time")), name="activity_valid_interval"),
            models.CheckConstraint(condition=Q(required_volunteers__gte=3), name="activity_at_least_three_slots"),
            models.CheckConstraint(condition=Q(status__in=["planejada", "publicada", "concluida", "cancelada"]), name="activity_valid_status"),
        ]

    def clean(self):
        super().clean()
        errors = {}
        if self._state.adding and self.date and self.date < timezone.localdate():
            errors["date"] = "Cadastre uma atividade na data de hoje ou em uma data futura."
        if self.start_time and self.end_time and self.end_time <= self.start_time:
            errors["end_time"] = "O horário final deve ser posterior ao inicial."
        if self.coordinator_id and (self.coordinator.role != User.Role.COORDINATOR or not self.coordinator.is_active):
            errors["coordinator"] = "O responsável deve ser um coordenador ativo."
        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return f"{self.name} — {self.date:%d/%m/%Y}"


class Assignment(models.Model):
    activity = models.ForeignKey(Activity, on_delete=models.CASCADE, related_name="assignments")
    volunteer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="assignments")
    responsibility = models.CharField("responsabilidade", max_length=180, default="Atividades e organização do lanche")

    class Meta:
        ordering = ["volunteer__first_name", "pk"]
        verbose_name = "atribuição de escala"
        verbose_name_plural = "atribuições de escala"
        constraints = [models.UniqueConstraint(fields=["activity", "volunteer"], name="assignment_unique_volunteer")]

    def clean(self):
        super().clean()
        if not self.activity_id or not self.volunteer_id:
            return
        from .services import _validate_assignment
        _validate_assignment(self.activity, self.volunteer, exclude_assignment=self.pk)

    def __str__(self):
        return f"{self.volunteer} — {self.activity.name}"
