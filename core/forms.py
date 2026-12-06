from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.core.exceptions import ValidationError
from .models import User, Availability, Activity


class PlainTextMixin:
    def clean(self):
        data = super().clean()
        for name, value in list(data.items()):
            if isinstance(value, str) and ('<' in value or '>' in value) and 'password' not in name:
                self.add_error(name, 'Use somente texto, sem marcações HTML.')
        return data


class SignupForm(PlainTextMixin, UserCreationForm):
    first_name = forms.CharField(label='Nome completo', max_length=150)
    email = forms.EmailField(label='E-mail')
    maior_de_16 = forms.BooleanField(required=False, label='Declaro que tenho mais de 16 anos.')

    class Meta:
        model = User
        fields = ['first_name', 'email', 'maior_de_16', 'password1', 'password2']

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError('Não foi possível cadastrar este e-mail. Confira os dados ou entre com sua conta.')
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = 'voluntario'
        if commit:
            user.save()
        return user


class EmailAuthenticationForm(AuthenticationForm):
    username = forms.EmailField(label='E-mail', widget=forms.EmailInput(attrs={'autocomplete': 'username'}))
    error_messages = {'invalid_login': 'Não foi possível entrar. Confira suas credenciais ou tente novamente mais tarde.',
                      'inactive': 'Não foi possível entrar. Confira suas credenciais ou tente novamente mais tarde.'}

    def clean_username(self):
        return self.cleaned_data['username'].strip().lower()


class AvailabilityForm(forms.ModelForm):
    class Meta:
        model = Availability
        fields = ['date', 'start_time', 'end_time']
        labels = {'date': 'Data disponível', 'start_time': 'Horário inicial', 'end_time': 'Horário final'}
        widgets = {'date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
                   'start_time': forms.TimeInput(attrs={'type': 'time'}, format='%H:%M'),
                   'end_time': forms.TimeInput(attrs={'type': 'time'}, format='%H:%M')}


class ActivityForm(PlainTextMixin, forms.ModelForm):
    class Meta:
        model = Activity
        fields = ['name', 'description', 'date', 'start_time', 'end_time', 'location', 'required_volunteers']
        labels = {'name': 'Nome da atividade', 'description': 'Descrição e orientações', 'date': 'Data',
                  'start_time': 'Início', 'end_time': 'Término', 'location': 'Local', 'required_volunteers': 'Vagas necessárias'}
        widgets = {'description': forms.Textarea(attrs={'rows': 3}),
                   'date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
                   'start_time': forms.TimeInput(attrs={'type': 'time'}, format='%H:%M'),
                   'end_time': forms.TimeInput(attrs={'type': 'time'}, format='%H:%M'),
                   'required_volunteers': forms.NumberInput(attrs={'min': 3})}
