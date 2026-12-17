from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.core.exceptions import ValidationError

from .models import City, ProProfile, User
from .utils import normalize_phone


class PhoneLoginForm(AuthenticationForm):
    """Connexion avec le numéro de téléphone, quel que soit son format de saisie."""

    username = forms.CharField(
        label="Numéro de téléphone",
        widget=forms.TextInput(attrs={"autofocus": True, "inputmode": "tel", "autocomplete": "tel"}),
    )

    def clean(self):
        raw = self.cleaned_data.get("username")
        if raw:
            try:
                self.cleaned_data["username"] = normalize_phone(raw)
            except ValidationError:
                pass  # ex. un compte admin créé avec un identifiant classique
        return super().clean()


class SignupForm(UserCreationForm):
    first_name = forms.CharField(label="Votre prénom", max_length=60)
    phone = forms.CharField(
        label="Numéro de téléphone",
        help_text="Il vous sert d’identifiant pour vous connecter.",
        widget=forms.TextInput(attrs={"inputmode": "tel", "autocomplete": "tel", "placeholder": "+237 6 …"}),
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("first_name", "phone")

    def clean_phone(self):
        phone = normalize_phone(self.cleaned_data["phone"])
        if User.objects.filter(username=phone).exists():
            raise ValidationError("Un compte existe déjà avec ce numéro. Connectez-vous.")
        return phone

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data["phone"]
        if commit:
            user.save()
        return user


class ProProfileForm(forms.ModelForm):
    class Meta:
        model = ProProfile
        fields = (
            "profession", "business_name", "whatsapp", "city", "district",
            "experience_years", "default_delay", "references", "avatar",
        )
        widgets = {
            "profession": forms.RadioSelect(attrs={"class": "jobpick"}),
            "business_name": forms.TextInput(attrs={"placeholder": "Ex. Atelier Ngono"}),
            "whatsapp": forms.TextInput(attrs={"inputmode": "tel", "placeholder": "+237 6 …"}),
            "district": forms.TextInput(attrs={"placeholder": "Ex. Bastos"}),
            "default_delay": forms.TextInput(attrs={"placeholder": "Ex. 7 jours"}),
            "references": forms.Textarea(
                attrs={"rows": 3, "placeholder": "Ex. Robes de mariée, tenues de dot, formée à …"}
            ),
        }

    def __init__(self, *args, whatsapp_optional=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["city"].queryset = City.objects.all()
        self.fields["city"].empty_label = None
        default = City.objects.filter(is_default=True).first()
        if default and not self.instance.pk:
            self.fields["city"].initial = default.pk
        self.fields["profession"].choices = list(self.fields["profession"].choices)[1:]  # sans « --- »
        if whatsapp_optional:
            self.fields["whatsapp"].required = False
            self.fields["whatsapp"].help_text = "Laissez vide s’il est identique à votre numéro de téléphone."

    def clean_whatsapp(self):
        value = self.cleaned_data.get("whatsapp")
        return normalize_phone(value) if value else ""
