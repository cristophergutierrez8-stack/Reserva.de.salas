from concurrent.futures import ThreadPoolExecutor
from datetime import date, time, timedelta
from threading import Barrier
import unittest

from django.core.exceptions import ValidationError
from django.db import close_old_connections, connection, connections
from django.test import Client, TestCase, TransactionTestCase
from django.urls import reverse

from reservations.models import Reservation
from reservations.services import validate_and_create_reservation
from rooms.models import Room
from users.models import User


class ReservationPolicyEvaluationTests(TestCase):
    def setUp(self):
        self.student = User.objects.create_user(
            username="eval2_student",
            password="Eval2StrongPassword2026!",
            role=User.Role.ALUMNO,
            is_regular_student=True,
        )
        self.room = Room.objects.create(
            name="Evaluation room",
            code="EVAL-RES",
            capacity=10,
        )
        self.tomorrow = date.today() + timedelta(days=2)

    def reservation_data(self, room=None):
        return {
            "room": (room or self.room).pk,
            "date": self.tomorrow.isoformat(),
            "start_time": "10:00",
            "end_time": "11:00",
            "attendees_count": 1,
        }

    def test_eval2_07_observes_deactivation_with_confirmed_future_booking(self):
        """E2-07: Observe deactivation; no normative cancellation rule is specified."""
        admin = User.objects.create_superuser(
            username="eval2_room_admin",
            password="Eval2StrongPassword2026!",
            role=User.Role.ADMINISTRADOR,
        )
        reservation = Reservation.objects.create(
            student=self.student,
            created_by=self.student,
            room=self.room,
            date=self.tomorrow,
            start_time=time(10, 0),
            end_time=time(11, 0),
            attendees_count=1,
            status=Reservation.Status.CONFIRMADA,
        )
        client = Client()
        client.force_login(admin)

        response = client.post(reverse("room_toggle", args=[self.room.pk]))

        self.assertEqual(response.status_code, 302)
        self.room.refresh_from_db()
        reservation.refresh_from_db()
        self.assertFalse(self.room.is_active)
        self.assertEqual(reservation.status, Reservation.Status.CONFIRMADA)

    def test_eval2_08_active_student_can_book_without_rechecking_regularity(self):
        """Only assisted reservations recheck regularity; admins govern account access."""
        self.student.is_regular_student = False
        self.student.save(update_fields=["is_regular_student"])
        client = Client()
        client.force_login(self.student)

        response = client.post(
            reverse("create_reservation"),
            self.reservation_data(),
        )
        self.assertRedirects(response, reverse("my_reservations"))
        self.assertTrue(Reservation.objects.filter(student=self.student).exists())

    def test_direct_reservation_requires_an_active_student_account(self):
        inactive_student = User.objects.create_user(
            username="eval2_inactive_student",
            password="Eval2StrongPassword2026!",
            role=User.Role.ALUMNO,
            is_active=False,
        )
        secretary = User.objects.create_user(
            username="eval2_direct_secretary",
            password="Eval2StrongPassword2026!",
            role=User.Role.SECRETARIA,
        )

        for user in (inactive_student, secretary):
            with self.subTest(user=user.username):
                if user == inactive_student:
                    with self.assertRaisesMessage(
                        ValidationError,
                        "El alumno no está habilitado para realizar reservas.",
                    ):
                        validate_and_create_reservation(
                            student=user,
                            created_by=user,
                            room=self.room,
                            date=self.tomorrow,
                            start_time=time(10, 0),
                            end_time=time(11, 0),
                            attendees_count=1,
                        )
                    self.assertFalse(
                        Reservation.objects.filter(student=user).exists()
                    )
                    continue

                client = Client()
                client.force_login(user)
                response = client.post(
                    reverse("create_reservation"),
                    self.reservation_data(),
                )
                self.assertRedirects(response, reverse("dashboard"))
                self.assertFalse(Reservation.objects.filter(student=user).exists())

    def test_eval2_09_reservation_in_inactive_room_is_rejected(self):
        """E2-09: An inactive room must not be available for a new reservation."""
        self.room.is_active = False
        self.room.save(update_fields=["is_active"])
        client = Client()
        client.force_login(self.student)

        response = client.post(
            reverse("create_reservation"),
            self.reservation_data(),
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(Reservation.objects.filter(student=self.student).exists())
        self.assertContains(response, "Sala")


@unittest.skipUnless(
    connection.features.has_select_for_update,
    "Row-lock concurrency requires PostgreSQL or another supporting database.",
)
class ReservationConcurrencyEvaluationTests(TransactionTestCase):
    """PostgreSQL-backed concurrent requests for the same room and time slot."""

    def setUp(self):
        self.students = [
            User.objects.create_user(
                username=f"eval2_concurrent_{index}",
                password="Eval2StrongPassword2026!",
                role=User.Role.ALUMNO,
            )
            for index in range(2)
        ]
        self.room = Room.objects.create(
            name="Concurrent evaluation room",
            code="EVAL-CONCURRENT",
            capacity=10,
        )
        self.booking_date = date.today() + timedelta(days=2)
        self.barrier = Barrier(2, timeout=20)

    def submit_concurrent_request(self, student_id):
        close_old_connections()
        try:
            student = User.objects.get(pk=student_id)
            client = Client()
            client.force_login(student)
            self.barrier.wait()
            response = client.post(
                reverse("create_reservation"),
                {
                    "room": self.room.pk,
                    "date": self.booking_date.isoformat(),
                    "start_time": "10:00",
                    "end_time": "11:00",
                    "attendees_count": 1,
                },
            )
            return response.status_code
        finally:
            connections.close_all()

    def test_eval2_10_concurrent_same_slot_creates_one_reservation(self):
        """E2-10: PostgreSQL should serialize concurrent requests for one room slot."""
        with ThreadPoolExecutor(max_workers=2) as executor:
            statuses = list(
                executor.map(
                    self.submit_concurrent_request,
                    [student.pk for student in self.students],
                )
            )

        reservation_count = Reservation.objects.filter(
            room=self.room,
            date=self.booking_date,
            start_time=time(10, 0),
            end_time=time(11, 0),
            status=Reservation.Status.CONFIRMADA,
        ).count()
        self.assertCountEqual(statuses, [200, 302])
        self.assertEqual(reservation_count, 1)


class ReservationOwnershipEvaluationTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username="eval2_reservation_owner",
            password="Eval2StrongPassword2026!",
            role=User.Role.ALUMNO,
        )
        self.other_student = User.objects.create_user(
            username="eval2_other_student",
            password="Eval2StrongPassword2026!",
            role=User.Role.ALUMNO,
        )
        room = Room.objects.create(
            name="Ownership evaluation room",
            code="EVAL-OWNER",
            capacity=10,
        )
        self.reservation = Reservation.objects.create(
            student=self.owner,
            created_by=self.owner,
            room=room,
            date=date.today() + timedelta(days=3),
            start_time=time(10, 0),
            end_time=time(11, 0),
            attendees_count=1,
            status=Reservation.Status.CONFIRMADA,
        )
        self.client.force_login(self.other_student)

    def test_eval2_13_student_cannot_read_or_cancel_other_students_reservation(self):
        """E2-13: Students may read/cancel only their own reservations."""
        list_response = self.client.get(reverse("my_reservations"))
        self.assertNotContains(list_response, f"Reserva #{self.reservation.pk}")

        detail_response = self.client.get(
            reverse("reservation_detail", args=[self.reservation.pk])
        )
        self.assertRedirects(detail_response, reverse("my_reservations"))

        cancel_response = self.client.post(
            reverse("cancel_reservation", args=[self.reservation.pk])
        )
        self.assertRedirects(cancel_response, reverse("my_reservations"))
        self.reservation.refresh_from_db()
        self.assertEqual(self.reservation.status, Reservation.Status.CONFIRMADA)
