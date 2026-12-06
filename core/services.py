"""Regras do fluxo de disponibilidades e escalas, compartilhadas pelas interfaces."""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Count, Q

from .models import Activity, Assignment, Availability, User


LIVE_STATUSES = [Activity.Status.PLANNED, Activity.Status.PUBLISHED]


def _has_full_availability(activity, volunteer):
    return Availability.objects.filter(
        volunteer=volunteer, date=activity.date,
        start_time__lte=activity.start_time, end_time__gte=activity.end_time,
    ).exists()


def _conflicting_assignments(activity, volunteer):
    return Assignment.objects.filter(
        volunteer=volunteer, activity__date=activity.date,
        activity__status__in=LIVE_STATUSES,
        activity__start_time__lt=activity.end_time,
        activity__end_time__gt=activity.start_time,
    ).exclude(activity_id=activity.pk)


def eligible_volunteers(activity):
    """Lista apenas voluntários que cobrem integralmente o período da atividade."""
    conflicts = Assignment.objects.filter(
        activity__date=activity.date, activity__status__in=LIVE_STATUSES,
        activity__start_time__lt=activity.end_time,
        activity__end_time__gt=activity.start_time,
    ).exclude(activity_id=activity.pk).values("volunteer_id")
    return User.objects.filter(
        is_active=True, role=User.Role.VOLUNTEER, maior_de_16=True,
        availabilities__date=activity.date,
        availabilities__start_time__lte=activity.start_time,
        availabilities__end_time__gte=activity.end_time,
    ).exclude(pk__in=conflicts).distinct()


def _validate_assignment(activity, volunteer, exclude_assignment=None):
    if activity.status not in LIVE_STATUSES:
        raise ValidationError("Atividades canceladas ou concluídas não podem receber voluntários.")
    if not volunteer.is_active or volunteer.role != User.Role.VOLUNTEER or not volunteer.maior_de_16:
        raise ValidationError("Selecione um voluntário ativo com declaração de idade válida.")
    if not _has_full_availability(activity, volunteer):
        raise ValidationError(f"{volunteer}: a disponibilidade não cobre todo o horário da atividade.")
    if _conflicting_assignments(activity, volunteer).exists():
        raise ValidationError(f"{volunteer}: existe conflito com outra escala.")
    others = activity.assignments.exclude(pk=exclude_assignment)
    if others.filter(volunteer=volunteer).exists():
        raise ValidationError("Esse voluntário já participa da escala.")
    if others.count() >= activity.required_volunteers:
        raise ValidationError("O limite de vagas desta atividade foi atingido.")


@transaction.atomic
def set_team(activity, volunteer_ids, responsibilities=None):
    activity = Activity.objects.select_for_update().get(pk=activity.pk)
    if activity.status != Activity.Status.PLANNED:
        raise ValidationError("Reabra a atividade antes de alterar a escala publicada.")
    try:
        ids = [int(value) for value in volunteer_ids]
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValidationError("A seleção de voluntários é inválida.") from exc
    if len(ids) != len(set(ids)):
        raise ValidationError("Não inclua o mesmo voluntário mais de uma vez.")
    if len(ids) > activity.required_volunteers:
        raise ValidationError("A quantidade selecionada ultrapassa o limite de vagas.")
    volunteers = {user.pk: user for user in User.objects.select_for_update().filter(pk__in=ids).order_by("pk")}
    if len(volunteers) != len(ids):
        raise ValidationError("Um dos voluntários selecionados não existe.")
    for volunteer in volunteers.values():
        if not volunteer.is_active or volunteer.role != User.Role.VOLUNTEER or not volunteer.maior_de_16:
            raise ValidationError("Selecione apenas voluntários ativos com declaração de idade válida.")
        if not _has_full_availability(activity, volunteer):
            raise ValidationError(f"{volunteer}: a disponibilidade não cobre todo o período.")
        if _conflicting_assignments(activity, volunteer).exists():
            raise ValidationError(f"{volunteer}: existe conflito com outra escala.")
    # Exclusão e recriação acontecem na mesma transação: qualquer erro preserva a equipe anterior.
    activity.assignments.all().delete()
    assignments = []
    responsibilities = responsibilities or {}
    for volunteer_id in ids:
        default = Assignment._meta.get_field("responsibility").get_default()
        responsibility = responsibilities.get(volunteer_id, responsibilities.get(str(volunteer_id), default))
        if responsibility is None:
            responsibility = default
        if not isinstance(responsibility, str):
            raise ValidationError("Informe a responsabilidade como texto.")
        responsibility = responsibility.strip() or default
        if "<" in responsibility or ">" in responsibility:
            raise ValidationError("Use somente texto, sem marcações HTML, na responsabilidade.")
        assignment = Assignment(activity=activity, volunteer=volunteers[volunteer_id], responsibility=responsibility)
        assignment.full_clean()
        assignment.save()
        assignments.append(assignment)
    return assignments


def suggest_team(activity):
    """Sugere por menor carga de escalas vigentes; o coordenador confirma a escolha."""
    return list(eligible_volunteers(activity).annotate(
        current_load=Count("assignments", filter=Q(assignments__activity__status__in=LIVE_STATUSES), distinct=True),
    ).order_by("current_load", "first_name", "pk")[:activity.required_volunteers])


@transaction.atomic
def publish_activity(activity):
    locked = Activity.objects.select_for_update().get(pk=activity.pk)
    if locked.status != Activity.Status.PLANNED:
        raise ValidationError("Somente uma atividade planejada pode ser publicada.")
    assignments = list(locked.assignments.select_related("volunteer"))
    if len(assignments) < 3:
        raise ValidationError("A escala precisa de pelo menos três voluntários antes da publicação.")
    if len(assignments) > locked.required_volunteers:
        raise ValidationError("A escala ultrapassa o limite de vagas.")
    volunteers = {user.pk: user for user in User.objects.select_for_update().filter(
        pk__in=[item.volunteer_id for item in assignments],
    ).order_by("pk")}
    for assignment in assignments:
        _validate_assignment(locked, volunteers[assignment.volunteer_id], exclude_assignment=assignment.pk)
    locked.status = Activity.Status.PUBLISHED
    locked.save(update_fields=["status"])
    activity.status = locked.status
    return locked


@transaction.atomic
def reopen_activity(activity):
    locked = Activity.objects.select_for_update().get(pk=activity.pk)
    if locked.status != Activity.Status.PUBLISHED:
        raise ValidationError("Somente uma atividade publicada pode ser reaberta.")
    locked.status = Activity.Status.PLANNED
    locked.save(update_fields=["status"])
    activity.status = locked.status
    return locked


def _check_preserved_assignments(volunteer_id):
    for assignment in Assignment.objects.filter(
        volunteer_id=volunteer_id, activity__status__in=LIVE_STATUSES,
    ).select_related("activity", "volunteer"):
        if not _has_full_availability(assignment.activity, assignment.volunteer):
            raise ValidationError("Essa alteração deixaria uma escala sem disponibilidade. Peça à coordenação para ajustar a escala primeiro.")


@transaction.atomic
def save_availability(availability):
    availability.volunteer = User.objects.select_for_update().get(pk=availability.volunteer_id)
    original_volunteer = None
    if availability.pk:
        original = Availability.objects.select_for_update().get(pk=availability.pk)
        original_volunteer = original.volunteer_id
        if original_volunteer != availability.volunteer_id:
            raise ValidationError("Não é permitido transferir uma disponibilidade para outro usuário.")
    availability.full_clean()
    availability.save()
    _check_preserved_assignments(availability.volunteer_id)
    return availability


@transaction.atomic
def delete_availability(availability):
    User.objects.select_for_update().get(pk=availability.volunteer_id)
    locked = Availability.objects.select_for_update().get(pk=availability.pk)
    volunteer_id = locked.volunteer_id
    locked.delete()
    _check_preserved_assignments(volunteer_id)
