from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import datetime, timedelta
from rooms.models import Room
from users.models import User
from reservations.models import Reservation
from audit.models import AuditLog
from reservations.email import send_reservation_confirmation


def validate_and_create_reservation(student, created_by, room, date, start_time, end_time, attendees_count):
    """
    Valida todas las reglas de negocio en backend y crea una reserva de forma atómica.
    """
    # 1. Validación de Bloqueo Temporal (3 días por No-Show)
    if student.is_blocked():
        blocked_str = student.blocked_until.strftime('%d/%m/%Y a las %H:%M')
        raise ValidationError(f"El alumno tiene un bloqueo vigente hasta {blocked_str}.")

    # 2. Estado de la Sala
    if not room.is_active:
        raise ValidationError("La sala seleccionada no se encuentra activa para reservas.")

    # 3. Validación de Fechas y Horarios válidos
    now = timezone.now()
    today = now.date()
    if date < today:
        raise ValidationError("No se pueden realizar reservas para fechas pasadas.")

    if start_time >= end_time:
        raise ValidationError("La hora de inicio debe ser anterior a la hora de término.")

    duration = datetime.combine(date, end_time) - datetime.combine(date, start_time)
    if duration > timedelta(hours=1):
        raise ValidationError("La duración máxima de una reserva es de 1 hora.")

    # Si la reserva es para hoy, validar que la hora de inicio no haya pasado
    start_dt = timezone.make_aware(datetime.combine(date, start_time))
    if date == today and start_dt < now:
        raise ValidationError("La hora de inicio seleccionada ya ha transcurrido.")

    # 4. Capacidad de la Sala (RB07)
    if attendees_count <= 0:
        raise ValidationError("Debe indicar al menos 1 asistente.")
    if attendees_count > room.capacity:
        raise ValidationError(f"La sala no tiene capacidad suficiente (Capacidad máxima: {room.capacity}).")

    # Transacción atómica y control de concurrencia
    with transaction.atomic():
        # Lock every user row referenced by the new reservation in stable order.
        student_id = student.pk
        created_by_id = created_by.pk
        locked_users = {
            user.pk: user
            for user in (
                User.objects.select_for_update()
                .filter(pk__in={student_id, created_by_id})
                .order_by('pk')
            )
        }
        student = locked_users.get(student_id)
        created_by = locked_users.get(created_by_id)
        if student is None or created_by is None:
            raise ValidationError("El alumno o usuario creador ya no existe.")
        room = Room.objects.select_for_update().get(pk=room.pk)

        if student.role != User.Role.ALUMNO:
            raise ValidationError("Solo los alumnos pueden realizar reservas.")
        if not student.is_active:
            raise ValidationError("El alumno no está habilitado para realizar reservas.")
        if student.is_blocked():
            blocked_str = student.blocked_until.strftime('%d/%m/%Y a las %H:%M')
            raise ValidationError(f"El alumno tiene un bloqueo vigente hasta {blocked_str}.")
        if not room.is_active:
            raise ValidationError("La sala seleccionada no se encuentra activa para reservas.")

        # 5. Límite diario de 2 reservas por alumno (RB05)
        existing_today_count = Reservation.objects.filter(
            student=student,
            date=date,
            status=Reservation.Status.CONFIRMADA
        ).count()

        if existing_today_count >= 2:
            raise ValidationError("El alumno ya tiene 2 reservas para este día.")

        # 6. Conflicto de Sala (RB04/RB09) - Sala ya reservada en ese horario
        room_conflict = Reservation.objects.filter(
            room=room,
            date=date,
            status=Reservation.Status.CONFIRMADA,
            start_time__lt=end_time,
            end_time__gt=start_time
        ).exists()

        if room_conflict:
            raise ValidationError("La sala ya fue reservada para ese horario.")

        # 7. Solapamiento de Horario del Alumno (RB06) - Mismo alumno en salas distintas
        student_conflict = Reservation.objects.filter(
            student=student,
            date=date,
            status=Reservation.Status.CONFIRMADA,
            start_time__lt=end_time,
            end_time__gt=start_time
        ).exists()

        if student_conflict:
            raise ValidationError("El alumno ya posee una reserva superpuesta en ese horario.")

        # 8. Reservas Consecutivas del Alumno (RB06/RB13) - Mismo alumno termina/empieza justo al mismo tiempo
        consecutive_conflict = Reservation.objects.filter(
            student=student,
            date=date,
            status=Reservation.Status.CONFIRMADA
        ).filter(
            models_q_consecutive(start_time, end_time)
        ).exists()

        if consecutive_conflict:
            raise ValidationError("No se permiten reservas consecutivas.")

        # Crear reserva confirmada
        reservation = Reservation.objects.create(
            student=student,
            created_by=created_by,
            room=room,
            date=date,
            start_time=start_time,
            end_time=end_time,
            attendees_count=attendees_count,
            status=Reservation.Status.CONFIRMADA
        )

        AuditLog.objects.create(
            user=created_by,
            action="Reserva Creada",
            entity_affected=f"Reserva #{reservation.pk}",
            details=f"Reserva creada para alumno {student.username} en sala {room.code}.",
            metadata={
                "event_type": "reservation.created",
                "entity_type": "reservation",
                "entity_id": reservation.pk,
                "room_id": reservation.room_id,
            },
        )
        transaction.on_commit(
            lambda reservation=reservation: send_reservation_confirmation(reservation)
        )

        return reservation


def models_q_consecutive(start_time, end_time):
    from django.db.models import Q
    return Q(end_time=start_time) | Q(start_time=end_time)


def cancel_reservation(reservation, user):
    """
    Cancela una reserva verificando la regla de 24 horas y permisos.
    """
    with transaction.atomic():
        reservation = Reservation.objects.select_for_update().select_related(
            'student', 'room'
        ).get(pk=reservation.pk)
        if reservation.status != Reservation.Status.CONFIRMADA:
            raise ValidationError("Solo se pueden cancelar reservas en estado Confirmada.")

        if not (user == reservation.student or user.is_secretaria() or user.is_administrador()):
            raise ValidationError("No tiene permisos para cancelar esta reserva.")

        if not reservation.can_be_cancelled():
            raise ValidationError("La reserva no puede cancelarse porque faltan menos de 24 horas.")

        reservation.status = Reservation.Status.CANCELADA
        reservation.save(update_fields=['status', 'updated_at'])

        AuditLog.objects.create(
            user=user,
            action="Reserva Cancelada",
            entity_affected=f"Reserva #{reservation.pk}",
            details=f"Usuario {user.username} canceló la reserva para la sala {reservation.room.code}",
            metadata={
                "event_type": "reservation.cancelled",
                "entity_type": "reservation",
                "entity_id": reservation.pk,
                "room_id": reservation.room_id,
            },
        )

    return reservation


def register_noshow(reservation, registered_by_user):
    """
    Registra No-Show en una reserva terminada y aplica el bloqueo de 3 días al alumno.
    Solo personal autorizado (Secretaría / Administrador).
    """
    with transaction.atomic():
        registered_by_user = User.objects.select_for_update().filter(
            pk=registered_by_user.pk
        ).first()
        if not registered_by_user or not (
            registered_by_user.is_secretaria()
            or registered_by_user.is_administrador()
        ):
            raise ValidationError("No tiene autorización para registrar No-Show.")

        reservation = Reservation.objects.select_for_update().select_related(
            'student', 'room'
        ).get(pk=reservation.pk)
        if not reservation.can_be_marked_noshow():
            raise ValidationError("Solo se puede registrar No-Show en reservas confirmadas que ya hayan finalizado.")

        student = User.objects.select_for_update().get(pk=reservation.student_id)
        reservation.student = student
        reservation.status = Reservation.Status.NO_SHOW
        reservation.noshow_registered_by = registered_by_user
        reservation.noshow_registered_at = timezone.now()
        reservation.save(update_fields=['status', 'noshow_registered_by', 'noshow_registered_at', 'updated_at'])

        # Aplicar restricción temporal de 3 días al alumno
        student.apply_noshow_block()

        AuditLog.objects.create(
            user=registered_by_user,
            action="Registro No-Show",
            entity_affected=f"Reserva #{reservation.pk} (Alumno {reservation.student.username})",
            details=f"No-Show registrado. Bloqueo de 3 días aplicado al alumno {student.username} hasta {student.blocked_until}",
            metadata={
                "event_type": "reservation.no_show",
                "entity_type": "reservation",
                "entity_id": reservation.pk,
                "room_id": reservation.room_id,
            },
        )

    return reservation
