from datetime import timedelta

from axes.models import AccessAttempt, AccessFailureLog
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from users.models import User


class AuthenticationLockoutRegressionTests(TestCase):
    ip_address = "198.51.100.27"
    password = "LockoutRegression2026!"

    def setUp(self):
        self.user = User.objects.create_user(
            username="seg_target",
            password=self.password,
            role=User.Role.ALUMNO,
        )
        self.client = Client()

    def login(self, username=None, password=None, ip_address=None, x_forwarded_for=None):
        meta = {"REMOTE_ADDR": ip_address or self.ip_address}
        if x_forwarded_for is not None:
            meta["HTTP_X_FORWARDED_FOR"] = x_forwarded_for
        return self.client.post(
            reverse("login"),
            {
                "username": username or self.user.username,
                "password": password or self.password,
            },
            **meta,
        )

    def record_failures(self, count=3, ip_address=None):
        response = None
        for _ in range(count):
            response = self.login(
                password="IncorrectPassword2026!",
                ip_address=ip_address,
            )
        return response

    def create_role_user(self, username, role):
        return User.objects.create_user(
            username=username,
            password=self.password,
            role=role,
            is_staff=role == User.Role.ADMINISTRADOR,
            is_superuser=role == User.Role.ADMINISTRADOR,
        )

    def test_seg01_valid_credentials_sign_in(self):
        response = self.login()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.user.pk)

    def test_seg02_first_incorrect_attempt_is_recorded_without_lockout(self):
        response = self.login(password="IncorrectPassword2026!")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            AccessAttempt.objects.get(username=self.user.username).failures_since_start,
            1,
        )

    def test_seg03_second_incorrect_attempt_does_not_lock(self):
        self.record_failures(count=2)

        self.assertFalse(self.client.session.get("_auth_user_id"))
        self.assertEqual(
            AccessAttempt.objects.get(username=self.user.username).failures_since_start,
            2,
        )

    def test_seg04_third_incorrect_attempt_locks_and_shows_clear_message(self):
        response = self.record_failures()

        self.assertEqual(response.status_code, 429)
        self.assertContains(
            response,
            "Se bloqueó el acceso de esta cuenta desde esta dirección IP",
            status_code=429,
        )
        self.assertContains(response, "después de 60 minutos", status_code=429)

    def test_seg05_fourth_incorrect_attempt_remains_blocked(self):
        self.record_failures()

        response = self.login(password="AnotherIncorrectPassword2026!")

        self.assertEqual(response.status_code, 429)

    def test_seg06_correct_password_is_rejected_during_lockout(self):
        self.record_failures()

        response = self.login()

        self.assertEqual(response.status_code, 429)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_seg07_another_student_can_sign_in_from_same_ip(self):
        self.record_failures()
        other_student = self.create_role_user("seg_other_student", User.Role.ALUMNO)

        response = Client().post(
            reverse("login"),
            {"username": other_student.username, "password": self.password},
            REMOTE_ADDR=self.ip_address,
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(int(response.wsgi_request.user.pk), other_student.pk)

    def test_seg08_secretariat_can_sign_in_from_same_ip(self):
        self.record_failures()
        secretary = self.create_role_user("seg_secretary", User.Role.SECRETARIA)

        response = Client().post(
            reverse("login"),
            {"username": secretary.username, "password": self.password},
            REMOTE_ADDR=self.ip_address,
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(int(response.wsgi_request.user.pk), secretary.pk)

    def test_seg09_administrator_can_sign_in_from_same_ip(self):
        self.record_failures()
        administrator = self.create_role_user(
            "seg_administrator", User.Role.ADMINISTRADOR
        )

        response = Client().post(
            reverse("login"),
            {"username": administrator.username, "password": self.password},
            REMOTE_ADDR=self.ip_address,
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(int(response.wsgi_request.user.pk), administrator.pk)

    def test_seg10_same_user_can_sign_in_from_a_different_ip(self):
        self.record_failures()

        response = self.login(ip_address="203.0.113.44")

        self.assertEqual(response.status_code, 302)
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.user.pk)

    def test_seg11_pair_remains_locked_before_sixty_minutes(self):
        self.record_failures()
        attempt = AccessAttempt.objects.get(username=self.user.username)
        attempt.attempt_time = timezone.now() - timedelta(minutes=59, seconds=59)
        attempt.save(update_fields=["attempt_time"])

        response = self.login()

        self.assertEqual(response.status_code, 429)

    def test_seg12_pair_unlocks_after_sixty_minutes(self):
        self.record_failures()
        attempt = AccessAttempt.objects.get(username=self.user.username)
        attempt.attempt_time = timezone.now() - timedelta(minutes=60, seconds=1)
        attempt.save(update_fields=["attempt_time"])

        response = self.login()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.user.pk)

    def test_seg13_success_resets_consecutive_failure_counter(self):
        self.login(password="IncorrectPassword2026!")
        self.login()

        self.assertFalse(
            AccessAttempt.objects.filter(username=self.user.username).exists()
        )
        self.client.logout()
        self.record_failures(count=2)
        self.assertEqual(self.login(password="IncorrectPassword2026!").status_code, 429)

    def test_seg14_attempt_and_lockout_logs_do_not_store_passwords(self):
        self.record_failures()

        attempt = AccessAttempt.objects.get(username=self.user.username)
        self.assertNotIn(self.password, attempt.post_data)
        self.assertNotIn("IncorrectPassword2026!", attempt.post_data)
        failure_logs = AccessFailureLog.objects.filter(
            username=self.user.username,
            ip_address=self.ip_address,
        )
        self.assertTrue(failure_logs.filter(locked_out=True).exists())
        self.assertNotIn("password", {field.name for field in AccessFailureLog._meta.fields})

    def test_seg15_client_forwarded_ip_headers_cannot_evade_lockout(self):
        for spoofed_ip in ("203.0.113.1", "203.0.113.2", "203.0.113.3"):
            self.login(
                password="IncorrectPassword2026!",
                x_forwarded_for=spoofed_ip,
            )

        response = self.login(
            x_forwarded_for="203.0.113.200",
        )

        self.assertEqual(response.status_code, 429)
        attempt = AccessAttempt.objects.get(username=self.user.username)
        self.assertEqual(attempt.ip_address, self.ip_address)
