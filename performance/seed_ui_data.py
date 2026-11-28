import os
from datetime import date, time, timedelta

from django.contrib.auth import get_user_model

from reservations.models import Reservation
from rooms.models import Room


User = get_user_model()
password = os.environ["UI_TEST_PASSWORD"]

users = {}
for username, role, first_name, rut in [
    ("ui_admin", User.Role.ADMINISTRADOR, "Admin", None),
    ("ui_secretaria", User.Role.SECRETARIA, "Secretaria", None),
    ("ui_student", User.Role.ALUMNO, "Alumno", "12000000-4"),
    ("ui_student_assisted", User.Role.ALUMNO, "Beneficiario", "12.000.001-2"),
    ("ui_noshow_student", User.Role.ALUMNO, "NoShow", "12000002-0"),
]:
    user, _ = User.objects.get_or_create(
        username=username,
        defaults={
            "first_name": first_name,
            "last_name": "Prueba",
            "email": f"{username}@example.invalid",
            "rut": rut,
            "role": role,
            "is_regular_student": True,
            "is_active": True,
        },
    )
    user.role = role
    user.is_regular_student = True
    user.is_active = True
    user.set_password(password)
    user.save()
    users[username] = user

rooms = []
for index in range(1, 4):
    room, _ = Room.objects.get_or_create(
        code=f"UI-{index:02d}",
        defaults={
            "name": f"Sala de Pruebas UI {index:02d}",
            "capacity": 20,
            "description": "Dato ficticio de evaluación de interfaz.",
            "is_active": True,
        },
    )
    rooms.append(room)

past_date = date.today() - timedelta(days=2)
Reservation.objects.get_or_create(
    student=users["ui_noshow_student"],
    created_by=users["ui_admin"],
    room=rooms[2],
    date=past_date,
    start_time=time(9, 0),
    end_time=time(10, 0),
    defaults={
        "attendees_count": 1,
        "status": Reservation.Status.CONFIRMADA,
    },
)

print("Seeded 5 fictitious users, 3 rooms, and one past reservation for No-Show UI checks.")
