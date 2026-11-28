from django.test import Client, TestCase
from django.urls import reverse

from rooms.models import Room
from users.models import User


class RoomCSRFEvaluationTests(TestCase):
    def test_eval2_15_post_without_csrf_token_is_rejected(self):
        """E2-15: State-changing room management POST requires a CSRF token."""
        admin = User.objects.create_superuser(
            username="eval2_csrf_admin",
            password="Eval2StrongPassword2026!",
            role=User.Role.ADMINISTRADOR,
        )
        room = Room.objects.create(
            name="CSRF evaluation room",
            code="EVAL-CSRF",
            capacity=10,
        )
        client = Client(enforce_csrf_checks=True)
        client.force_login(admin)

        response = client.post(reverse("room_toggle", args=[room.pk]))

        self.assertEqual(response.status_code, 403)
        room.refresh_from_db()
        self.assertTrue(room.is_active)
