from django import forms


class SignupForm(forms.Form):
    name = forms.CharField(max_length=50)
    email = forms.EmailField()
