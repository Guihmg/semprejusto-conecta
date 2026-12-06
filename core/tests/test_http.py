from datetime import timedelta, time
from django.contrib.auth.hashers import identify_hasher
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone
from core.models import User, Availability, Activity, Assignment
from core.services import set_team


class HttpFlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.day = timezone.localdate() + timedelta(days=10)
        cls.coordinator = User.objects.create_user('coord@example.test', 'Caminhos!Verdes2026', first_name='Coordenação', role='coordenador')
        cls.people = [User.objects.create_user(f'person{i}@example.test', 'Caminhos!Verdes2026', first_name=f'Pessoa {i}', maior_de_16=True) for i in range(3)]
        for person in cls.people:
            Availability.objects.create(volunteer=person, date=cls.day, start_time=time(9), end_time=time(12))
        cls.activity = Activity.objects.create(name='Encontro de domingo', date=cls.day, start_time=time(9), end_time=time(12), location='Espaço comunitário', required_volunteers=3, coordinator=cls.coordinator)

    def test_signup_cannot_choose_coordinator_role_and_hash_is_argon2id(self):
        response = self.client.post(reverse('signup'), {'first_name': 'Nova Pessoa', 'email': 'NOVA@EXAMPLE.TEST', 'password1': 'Caminhos!Verdes2026', 'password2': 'Caminhos!Verdes2026', 'maior_de_16': 'on', 'role': 'coordenador', 'is_superuser': '1'})
        self.assertRedirects(response, reverse('login'))
        person = User.objects.get(email='nova@example.test')
        self.assertEqual(person.role, 'voluntario')
        self.assertFalse(person.is_superuser)
        self.assertEqual(identify_hasher(person.password).algorithm, 'argon2')
        self.assertIn('$argon2id$', person.password)

    def test_duplicate_email_case_and_weak_password_are_rejected(self):
        response = self.client.post(reverse('signup'), {'first_name': 'Pessoa', 'email': 'PERSON0@EXAMPLE.TEST', 'password1': '12345', 'password2': '12345'})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['form'].errors)
        self.assertEqual(User.objects.count(), 4)

    def test_login_accepts_normalized_email_and_logout_requires_post(self):
        response = self.client.post(reverse('login'), {'username': 'PERSON0@EXAMPLE.TEST', 'password': 'Caminhos!Verdes2026'})
        self.assertRedirects(response, reverse('home'), fetch_redirect_response=False)
        self.assertEqual(self.client.get(reverse('logout')).status_code, 405)
        self.assertRedirects(self.client.post(reverse('logout')), reverse('login'))
        self.assertRedirects(self.client.get(reverse('availability')), reverse('login') + '?next=' + reverse('availability'))

    def test_volunteer_cannot_mutate_coordinator_endpoints(self):
        self.client.force_login(self.people[0])
        for url in [reverse('coordination'), reverse('activity_create'), reverse('activity_detail', args=[self.activity.pk])]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 403)
                self.assertEqual(self.client.post(url, {'action': 'publish'}).status_code, 403)
        self.activity.refresh_from_db()
        self.assertEqual(self.activity.status, 'planejada')

    def test_volunteer_cannot_edit_or_delete_another_users_availability(self):
        self.client.force_login(self.people[0])
        record = Availability.objects.get(volunteer=self.people[1])
        self.assertEqual(self.client.get(reverse('availability_edit', args=[record.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse('availability_delete', args=[record.pk])).status_code, 404)
        self.assertTrue(Availability.objects.filter(pk=record.pk).exists())

    def test_non_declared_volunteer_can_register_but_not_join_team(self):
        person = User.objects.create_user('young@example.test', 'Caminhos!Verdes2026', first_name='Novo Voluntário')
        self.client.force_login(person)
        response = self.client.post(reverse('availability'), {'date': self.day.isoformat(), 'start_time': '09:00', 'end_time': '12:00'})
        self.assertRedirects(response, reverse('availability'))
        self.assertTrue(Availability.objects.filter(volunteer=person).exists())

    def test_pages_render_without_exposing_other_peoples_email(self):
        self.client.force_login(self.people[0])
        self.assertEqual(self.client.get(reverse('availability')).status_code, 200)
        response = self.client.get(reverse('my_schedule'))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, self.people[1].email)

    def test_complete_team_flow_publish_and_individual_visibility(self):
        self.client.force_login(self.coordinator)
        self.assertEqual(self.client.get(reverse('coordination')).status_code, 200)
        self.assertEqual(self.client.get(reverse('activity_create')).status_code, 200)
        detail = reverse('activity_detail', args=[self.activity.pk])
        self.assertEqual(self.client.get(detail).status_code, 200)
        self.assertEqual(self.client.post(detail, {'action': 'suggest'}).status_code, 200)
        self.assertFalse(Assignment.objects.exists())
        response = self.client.post(detail, {'action': 'save', 'volunteers': [u.pk for u in self.people], **{f'responsibility_{u.pk}': '' for u in self.people}})
        self.assertRedirects(response, detail)
        self.assertEqual(Assignment.objects.count(), 3)
        self.client.force_login(self.people[0])
        self.assertNotContains(self.client.get(reverse('my_schedule')), self.activity.name)
        self.client.force_login(self.coordinator)
        self.assertRedirects(self.client.post(detail, {'action': 'publish'}), detail)
        self.client.force_login(self.people[0])
        response = self.client.get(reverse('my_schedule'))
        self.assertContains(response, self.activity.name)
        self.assertContains(response, 'Atividades e organização do lanche')
        outsider = User.objects.create_user('outsider@example.test', 'Caminhos!Verdes2026', first_name='Externo', maior_de_16=True)
        self.client.force_login(outsider)
        self.assertNotContains(self.client.get(reverse('my_schedule')), self.activity.name)

    def test_invalid_selection_is_validation_error_not_server_error(self):
        self.client.force_login(self.coordinator)
        response = self.client.post(reverse('activity_detail', args=[self.activity.pk]), {'action': 'save', 'volunteers': ['not-an-id']})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'inválida')
        self.assertFalse(Assignment.objects.exists())

    def test_availability_changes_cannot_break_saved_team(self):
        set_team(self.activity, [u.pk for u in self.people])
        self.client.force_login(self.people[0])
        record = Availability.objects.get(volunteer=self.people[0])
        response = self.client.post(reverse('availability_edit', args=[record.pk]), {'date': self.day.isoformat(), 'start_time': '10:00', 'end_time': '12:00'})
        self.assertEqual(response.status_code, 200)
        record.refresh_from_db()
        self.assertEqual(record.start_time, time(9))
        self.client.post(reverse('availability_delete', args=[record.pk]))
        self.assertTrue(Availability.objects.filter(pk=record.pk).exists())

    def test_csrf_protects_post_mutations(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.coordinator)
        response = client.post(reverse('activity_detail', args=[self.activity.pk]), {'action': 'publish'})
        self.assertEqual(response.status_code, 403)

    def test_non_html_text_and_escaped_output(self):
        self.client.force_login(self.coordinator)
        response = self.client.post(reverse('activity_create'), {'name': '<script>alert(1)</script>', 'date': self.day.isoformat(), 'start_time': '10:00', 'end_time': '12:00', 'location': 'Local', 'required_volunteers': '3'})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Activity.objects.filter(name__contains='<script>').exists())
        self.activity.name = '<script>alert(1)</script>'
        self.activity.save()
        response = self.client.get(reverse('activity_detail', args=[self.activity.pk]))
        self.assertNotContains(response, '<script>alert(1)</script>')
        self.assertContains(response, '&lt;script&gt;alert(1)&lt;/script&gt;')
