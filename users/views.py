from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.views import PasswordChangeView
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.db.models import Exists, OuterRef, Q
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST
from users.forms import LoginForm, UserAdminForm
from users.models import User
from reservations.models import Reservation
from rooms.models import Room
from audit.models import AuditLog
from django.utils import timezone


def login_view(request):
    if request.method == 'POST' and request.POST.get('switch'):
        if request.user.is_authenticated:
            AuditLog.objects.create(
                user=request.user,
                action="Cierre de sesión",
                entity_affected=f"Usuario #{request.user.pk}",
                metadata={
                    "event_type": "auth.logout",
                    "entity_type": "user",
                    "entity_id": request.user.pk,
                },
            )
        logout(request)
        messages.info(request, "Seleccione un nuevo usuario para iniciar sesión.")
        return redirect('login')

    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            user = authenticate(request, username=username, password=password)
            if user is not None:
                if not user.is_active:
                    messages.error(request, "Su cuenta de usuario se encuentra desactivada.")
                else:
                    login(request, user)
                    AuditLog.objects.create(
                        user=user,
                        action="Inicio de sesión",
                        entity_affected=f"Usuario #{user.pk}",
                        metadata={
                            "event_type": "auth.login",
                            "entity_type": "user",
                            "entity_id": user.pk,
                        },
                    )
                    messages.success(request, f"¡Bienvenido(a) {user.get_full_name() or user.username} ({user.get_role_display()})!")
                    return redirect('dashboard')
            else:
                messages.error(request, "Credenciales de inicio de sesión inválidas.")
    else:
        form = LoginForm()

    return render(request, 'users/login.html', {'form': form})


@require_POST
def logout_view(request):
    if request.user.is_authenticated:
        AuditLog.objects.create(
            user=request.user,
            action="Cierre de sesión",
            entity_affected=f"Usuario #{request.user.pk}",
            metadata={
                "event_type": "auth.logout",
                "entity_type": "user",
                "entity_id": request.user.pk,
            },
        )
    logout(request)
    messages.info(request, "Ha cerrado sesión correctamente.")
    return redirect('login')


class UserPasswordChangeView(PasswordChangeView):
    template_name = 'users/password_change_form.html'
    success_url = reverse_lazy('dashboard')

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        for field in form.fields.values():
            field.widget.attrs['class'] = 'form-control'
        return form


@login_required
def dashboard_view(request):
    user = request.user
    context = {'user': user}

    if user.is_alumno():
        # Reservas del alumno
        context['upcoming_reservations'] = Reservation.objects.filter(
            student=user,
            date__gte=timezone.now().date(),
            status=Reservation.Status.CONFIRMADA
        ).order_by('date', 'start_time')
        context['recent_history'] = Reservation.objects.filter(student=user).order_by('-date', '-start_time')[:5]

    if user.is_secretaria() or user.is_administrador():
        context['today_reservations_count'] = Reservation.objects.filter(
            date=timezone.now().date(),
            status=Reservation.Status.CONFIRMADA
        ).count()
        context['active_rooms_count'] = Room.objects.filter(is_active=True).count()
        context['blocked_users'] = User.objects.filter(blocked_until__gt=timezone.now())

    return render(request, 'users/dashboard.html', context)


@login_required
def user_list_view(request):
    if not request.user.is_administrador():
        messages.error(request, "Acceso no autorizado.")
        return redirect('dashboard')

    user_reservations = Reservation.objects.filter(
        Q(student_id=OuterRef('pk'))
        | Q(created_by_id=OuterRef('pk'))
        | Q(noshow_registered_by_id=OuterRef('pk'))
    )
    users_list = User.objects.annotate(
        has_business_records=Exists(user_reservations)
    ).order_by('username')
    return render(request, 'users/user_list.html', {'users_list': users_list})


@login_required
def user_create_view(request):
    if not request.user.is_administrador():
        messages.error(request, "Acceso no autorizado.")
        return redirect('dashboard')

    if request.method == 'POST':
        form = UserAdminForm(request.POST)
        if form.is_valid():
            new_user = form.save(commit=False)
            password = form.cleaned_data.get('password')
            if password:
                new_user.set_password(password)
            new_user.save()
            AuditLog.objects.create(
                user=request.user,
                action="Usuario Creado",
                entity_affected=f"Usuario #{new_user.pk}",
                details=f"Rol asignado: {new_user.get_role_display()}.",
                metadata={
                    "event_type": "user.created",
                    "entity_type": "user",
                    "entity_id": new_user.pk,
                },
            )
            messages.success(request, f"Usuario '{new_user.username}' creado exitosamente.")
            return redirect('user_list')
    else:
        form = UserAdminForm()

    return render(request, 'users/user_form.html', {'form': form, 'title': 'Crear Usuario'})


@login_required
def user_edit_view(request, user_id):
    if not request.user.is_administrador():
        messages.error(request, "Acceso no autorizado.")
        return redirect('dashboard')

    target_user = get_object_or_404(User, pk=user_id)

    if request.method == 'POST':
        form = UserAdminForm(request.POST, instance=target_user)
        if form.is_valid():
            updated_user = form.save(commit=False)
            password = form.cleaned_data.get('password')
            if password:
                updated_user.set_password(password)
            updated_user.save()
            AuditLog.objects.create(
                user=request.user,
                action="Usuario Modificado",
                entity_affected=f"Usuario #{updated_user.pk}",
                details=f"Rol actualizado: {updated_user.get_role_display()}.",
                metadata={
                    "event_type": "user.updated",
                    "entity_type": "user",
                    "entity_id": updated_user.pk,
                },
            )
            messages.success(request, f"Usuario '{updated_user.username}' actualizado exitosamente.")
            return redirect('user_list')
    else:
        form = UserAdminForm(instance=target_user)

    return render(request, 'users/user_form.html', {'form': form, 'title': f'Editar Usuario: {target_user.username}', 'target_user': target_user})


@login_required
@require_POST
def user_delete_view(request, user_id):
    if not request.user.is_administrador():
        messages.error(request, "Acceso no autorizado.")
        return redirect('dashboard')

    with transaction.atomic():
        target_user = get_object_or_404(
            User.objects.select_for_update(),
            pk=user_id,
        )
        if target_user.pk == request.user.pk:
            messages.error(request, "No puede eliminar su propia cuenta.")
            return redirect('user_list')

        has_business_records = Reservation.objects.filter(
            Q(student_id=target_user.pk)
            | Q(created_by_id=target_user.pk)
            | Q(noshow_registered_by_id=target_user.pk)
        ).exists()
        action = request.POST.get('action')

        if action == 'deactivate':
            if not has_business_records:
                messages.error(
                    request,
                    "La cuenta no tiene registros de negocio que requieran desactivación.",
                )
            elif not target_user.is_active:
                messages.info(request, "La cuenta ya se encuentra desactivada.")
            else:
                target_user.is_active = False
                target_user.save(update_fields=['is_active'])
                AuditLog.objects.create(
                    user=request.user,
                    action="Usuario Desactivado",
                    entity_affected=f"Usuario #{target_user.pk}",
                    details="Cuenta desactivada para conservar sus reservas e historial.",
                    metadata={
                        "event_type": "user.deactivated",
                        "entity_type": "user",
                        "entity_id": target_user.pk,
                    },
                )
                messages.success(
                    request,
                    f"Se desactivó la cuenta '{target_user.username}' para conservar su historial.",
                )
        elif action == 'delete':
            if has_business_records:
                messages.error(
                    request,
                    "No se puede eliminar definitivamente esta cuenta porque tiene reservas o registros de negocio asociados. Puede desactivarla.",
                )
            else:
                target_user_id = target_user.pk
                target_user.delete()
                AuditLog.objects.create(
                    user=request.user,
                    action="Usuario Eliminado",
                    entity_affected=f"Usuario #{target_user_id}",
                    details="Cuenta eliminada definitivamente; los registros de auditoría se conservaron.",
                    metadata={
                        "event_type": "user.deleted",
                        "entity_type": "user",
                        "entity_id": target_user_id,
                    },
                )
                messages.success(request, "La cuenta se eliminó definitivamente.")
        else:
            messages.error(request, "La operación solicitada no es válida.")

    return redirect('user_list')
