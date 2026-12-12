from datetime import date, time, timedelta

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from reservations.models import Reservation
from rooms.models import Room
from users.models import User
from users.rut import (
    RUT_CHECK_DIGIT_ERROR,
    RUT_DUPLICATE_ERROR,
    RUT_FORMAT_ERROR,
    RUT_REQUIRED_ERROR,
)


PASSWORD = "Inc002StrongPassword2026!"


class RutModelValidationTests(TestCase):
    def test_model_full_clean_requires_and_normalizes_student_rut(self):
        student = User(
            username="missing_rut",
            password=PASSWORD,
            role=User.Role.ALUMNO,
        )

        with self.assertRaises(ValidationError) as error:
            student.full_clean()
        self.assertIn(RUT_REQUIRED_ERROR, error.exception.message_dict["rut"])

        student.rut = "12.345.678-5"
        with self.assertRaises(ValidationError) as error:
            student.full_clean()
        self.assertIn(RUT_FORMAT_ERROR, error.exception.message_dict["rut"])

        student.rut = "12345678-4"
        with self.assertRaises(ValidationError) as error:
            student.full_clean()
        self.assertIn(RUT_CHECK_DIGIT_ERROR, error.exception.message_dict["rut"])

        student.rut = "10000013-k"
        student.full_clean()
        self.assertEqual(student.rut, "10000013-K")


class RutRegistrationRegressionTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            username="inc002_admin",
            password=PASSWORD,
            role=User.Role.ADMINISTRADOR,
        )
        self.client.force_login(self.admin)

    def registration_data(self, username="rut_student", rut="12345678-5"):
        return {
            "username": username,
            "email": f"{username}@example.test",
            "rut": rut,
            "first_name": "Estudiante",
            "last_name": "Ficticio",
            "role": User.Role.ALUMNO,
            "is_regular_student": "on",
            "is_active": "on",
            "password": PASSWORD,
            "password_confirmation": PASSWORD,
        }

    def test_registration_rejects_empty_format_bad_digit_and_invalid_characters(self):
        invalid_inputs = (
            ("", RUT_REQUIRED_ERROR),
            ("12.345.678-5", RUT_FORMAT_ERROR),
            ("12345678-4", RUT_CHECK_DIGIT_ERROR),
            ("1234567X-5", RUT_FORMAT_ERROR),
        )
        for index, (rut, expected_error) in enumerate(invalid_inputs):
            with self.subTest(rut=rut):
                response = self.client.post(
                    reverse("user_create"),
                    self.registration_data(username=f"invalid_rut_{index}", rut=rut),
                )
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, expected_error)
                self.assertEqual(response.content.decode().count(expected_error), 1)
                if rut:
                    self.assertNotContains(response, RUT_REQUIRED_ERROR)
                self.assertFalse(
                    User.objects.filter(username=f"invalid_rut_{index}").exists()
                )

    def test_registration_normalizes_lowercase_k_and_persists_canonical_rut(self):
        response = self.client.post(
            reverse("user_create"),
            self.registration_data(username="rut_lowercase_k", rut="10000013-k"),
        )

        self.assertRedirects(response, reverse("user_list"))
        student = User.objects.get(username="rut_lowercase_k")
        self.assertEqual(student.rut, "10000013-K")

    def test_registration_rejects_duplicate_of_legacy_dotted_rut(self):
        User.objects.create_user(
            username="legacy_dotted_student",
            password=PASSWORD,
            rut="12.345.678-5",
            role=User.Role.ALUMNO,
        )

        response = self.client.post(
            reverse("user_create"),
            self.registration_data(username="duplicate_canonical", rut="12345678-5"),
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, RUT_DUPLICATE_ERROR)
        self.assertFalse(User.objects.filter(username="duplicate_canonical").exists())
        self.assertEqual(
            User.objects.get(username="legacy_dotted_student").rut,
            "12.345.678-5",
        )

    def test_editing_student_saves_normalized_rut(self):
        student = User.objects.create_user(
            username="student_to_edit",
            password=PASSWORD,
            rut="12345678-5",
            role=User.Role.ALUMNO,
            is_regular_student=True,
        )
        data = self.registration_data(
            username=student.username,
            rut="10000013-k",
        )
        data["password"] = ""
        data["password_confirmation"] = ""

        response = self.client.post(
            reverse("user_edit", args=[student.pk]),
            data,
        )

        self.assertRedirects(response, reverse("user_list"))
        student.refresh_from_db()
        self.assertEqual(student.rut, "10000013-K")


class AssistedRutLookupRegressionTests(TestCase):
    def setUp(self):
        self.secretary = User.objects.create_user(
            username="inc002_secretary",
            password=PASSWORD,
            role=User.Role.SECRETARIA,
        )
        self.student = User.objects.create_user(
            username="legacy_assisted_student",
            password=PASSWORD,
            first_name="Alumno",
            last_name="Legado",
            rut="12.000.001-2",
            role=User.Role.ALUMNO,
            is_regular_student=True,
        )
        self.room = Room.objects.create(
            name="Sala INC-002",
            code="INC002",
            capacity=10,
            is_active=True,
        )
        self.client.force_login(self.secretary)

    def test_assisted_reservation_finds_legacy_dotted_rut_using_canonical_input(self):
        response = self.client.post(
            reverse("assisted_reservation"),
            {
                "rut": "12000001-2",
                "room": self.room.pk,
                "date": (date.today() + timedelta(days=3)).isoformat(),
                "start_time": time(10, 0).strftime("%H:%M"),
                "end_time": time(11, 0).strftime("%H:%M"),
                "attendees_count": 1,
            },
        )

        self.assertRedirects(response, reverse("my_reservations"))
        reservation = Reservation.objects.get(student=self.student)
        self.assertEqual(reservation.created_by, self.secretary)
        self.assertEqual(reservation.room, self.room)
