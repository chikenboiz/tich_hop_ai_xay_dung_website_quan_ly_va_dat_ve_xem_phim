from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True, label="Địa chỉ Email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Simplify username help text as requested
        self.fields['username'].help_text = "Tên đăng nhập dùng để truy cập hệ thống."
        # Add Bootstrap-like classes for easier styling if needed
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-input-premium'})

    class Meta:
        model = User
        fields = ["username", "email", "first_name", "last_name"]
