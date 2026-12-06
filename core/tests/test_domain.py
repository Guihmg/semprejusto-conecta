from datetime import time, timedelta
from io import StringIO
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.core.management.base import CommandError
from django.contrib import admin
from django.contrib.auth.models import Permission
from django.db import IntegrityError, transaction
from django.test import RequestFactory, TestCase, override_settings
from django.utils import timezone

from core.models import Activity, Assignment, Availability, User
from core.admin import AccountAdmin
from core.services import (
    delete_availability, eligible_volunteers, publish_activity, reopen_activity,
    save_availability, set_team, suggest_team,
)


class DomainTests(TestCase):
    def setUp(self):
        self.date = timezone.localdate() + timedelta(days=10)
        self.coordinator = User.objects.create_user("coord@example.com", "LongaSenhaDeTeste!82", first_name="Coordenação", role="coordenador")
        self.volunteers = [User.objects.create_user(
            f"voluntario{n}@example.com", "LongaSenhaDeTeste!82", first_name=f"Voluntário {n}", maior_de_16=True,
        ) for n in range(4)]
        self.activity = self.make_activity()
        for volunteer in self.volunteers:
            save_availability(Availability(volunteer=volunteer, date=self.date, start_time=time(9), end_time=time(12)))

    def make_activity(self, **kwargs):
        values = dict(name="Encontro comunitário", date=self.date, start_time=time(9), end_time=time(12),
                      location="Espaço comunitário", required_volunteers=3, coordinator=self.coordinator)
        values.update(kwargs)
        activity = Activity(**values)
        activity.full_clean()
        activity.save()
        return activity

    def ids(self, count=3):
        return [volunteer.pk for volunteer in self.volunteers[:count]]

    def test_email_normalization_and_case_insensitive_uniqueness(self):
        user = User.objects.create_user("CAPS@Example.COM", "LongaSenhaDeTeste!82", first_name="Pessoa")
        self.assertEqual(user.email, "caps@example.com")
        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.create_user("caps@example.com", first_name="Outra")

    def test_availability_rejects_past_inverted_duplicate_and_overlapping_intervals(self):
        examples = [
            dict(date=timezone.localdate() - timedelta(days=1), start_time=time(9), end_time=time(12)),
            dict(date=self.date, start_time=time(12), end_time=time(9)),
            dict(date=self.date, start_time=time(9), end_time=time(12)),
            dict(date=self.date, start_time=time(11), end_time=time(13)),
        ]
        for values in examples:
            with self.subTest(values=values), self.assertRaises(ValidationError):
                save_availability(Availability(volunteer=self.volunteers[0], **values))

    def test_adjacent_availability_is_allowed(self):
        save_availability(Availability(volunteer=self.volunteers[0], date=self.date, start_time=time(12), end_time=time(13)))
        self.assertEqual(self.volunteers[0].availabilities.count(), 2)

    def test_full_coverage_required_in_eligibility(self):
        availability = self.volunteers[1].availabilities.get()
        availability.end_time = time(11)
        save_availability(availability)
        self.assertNotIn(self.volunteers[1], eligible_volunteers(self.activity))
        self.assertIn(self.volunteers[0], eligible_volunteers(self.activity))

    def test_inactive_or_without_age_declaration_is_not_eligible(self):
        self.volunteers[0].is_active = False
        self.volunteers[0].save()
        self.volunteers[1].maior_de_16 = False
        self.volunteers[1].save()
        eligible = set(eligible_volunteers(self.activity).values_list("pk", flat=True))
        self.assertNotIn(self.volunteers[0].pk, eligible)
        self.assertNotIn(self.volunteers[1].pk, eligible)

    def test_volunteer_without_age_declaration_can_register_but_cannot_be_assigned(self):
        volunteer = User.objects.create_user("semdeclaracao@example.test", "LongaSenhaDeTeste!82", first_name="Pessoa")
        save_availability(Availability(volunteer=volunteer, date=self.date, start_time=time(9), end_time=time(12)))
        self.assertTrue(volunteer.availabilities.exists())
        self.assertNotIn(volunteer, eligible_volunteers(self.activity))
        with self.assertRaises(ValidationError):
            set_team(self.activity, [volunteer.pk])

    def test_activity_requires_three_slots_and_valid_coordinator(self):
        for values in [dict(required_volunteers=2), dict(coordinator=self.volunteers[0]),
                       dict(start_time=time(12), end_time=time(9)),
                       dict(date=timezone.localdate() - timedelta(days=1))]:
            with self.subTest(values=values), self.assertRaises(ValidationError):
                self.make_activity(**values)

    def test_database_rejects_invalid_intervals_even_without_model_validation(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Availability.objects.create(volunteer=self.volunteers[0], date=self.date, start_time=time(15), end_time=time(14))

    def test_set_team_persists_individual_responsibilities(self):
        set_team(self.activity, self.ids(), {str(self.volunteers[0].pk): "Organização do lanche"})
        self.assertEqual(self.activity.assignments.count(), 3)
        self.assertEqual(self.activity.assignments.get(volunteer=self.volunteers[0]).responsibility, "Organização do lanche")

    def test_duplicate_over_capacity_unknown_and_invalid_ids_are_rejected(self):
        for ids in [[self.volunteers[0].pk] * 2, self.ids(4), [999999], ["inválido"]]:
            with self.subTest(ids=ids), self.assertRaises(ValidationError):
                set_team(self.activity, ids)
        self.assertFalse(self.activity.assignments.exists())

    def test_replacing_team_is_atomic_when_one_member_is_invalid(self):
        set_team(self.activity, self.ids())
        self.volunteers[3].is_active = False
        self.volunteers[3].save()
        with self.assertRaises(ValidationError):
            set_team(self.activity, [self.volunteers[0].pk, self.volunteers[3].pk])
        self.assertSetEqual(set(self.activity.assignments.values_list("volunteer_id", flat=True)), set(self.ids()))

    def test_replacing_team_rolls_back_on_invalid_responsibility(self):
        set_team(self.activity, self.ids())
        with self.assertRaises(ValidationError):
            set_team(self.activity, [self.volunteers[3].pk], {self.volunteers[3].pk: "x" * 181})
        self.assertEqual(self.activity.assignments.count(), 3)

    def test_responsibility_is_trimmed_and_empty_value_uses_default(self):
        ids = self.ids()
        set_team(self.activity, ids, {ids[0]: "  Organização do lanche  ", ids[1]: "   ", ids[2]: None})
        self.assertEqual(self.activity.assignments.get(volunteer_id=ids[0]).responsibility, "Organização do lanche")
        for volunteer_id in ids[1:]:
            self.assertEqual(self.activity.assignments.get(volunteer_id=volunteer_id).responsibility, "Atividades e organização do lanche")

    def test_html_responsibility_is_rejected_without_changing_previous_team(self):
        set_team(self.activity, self.ids())
        with self.assertRaises(ValidationError):
            set_team(self.activity, [self.volunteers[3].pk], {self.volunteers[3].pk: "<script>alert(1)</script>"})
        self.assertSetEqual(set(self.activity.assignments.values_list("volunteer_id", flat=True)), set(self.ids()))

    def test_conflicting_draft_prevents_another_assignment(self):
        other = self.make_activity(start_time=time(10), end_time=time(11))
        set_team(other, [self.volunteers[0].pk])
        self.assertNotIn(self.volunteers[0], eligible_volunteers(self.activity))
        with self.assertRaises(ValidationError):
            set_team(self.activity, [self.volunteers[0].pk])

    def test_cancelled_assignment_does_not_create_conflict(self):
        other = self.make_activity(start_time=time(10), end_time=time(11))
        set_team(other, [self.volunteers[0].pk])
        other.status = Activity.Status.CANCELLED
        other.save(update_fields=["status"])
        self.assertIn(self.volunteers[0], eligible_volunteers(self.activity))

    def test_adjacent_activities_do_not_conflict(self):
        other = self.make_activity(start_time=time(10), end_time=time(11))
        set_team(other, [self.volunteers[0].pk])
        adjacent = self.make_activity(start_time=time(11), end_time=time(12))
        self.assertIn(self.volunteers[0], eligible_volunteers(adjacent))

    def test_publish_requires_at_least_three(self):
        set_team(self.activity, self.ids(2))
        with self.assertRaises(ValidationError):
            publish_activity(self.activity)
        self.activity.refresh_from_db()
        self.assertEqual(self.activity.status, Activity.Status.PLANNED)

    def test_publish_and_reopen_control_editing(self):
        set_team(self.activity, self.ids())
        publish_activity(self.activity)
        self.assertEqual(self.activity.status, Activity.Status.PUBLISHED)
        with self.assertRaises(ValidationError):
            set_team(self.activity, self.ids())
        reopen_activity(self.activity)
        set_team(self.activity, self.ids(2))
        self.assertEqual(self.activity.assignments.count(), 2)

    def test_publish_allows_three_volunteers_with_four_available_slots(self):
        activity = self.make_activity(required_volunteers=4)
        set_team(activity, self.ids())
        publish_activity(activity)
        self.assertEqual(activity.status, Activity.Status.PUBLISHED)

    def test_publish_revalidates_active_users(self):
        set_team(self.activity, self.ids())
        self.volunteers[0].is_active = False
        self.volunteers[0].save(update_fields=["is_active"])
        with self.assertRaises(ValidationError):
            publish_activity(self.activity)

    def test_publish_revalidates_age_declaration(self):
        set_team(self.activity, self.ids())
        self.volunteers[0].maior_de_16 = False
        self.volunteers[0].save(update_fields=["maior_de_16"])
        with self.assertRaises(ValidationError):
            publish_activity(self.activity)

    def test_publish_uses_user_state_after_acquiring_lock(self):
        set_team(self.activity, self.ids())

        def lock_after_deactivation():
            # Simula alteração administrativa entre a leitura das atribuições e
            # o bloqueio dos usuários; a validação deve usar a leitura atualizada.
            User.objects.filter(pk=self.volunteers[0].pk).update(is_active=False)
            return User.objects.all().select_for_update()

        with patch.object(User.objects, "select_for_update", side_effect=lock_after_deactivation):
            with self.assertRaises(ValidationError):
                publish_activity(self.activity)

    def test_completed_and_cancelled_cannot_be_edited_or_published(self):
        for status in [Activity.Status.COMPLETED, Activity.Status.CANCELLED]:
            self.activity.status = status
            self.activity.save(update_fields=["status"])
            with self.subTest(status=status), self.assertRaises(ValidationError):
                set_team(self.activity, self.ids())
            with self.assertRaises(ValidationError):
                publish_activity(self.activity)
            with self.assertRaises(ValidationError):
                reopen_activity(self.activity)

    def test_reopening_published_scale_keeps_conflict_protection(self):
        set_team(self.activity, self.ids())
        publish_activity(self.activity)
        other = self.make_activity(start_time=time(10), end_time=time(11))
        self.assertNotIn(self.volunteers[0], eligible_volunteers(other))
        reopen_activity(self.activity)
        self.assertNotIn(self.volunteers[0], eligible_volunteers(other))

    def test_staff_with_all_user_permissions_cannot_manage_accounts(self):
        staff = self.coordinator
        staff.is_staff = True
        staff.save(update_fields=["is_staff"])
        staff.user_permissions.set(Permission.objects.filter(content_type__app_label="core", content_type__model="user"))
        request = RequestFactory().get("/")
        request.user = staff
        account_admin = AccountAdmin(User, admin.site)
        self.assertTrue(staff.has_perm("core.change_user"))
        self.assertFalse(account_admin.has_module_permission(request))
        self.assertFalse(account_admin.has_view_permission(request, staff))
        self.assertFalse(account_admin.has_add_permission(request))
        self.assertFalse(account_admin.has_change_permission(request, staff))
        self.assertFalse(account_admin.has_delete_permission(request, staff))

    def test_user_admin_ignores_forged_password_hash(self):
        superuser = User.objects.create_superuser("admin@example.test", "LongaSenhaDeTeste!82", first_name="Admin")
        target = self.volunteers[0]
        previous_hash = target.password
        request = RequestFactory().get("/")
        request.user = superuser
        account_admin = AccountAdmin(User, admin.site)
        form_class = account_admin.get_form(request, target)
        form = form_class(data={
            "email": target.email, "first_name": target.first_name, "role": target.role,
            "maior_de_16": True, "is_active": True, "password": "forged-raw-password",
        }, instance=target)
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        target.refresh_from_db()
        self.assertEqual(target.password, previous_hash)

    def test_suggestion_balances_load_without_saving(self):
        other = self.make_activity(date=self.date + timedelta(days=1))
        save_availability(Availability(volunteer=self.volunteers[0], date=other.date, start_time=time(9), end_time=time(12)))
        set_team(other, [self.volunteers[0].pk])
        suggested = suggest_team(self.activity)
        self.assertEqual(len(suggested), 3)
        self.assertNotIn(self.volunteers[0], suggested)
        self.assertFalse(self.activity.assignments.exists())

    def test_availability_cannot_be_deleted_or_shrunk_when_used_by_live_scale(self):
        set_team(self.activity, self.ids())
        availability = self.volunteers[0].availabilities.get()
        with self.assertRaises(ValidationError):
            delete_availability(availability)
        self.assertTrue(Availability.objects.filter(pk=availability.pk).exists())
        availability.end_time = time(11)
        with self.assertRaises(ValidationError):
            save_availability(availability)
        availability.refresh_from_db()
        self.assertEqual(availability.end_time, time(12))

    def test_availability_can_be_expanded_without_breaking_scale(self):
        set_team(self.activity, self.ids())
        availability = self.volunteers[0].availabilities.get()
        availability.end_time = time(13)
        save_availability(availability)
        availability.refresh_from_db()
        self.assertEqual(availability.end_time, time(13))

    def test_unassigned_availability_can_be_deleted(self):
        availability = self.volunteers[0].availabilities.get()
        original_pk = availability.pk
        delete_availability(availability)
        self.assertFalse(Availability.objects.filter(pk=original_pk).exists())

    @override_settings(DEBUG=False)
    def test_seed_refuses_production(self):
        with self.assertRaises(CommandError):
            call_command("seed_demo")

    @override_settings(DEBUG=True)
    @patch.dict("os.environ", {"DEMO_PASSWORD": "short"})
    def test_seed_requires_strong_explicit_password(self):
        with self.assertRaises(CommandError):
            call_command("seed_demo")

    @override_settings(DEBUG=True)
    @patch.dict("os.environ", {"DEMO_PASSWORD": "DemonstracaoLocal!2026"})
    def test_seed_is_fictional_idempotent_and_preserves_existing_passwords(self):
        output = StringIO()
        call_command("seed_demo", stdout=output)
        coordinator = User.objects.get(email="coordenacao@example.test")
        previous_hash = coordinator.password
        self.assertEqual(coordinator.role, User.Role.COORDINATOR)
        self.assertEqual(User.objects.filter(email__endswith="@example.test").count(), 4)
        activity = Activity.objects.get(coordinator=coordinator)
        self.assertGreater(activity.date, timezone.localdate())
        self.assertEqual(activity.date.weekday(), 6)
        self.assertEqual(activity.status, Activity.Status.PLANNED)
        self.assertFalse(activity.assignments.exists())
        call_command("seed_demo", stdout=StringIO())
        coordinator.refresh_from_db()
        self.assertEqual(coordinator.password, previous_hash)
        self.assertEqual(User.objects.filter(email__endswith="@example.test").count(), 4)
        self.assertIn(activity.date.strftime("%d/%m/%Y"), output.getvalue())
