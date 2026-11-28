from django.contrib.auth import get_user_model

from rooms.models import Room


User = get_user_model()
password = "PerfEvalOnly2026!"

for index in range(100):
    username = f"perf_user_{index:03d}"
    user, _ = User.objects.get_or_create(
        username=username,
        defaults={
            "first_name": f"Performance{index}",
            "last_name": "Evaluation",
            "role": User.Role.ALUMNO,
            "is_regular_student": True,
            "is_active": True,
        },
    )
    user.set_password(password)
    user.save(update_fields=["password"])

    Room.objects.get_or_create(
        code=f"PERF-{index + 1:03d}",
        defaults={
            "name": f"Performance Test Room {index + 1:03d}",
            "capacity": 30,
            "description": "Fictitious data for isolated performance evaluation.",
            "is_active": True,
        },
    )

print("Seeded 100 fictitious active student accounts and 100 active rooms.")
