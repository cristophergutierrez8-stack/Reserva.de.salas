from datetime import timedelta

from axes.conf import settings as axes_settings
from django.test import Client, TestCase
from django.urls import reverse

from rooms.models import Room
from users.models import User


class AuthenticationPolicyEvaluationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="eval2_lockout_user",
            password="Eval2StrongPassword2026!",
            role=User.Role.ALUMNO,
        )

    def test_eval2_11_blocks_ip_after_three_failed_logins(self):
        """E2-11: Proposed policy: three failed attempts from an IP trigger lockout."""
        client = Client()
        for username in ("unknown_eval2_a", "unknown_eval2_b", "unknown_eval2_c"):
            client.post(
                reverse("login"),
                {"username": username, "password": "incorrect"},
                REMOTE_ADDR="198.51.100.27",
            )

        response = client.post(
            reverse("login"),
            {
                "username": self.user.username,
                "password": "Eval2StrongPassword2026!",
            },
            REMOTE_ADDR="198.51.100.27",
        )
        self.assertEqual(
            response.status_code,
            429,
            f"Expected IP lockout after 3 failed attempts; got HTTP "
            f"{response.status_code}.",
        )

    def test_eval2_12_lockout_duration_is_sixty_minutes(self):
        """E2-12: Proposed lockout duration is 60 minutes."""
        actual = axes_settings.AXES_COOLOFF_TIME
        self.assertEqual(
            actual,
            timedelta(minutes=60),
            f"Configured lockout duration is {actual!r}, not 60 minutes.",
        )


class SecretariatPermissionEvaluationTests(TestCase):
    def setUp(self):
        self.secretary = User.objects.create_user(
            username="eval2_secretary",
            password="Eval2StrongPassword2026!",
            role=User.Role.SECRETARIA,
            is_staff=True,
        )
        self.target_user = User.objects.create_user(
            username="eval2_target",
            password="Eval2StrongPassword2026!",
            role=User.Role.ALUMNO,
            first_name="Original",
        )
        self.room = Room.objects.create(
            name="Evaluation room",
            code="EVAL-ROOM",
            capacity=10,
        )
        self.client.force_login(self.secretary)

    def test_eval2_14_secretariat_cannot_manage_users_or_rooms(self):
        """E2-14: Only authorized administrators can mutate users and rooms."""
        user_data = {
            "username": "eval2_unauthorized_user",
            "email": "new@example.test",
            "rut": "10000013-K",
            "first_name": "Unauthorized",
            "last_name": "User",
            "role": User.Role.ALUMNO,
            "is_regular_student": "on",
            "is_active": "on",
            "password": "Eval2StrongPassword2026!",
        }
        create_user = self.client.post(reverse("user_create"), user_data)
        edit_user = self.client.post(
            reverse("user_edit", args=[self.target_user.pk]),
            {**user_data, "username": self.target_user.username},
        )

        room_data = {
            "name": "Unauthorized room",
            "code": "EVAL-ROOM-2",
            "capacity": "12",
            "description": "",
            "is_active": "on",
        }
        create_room = self.client.post(reverse("room_create"), room_data)
        edit_room = self.client.post(
            reverse("room_edit", args=[self.room.pk]),
            {**room_data, "name": "Modified room", "code": self.room.code},
        )
        toggle_room = self.client.post(reverse("room_toggle", args=[self.room.pk]))

        self.assertRedirects(create_user, reverse("dashboard"))
        self.assertRedirects(edit_user, reverse("dashboard"))
        self.assertRedirects(create_room, reverse("room_list"))
        self.assertRedirects(edit_room, reverse("room_list"))
        self.assertRedirects(toggle_room, reverse("room_list"))
        self.assertFalse(User.objects.filter(username="eval2_unauthorized_user").exists())
        self.target_user.refresh_from_db()
        self.assertEqual(self.target_user.first_name, "Original")
        self.assertFalse(Room.objects.filter(code="EVAL-ROOM-2").exists())
        self.room.refresh_from_db()
        self.assertEqual(self.room.name, "Evaluation room")
        self.assertTrue(self.room.is_active)
