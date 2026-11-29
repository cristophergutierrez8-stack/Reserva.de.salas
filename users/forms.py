from django import forms
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from users.models import User
from users.rut import (
    RUT_REQUIRED_ERROR,
    normalize_rut,
)


class LoginForm(forms.Form):
    username = forms.CharField(
        label="Nombre de Usuario",
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ingrese su usuario',
            'required': True
        })
    )
    password = forms.CharField(
        label="Contraseña",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ingrese su contraseña',
            'required': True
        })
    )


class UserAdminForm(forms.ModelForm):
    password = forms.CharField(
        label="Contraseña",
        required=False,
        widget=forms.PasswordInput(attrs={'class': 'form-control'})
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk:
            self.fields['password'].required = True

    def clean_password(self):
        password = self.cleaned_data.get('password')
        if password:
            validate_password(password, user=self.instance)
        return password

    def clean_rut(self):
        rut = self.cleaned_data.get('rut')
        if not rut:
            return ''
        if self.data.get('role') != User.Role.ALUMNO:
            return rut.strip()
        try:
            return normalize_rut(rut)
        except ValidationError as error:
            raise forms.ValidationError(error.messages) from error

    def clean(self):
        cleaned_data = super().clean()
        if (
            cleaned_data.get('role') == User.Role.ALUMNO
            and not cleaned_data.get('rut')
        ):
            self.add_error('rut', RUT_REQUIRED_ERROR)
        return cleaned_data

    class Meta:
        model = User
        fields = ['username', 'email', 'rut', 'first_name', 'last_name', 'role', 'is_regular_student', 'is_active']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'rut': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '12345678-5'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'role': forms.Select(attrs={'class': 'form-select'}),
            'is_regular_student': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
