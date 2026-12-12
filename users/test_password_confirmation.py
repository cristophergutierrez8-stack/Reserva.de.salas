from django.test import TestCase
from django.urls import reverse

from users.models import User


PASSWORD = "ConfirmPassword2026!"


class UserPasswordConfirmationTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            username="password_confirmation_admin",
            password="AdminPassword2026!",
            role=User.Role.ADMINISTRADOR,
        )
        self.client.force_login(self.admin)

    def registration_data(self, username="confirmed_user", role=User.Role.ALUMNO):
        rut_by_role = {
            User.Role.ALUMNO: "10000013-K",
            User.Role.SECRETARIA: "12000001-2",
            User.Role.ADMINISTRADOR: "12345678-5",
        }
        return {
            "username": username,
            "email": f"{username}@example.test",
            "rut": rut_by_role[role],
            "first_name": "Usuario",
            "last_name": "Ficticio",
            "role": role,
            "is_regular_student": "on",
            "is_active": "on",
            "password": PASSWORD,
            "password_confirmation": PASSWORD,
        }

    def test_equal_valid_passwords_create_all_supported_roles_with_django_hash(self):
        roles = (
            ("confirmed_student", User.Role.ALUMNO),
            ("confirmed_secretary", User.Role.SECRETARIA),
            ("confirmed_administrator", User.Role.ADMINISTRADOR),
        )

        for username, role in roles:
            with self.subTest(role=role):
                response = self.client.post(
                    reverse("user_create"),
                    self.registration_data(username=username, role=role),
                )

                self.assertEqual(
                    response.status_code,
                    302,
                    response.context["form"].errors if response.context else "",
                )
                self.assertRedirects(response, reverse("user_list"))
                user = User.objects.get(username=username)
                self.assertEqual(user.role, role)
                self.assertTrue(user.check_password(PASSWORD))
                self.assertNotEqual(user.password, PASSWORD)
                self.assertNotIn(
                    "password_confirmation",
                    {field.name for field in User._meta.get_fields()},
                )

    def test_mismatched_confirmation_is_rejected_by_direct_post(self):
        data = self.registration_data(username="mismatched_user")
        data["password_confirmation"] = "DifferentPassword2026!"

        response = self.client.post(reverse("user_create"), data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context["form"].errors["password_confirmation"],
            ["Las contraseñas no coinciden."],
        )
        self.assertFalse(User.objects.filter(username="mismatched_user").exists())

    def test_missing_confirmation_is_rejected_by_direct_post(self):
        data = self.registration_data(username="missing_confirmation")
        del data["password_confirmation"]

        response = self.client.post(reverse("user_create"), data)

        self.assertEqual(response.status_code, 200)
        self.assertIn("password_confirmation", response.context["form"].errors)
        self.assertFalse(User.objects.filter(username="missing_confirmation").exists())

    def test_empty_confirmation_is_rejected_with_valid_password(self):
        data = self.registration_data(username="empty_confirmation")
        data["password_confirmation"] = ""

        response = self.client.post(reverse("user_create"), data)

        self.assertEqual(response.status_code, 200)
        self.assertIn("password_confirmation", response.context["form"].errors)
        self.assertFalse(User.objects.filter(username="empty_confirmation").exists())

    def test_both_password_fields_empty_are_rejected(self):
        data = self.registration_data(username="empty_passwords")
        data["password"] = ""
        data["password_confirmation"] = ""

        response = self.client.post(reverse("user_create"), data)

        self.assertEqual(response.status_code, 200)
        self.assertIn("password", response.context["form"].errors)
        self.assertIn("password_confirmation", response.context["form"].errors)
        self.assertFalse(User.objects.filter(username="empty_passwords").exists())

    def test_matching_password_that_breaks_existing_policy_is_rejected(self):
        data = self.registration_data(username="weak_password_user")
        data["password"] = "weak"
        data["password_confirmation"] = "weak"

        response = self.client.post(reverse("user_create"), data)

        self.assertEqual(response.status_code, 200)
        self.assertIn("password", response.context["form"].errors)
        self.assertFalse(User.objects.filter(username="weak_password_user").exists())

    def test_non_administrator_cannot_create_account_with_valid_confirmation(self):
        secretary = User.objects.create_user(
            username="password_confirmation_secretary",
            password="SecretaryPassword2026!",
            role=User.Role.SECRETARIA,
        )
        self.client.force_login(secretary)

        response = self.client.post(
            reverse("user_create"),
            self.registration_data(username="unauthorized_confirmed_user"),
        )

        self.assertRedirects(response, reverse("dashboard"))
        self.assertFalse(
            User.objects.filter(username="unauthorized_confirmed_user").exists()
        )
