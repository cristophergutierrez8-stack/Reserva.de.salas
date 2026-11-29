from datetime import date, time, timedelta

from django.test import Client, TestCase
from django.urls import reverse

from audit.models import AuditLog
from reservations.models import Reservation
from rooms.models import Room
from users.models import User


class UserDeletionViewTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            username="deletion_admin",
            password="DeletionAdminPass123!",
            role=User.Role.ADMINISTRADOR,
        )
        self.target = User.objects.create_user(
            username="deletion_target",
            password="DeletionTargetPass123!",
            role=User.Role.ALUMNO,
            rut="10000013-K",
        )
        self.other_student = User.objects.create_user(
            username="deletion_other_student",
            password="DeletionOtherPass123!",
            role=User.Role.ALUMNO,
            rut="12345678-5",
        )
        self.room = Room.objects.create(
            name="Deletion test room",
            code="DELETE-TEST",
            capacity=10,
        )
        self.client = Client()
        self.client.force_login(self.admin)

    def create_reservation(
        self,
        student,
        created_by=None,
        noshow_registered_by=None,
        day_offset=1,
    ):
        return Reservation.objects.create(
            student=student,
            created_by=created_by or self.admin,
            noshow_registered_by=noshow_registered_by,
            room=self.room,
            date=date.today() + timedelta(days=day_offset),
            start_time=time(10, 0),
            end_time=time(11, 0),
            attendees_count=1,
        )

    def test_admin_can_delete_without_business_records_and_keeps_audit_logs(self):
        target_audit = AuditLog.objects.create(
            user=self.target,
            action="Inicio de sesión",
            entity_affected=f"Usuario #{self.target.pk}",
        )
        account_audit = AuditLog.objects.create(
            user=self.admin,
            action="Usuario Creado",
            entity_affected=f"Usuario #{self.target.pk}",
        )

        response = self.client.post(
            reverse("user_delete", args=[self.target.pk]),
            {"action": "delete"},
        )

        self.assertRedirects(response, reverse("user_list"))
        self.assertFalse(User.objects.filter(pk=self.target.pk).exists())
        target_audit.refresh_from_db()
        account_audit.refresh_from_db()
        self.assertIsNone(target_audit.user_id)
        self.assertEqual(account_audit.entity_affected, f"Usuario #{self.target.pk}")
        self.assertTrue(
            AuditLog.objects.filter(
                user=self.admin,
                action="Usuario Eliminado",
                entity_affected=f"Usuario #{self.target.pk}",
            ).exists()
        )

    def test_any_reservation_reference_blocks_permanent_deletion(self):
        reservation_creator = User.objects.create_user(
            username="deletion_creator",
            password="DeletionCreatorPass123!",
            role=User.Role.SECRETARIA,
        )
        noshow_recorder = User.objects.create_user(
            username="deletion_noshow_recorder",
            password="DeletionRecorderPass123!",
            role=User.Role.ADMINISTRADOR,
        )
        creator_reservation = self.create_reservation(
            student=self.other_student,
            created_by=reservation_creator,
            day_offset=2,
        )
        noshow_reservation = self.create_reservation(
            student=self.other_student,
            noshow_registered_by=noshow_recorder,
            day_offset=3,
        )
        student_reservation = self.create_reservation(student=self.target)

        for target in (self.target, reservation_creator, noshow_recorder):
            with self.subTest(target=target.username):
                response = self.client.post(
                    reverse("user_delete", args=[target.pk]),
                    {"action": "delete"},
                )
                self.assertRedirects(response, reverse("user_list"))
                self.assertTrue(User.objects.filter(pk=target.pk).exists())

        self.assertEqual(Reservation.objects.count(), 3)
        self.assertTrue(
            Reservation.objects.filter(pk=student_reservation.pk).exists()
        )
        self.assertTrue(
            Reservation.objects.filter(pk=creator_reservation.pk).exists()
        )
        self.assertTrue(
            Reservation.objects.filter(pk=noshow_reservation.pk).exists()
        )
        users_response = self.client.get(reverse("user_list"))
        annotated_users = {
            user.pk: user.has_business_records
            for user in users_response.context["users_list"]
        }
        self.assertTrue(annotated_users[self.target.pk])
        self.assertTrue(annotated_users[reservation_creator.pk])
        self.assertTrue(annotated_users[noshow_recorder.pk])

    def test_admin_can_deactivate_account_to_preserve_reservations(self):
        reservation = self.create_reservation(student=self.target)
        list_response = self.client.get(reverse("user_list"))

        self.assertContains(list_response, "No se puede eliminar definitivamente")
        self.assertContains(list_response, "Desactivar cuenta")
        response = self.client.post(
            reverse("user_delete", args=[self.target.pk]),
            {"action": "deactivate"},
        )

        self.assertRedirects(response, reverse("user_list"))
        self.target.refresh_from_db()
        self.assertFalse(self.target.is_active)
        self.assertTrue(Reservation.objects.filter(pk=reservation.pk).exists())
        self.assertTrue(
            AuditLog.objects.filter(
                user=self.admin,
                action="Usuario Desactivado",
                entity_affected=f"Usuario #{self.target.pk}",
            ).exists()
        )

    def test_admin_cannot_delete_own_account(self):
        response = self.client.post(
            reverse("user_delete", args=[self.admin.pk]),
            {"action": "delete"},
        )

        self.assertRedirects(response, reverse("user_list"))
        self.assertTrue(User.objects.filter(pk=self.admin.pk).exists())
        self.assertFalse(
            AuditLog.objects.filter(
                action="Usuario Eliminado",
                entity_affected=f"Usuario #{self.admin.pk}",
            ).exists()
        )

    def test_only_administrators_can_delete_users(self):
        secretary = User.objects.create_user(
            username="deletion_secretary",
            password="DeletionSecretaryPass123!",
            role=User.Role.SECRETARIA,
        )
        student_client = Client()
        student_client.force_login(self.other_student)
        secretary_client = Client()
        secretary_client.force_login(secretary)

        for client in (student_client, secretary_client):
            with self.subTest(user=client.session.get("_auth_user_id")):
                response = client.post(
                    reverse("user_delete", args=[self.target.pk]),
                    {"action": "delete"},
                )
                self.assertRedirects(response, reverse("dashboard"))
                self.assertTrue(User.objects.filter(pk=self.target.pk).exists())

    def test_delete_is_post_only_and_csrf_protected(self):
        delete_url = reverse("user_delete", args=[self.target.pk])
        self.assertEqual(self.client.get(delete_url).status_code, 405)

        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.admin)
        response = csrf_client.post(delete_url, {"action": "delete"})

        self.assertEqual(response.status_code, 403)
        self.assertTrue(User.objects.filter(pk=self.target.pk).exists())

    def test_user_list_displays_confirmation_and_responsive_actions(self):
        response = self.client.get(reverse("user_list"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "data-bs-toggle=\"modal\"", html=False)
        self.assertContains(response, "Eliminar definitivamente")
        self.assertContains(response, "aria-label=\"No puede eliminar su propia cuenta\"", html=False)
        self.assertContains(response, "table-responsive", html=False)
        self.assertContains(response, "flex-column flex-sm-row", html=False)
