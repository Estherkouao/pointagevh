from django import forms


class LoginForm(forms.Form):
    username = forms.CharField(label="Nom d'utilisateur", max_length=150)
    password = forms.CharField(
        label="Mot de passe",
        widget=forms.PasswordInput,
    )

