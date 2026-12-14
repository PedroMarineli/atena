from django import forms
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from .models import User, Organization

INPUT_CLASSES = 'mt-1 block w-full rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-900 tabular-nums transition-colors placeholder:text-slate-400 focus:border-slate-900 focus:outline-none focus:ring-1 focus:ring-slate-900'
SELECT_CLASSES = 'mt-1 block w-full rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-900 tabular-nums transition-colors focus:border-slate-900 focus:outline-none focus:ring-1 focus:ring-slate-900'
FILE_CLASSES = 'mt-1 block w-full text-sm text-slate-600 file:mr-3 file:py-1.5 file:px-3 file:rounded-md file:border file:border-slate-300 file:text-xs file:font-medium file:bg-slate-50 file:text-slate-800 hover:file:bg-slate-100 transition-colors'
CHECKBOX_CLASSES = 'h-4 w-4 rounded border-slate-300 text-slate-900 focus:ring-slate-900/20'

class OrganizationForm(forms.ModelForm):
    class Meta:
        model = Organization
        fields = ('name', 'logo', 'cnpj', 'phone', 'email', 'address', 'pix_key', 'receipt_footer_text')
        widgets = {
            'name': forms.TextInput(attrs={'class': INPUT_CLASSES}),
            'logo': forms.FileInput(attrs={'class': FILE_CLASSES}),
            'cnpj': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': '00.000.000/0000-00'}),
            'phone': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': '(00) 00000-0000'}),
            'email': forms.EmailInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'contato@empresa.com'}),
            'address': forms.Textarea(attrs={'class': INPUT_CLASSES, 'rows': 3}),
            'pix_key': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Chave CNPJ, e-mail, telefone ou aleatória'}),
            'receipt_footer_text': forms.Textarea(attrs={'class': INPUT_CLASSES, 'rows': 3}),
        }

class CustomUserCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('email', 'first_name', 'last_name', 'role')
        widgets = {
            'email': forms.EmailInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'usuario@empresa.com'}),
            'first_name': forms.TextInput(attrs={'class': INPUT_CLASSES}),
            'last_name': forms.TextInput(attrs={'class': INPUT_CLASSES}),
            'role': forms.Select(attrs={'class': SELECT_CLASSES}),
        }

class CustomUserChangeForm(UserChangeForm):
    password = None  # Remove password from the form

    class Meta:
        model = User
        fields = ('email', 'first_name', 'last_name', 'role', 'is_active')
        widgets = {
            'email': forms.EmailInput(attrs={'class': INPUT_CLASSES}),
            'first_name': forms.TextInput(attrs={'class': INPUT_CLASSES}),
            'last_name': forms.TextInput(attrs={'class': INPUT_CLASSES}),
            'role': forms.Select(attrs={'class': SELECT_CLASSES}),
            'is_active': forms.CheckboxInput(attrs={'class': CHECKBOX_CLASSES}),
        }
