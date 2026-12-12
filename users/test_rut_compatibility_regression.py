from django.test import Client, TestCase
from django.urls import reverse

from rooms.models import Room
from users.models import User


class RutCompatibleAccountFlowTests(TestCase):
    password = "StrongWebPass123!"

    def setUp(self):
        self.admin = User.objects.create_superuser(
            username="compat_admin",
            password=self.password,
            role=User.Role.ADMINISTRADOR,
        )
        self.client = Client()
        self.client.force_login(self.admin)

    def test_user_creation_still_requires_a_valid_explicit_password(self):
        data = {
            "username": "compat_student",
            "email": "student@example.test",
            "rut": "10000013-K",
            "first_name": "Fictitious",
            "last_name": "Student",
            "role": User.Role.ALUMNO,
            "is_regular_student": "on",
            "is_active": "on",
            "password": "",
            "password_confirmation": "",
        }

        response = self.client.post(reverse("user_create"), data)

        self.assertEqual(response.status_code, 200)
        self.assertIn("password", response.context["form"].errors)
        self.assertFalse(User.objects.filter(username=data["username"]).exists())

        data["password"] = self.password
        data["password_confirmation"] = self.password
        response = self.client.post(reverse("user_create"), data)

        self.assertRedirects(response, reverse("user_list"))
        student = User.objects.get(username=data["username"])
        self.assertEqual(student.rut, "10000013-K")
        self.assertTrue(student.check_password(self.password))

        data.update(
            username="compat_weak_password",
            rut="12000001-2",
            password="weak",
            password_confirmation="weak",
        )
        response = self.client.post(reverse("user_create"), data)

        self.assertEqual(response.status_code, 200)
        self.assertIn("password", response.context["form"].errors)
        self.assertFalse(User.objects.filter(username="compat_weak_password").exists())

    def test_administrator_can_create_and_role_accounts_can_log_in(self):
        users = (
            ("compat_student_login", "10000013-K", User.Role.ALUMNO),
            ("compat_secretary_login", "12000001-2", User.Role.SECRETARIA),
            ("compat_admin_login", "12345678-5", User.Role.ADMINISTRADOR),
        )
        for username, rut, role in users:
            response = self.client.post(
                reverse("user_create"),
                {
                    "username": username,
                    "email": f"{username}@example.test",
                    "rut": rut,
                    "first_name": "Fictitious",
                    "last_name": "Account",
                    "role": role,
                    "is_regular_student": "on",
                    "is_active": "on",
                    "password": self.password,
                    "password_confirmation": self.password,
                },
            )
            self.assertRedirects(response, reverse("user_list"))
            self.assertEqual(User.objects.get(username=username).rut, rut)

        self.client.post(reverse("logout"))
        for username, _, role in users:
            client = Client()
            response = client.post(
                reverse("login"),
                {"username": username, "password": self.password},
            )
            self.assertRedirects(response, reverse("dashboard"))
            management_response = client.get(reverse("user_list"))
            if role == User.Role.ADMINISTRADOR:
                self.assertEqual(management_response.status_code, 200)
            else:
                self.assertRedirects(management_response, reverse("dashboard"))

    def test_student_rut_cannot_be_changed_to_invalid_value(self):
        student = User.objects.create_user(
            username="compat_edit_student",
            password=self.password,
            role=User.Role.ALUMNO,
            rut="10000013-K",
        )

        response = self.client.post(
            reverse("user_edit", args=[student.pk]),
            {
                "username": student.username,
                "email": "student@example.test",
                "rut": "10000013-4",
                "first_name": "Fictitious",
                "last_name": "Student",
                "role": User.Role.ALUMNO,
                "is_regular_student": "on",
                "is_active": "on",
                "password": "",
                "password_confirmation": "",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("rut", response.context["form"].errors)
        student.refresh_from_db()
        self.assertEqual(student.rut, "10000013-K")

    def test_secretariat_permissions_remain_restricted_with_valid_rut_fixtures(self):
        secretary = User.objects.create_user(
            username="compat_secretary",
            password=self.password,
            role=User.Role.SECRETARIA,
            is_staff=True,
        )
        target = User.objects.create_user(
            username="compat_target",
            password=self.password,
            role=User.Role.ALUMNO,
            rut="12000001-2",
            first_name="Original",
        )
        room = Room.objects.create(
            name="Compatibility room",
            code="COMPAT-ROOM",
            capacity=10,
        )
        client = Client()
        client.force_login(secretary)
        user_data = {
            "username": "compat_unauthorized",
            "email": "unauthorized@example.test",
            "rut": "12345678-5",
            "first_name": "Unauthorized",
            "last_name": "User",
            "role": User.Role.ALUMNO,
            "is_regular_student": "on",
            "is_active": "on",
            "password": self.password,
            "password_confirmation": self.password,
        }
        room_data = {
            "name": "Unauthorized room",
            "code": "COMPAT-ROOM-2",
            "capacity": "12",
            "description": "",
            "is_active": "on",
        }

        responses = (
            client.post(reverse("user_create"), user_data),
            client.post(
                reverse("user_edit", args=[target.pk]),
                {**user_data, "username": target.username},
            ),
            client.post(reverse("room_create"), room_data),
            client.post(
                reverse("room_edit", args=[room.pk]),
                {**room_data, "name": "Changed room", "code": room.code},
            ),
            client.post(reverse("room_toggle", args=[room.pk])),
        )

        self.assertTrue(all(response.status_code == 302 for response in responses))
        self.assertFalse(User.objects.filter(username="compat_unauthorized").exists())
        target.refresh_from_db()
        room.refresh_from_db()
        self.assertEqual(target.first_name, "Original")
        self.assertEqual(room.name, "Compatibility room")
        self.assertTrue(room.is_active)
