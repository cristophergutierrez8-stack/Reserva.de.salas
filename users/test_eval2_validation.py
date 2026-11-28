from django.test import TestCase
from django.urls import reverse

from users.models import User


class UserValidationEvaluationTests(TestCase):
    """Evaluation 2 observations for registration and username validation."""

    def setUp(self):
        self.client.force_login(
            User.objects.create_superuser(
                username="eval2_registration_admin",
                password="Eval2StrongPassword2026!",
                role=User.Role.ADMINISTRADOR,
            )
        )

    def register_user(self, username, rut):
        return self.client.post(
            reverse("user_create"),
            {
                "username": username,
                "email": f"{username}@example.test",
                "rut": rut,
                "first_name": "Eval",
                "last_name": "Dos",
                "role": User.Role.ALUMNO,
                "is_regular_student": "on",
                "is_active": "on",
                "password": "Eval2StrongPassword2026!",
            },
        )

    def test_eval2_01_rejects_empty_rut_on_student_registration(self):
        """E2-01: Proposed validation; an empty RUT should be rejected."""
        response = self.register_user("eval2_empty_rut", "")
        created_user = User.objects.filter(username="eval2_empty_rut").first()

        self.assertIsNone(
            created_user,
            f"Registration accepted an empty RUT (HTTP {response.status_code}).",
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("rut", response.context["form"].errors)

    def test_eval2_02_accepts_canonical_rut_and_rejects_dots(self):
        """E2-02: Proposed format is digits followed by a hyphen and check digit."""
        canonical = self.register_user("eval2_rut_canonical", "10000013-K")
        self.assertEqual(canonical.status_code, 302)

        dotted = self.register_user("eval2_rut_dotted", "10.000.013-K")
        dotted_user = User.objects.filter(username="eval2_rut_dotted").first()
        self.assertIsNone(
            dotted_user,
            f"Non-canonical dotted RUT was accepted (HTTP {dotted.status_code}).",
        )
        self.assertEqual(dotted.status_code, 200)

    def test_eval2_03_validates_rut_check_digit_with_modulo_11(self):
        """E2-03: 12345678-5 is valid; the same number ending in 4 is not."""
        valid = self.register_user("eval2_rut_valid_dv", "12345678-5")
        self.assertEqual(valid.status_code, 302)

        invalid = self.register_user("eval2_rut_invalid_dv", "12345678-4")
        stored_invalid = User.objects.filter(username="eval2_rut_invalid_dv").first()
        self.assertIsNone(
            stored_invalid,
            f"RUT with incorrect module-11 digit was accepted "
            f"(HTTP {invalid.status_code}).",
        )
        self.assertEqual(invalid.status_code, 200)

    def test_eval2_04_observes_upper_and_lowercase_k_handling(self):
        """E2-04: Characterize K/k handling without imposing normalization policy."""
        observations = []
        for username, rut in (
            ("eval2_rut_upper_k", "10000013-K"),
            ("eval2_rut_lower_k", "10000013-k"),
        ):
            response = self.register_user(username, rut)
            stored = User.objects.filter(username=username).first()
            observations.append((rut, response.status_code, stored.rut if stored else None))
            self.assertEqual(bool(stored), response.status_code == 302)

        self.assertEqual(
            observations,
            [
                ("10000013-K", 302, "10000013-K"),
                ("10000013-k", 302, "10000013-k"),
            ],
        )

    def test_eval2_05_rejects_duplicate_rut_with_different_format(self):
        """E2-05: Proposed canonicalization must prevent equivalent RUT duplicates."""
        first = self.register_user("eval2_rut_first", "12345678-5")
        self.assertEqual(first.status_code, 302)

        duplicate = self.register_user("eval2_rut_second", "12.345.678-5")
        second_user = User.objects.filter(username="eval2_rut_second").first()
        self.assertIsNone(
            second_user,
            f"Equivalent formatted RUT was stored a second time "
            f"(HTTP {duplicate.status_code}).",
        )
        self.assertEqual(duplicate.status_code, 200)

    def test_eval2_06_rejects_duplicate_username(self):
        """E2-06: The registration form must reject an existing username."""
        first = self.register_user("eval2_duplicate_username", "12345678-5")
        self.assertEqual(first.status_code, 302)

        duplicate = self.register_user("eval2_duplicate_username", "10000013-K")
        self.assertEqual(duplicate.status_code, 200)
        self.assertIn("username", duplicate.context["form"].errors)
        self.assertEqual(
            User.objects.filter(username="eval2_duplicate_username").count(),
            1,
        )
