from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from .forms import ProProfileForm, SignupForm
from .models import PROFESSION_HINTS, Profession


def _next_url(request, default="feed"):
    nxt = request.POST.get("next") or request.GET.get("next")
    if nxt and url_has_allowed_host_and_scheme(nxt, {request.get_host()}, request.is_secure()):
        return nxt
    return default


def signup_client(request):
    if request.user.is_authenticated:
        return redirect("feed")
    form = SignupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f"Bienvenue {user.first_name} ! Enregistrez les créations qui vous inspirent.")
        return redirect(_next_url(request))
    return render(request, "accounts/signup_client.html", {"form": form, "next": _next_url(request, "")})


def signup_pro(request):
    """Inscription pro : crée le compte (si besoin) et le profil pro en une seule étape."""
    user = request.user if request.user.is_authenticated else None
    if user and user.is_pro:
        return redirect("dashboard")

    data = request.POST or None
    files = request.FILES or None
    user_form = None if user else SignupForm(data, prefix="u")
    pro_form = ProProfileForm(data, files, whatsapp_optional=True, prefix="p")

    if request.method == "POST":
        forms_ok = pro_form.is_valid() & (user_form is None or user_form.is_valid())
        if forms_ok:
            with transaction.atomic():
                if user is None:
                    user = user_form.save()
                profile = pro_form.save(commit=False)
                profile.user = user
                if not profile.whatsapp:
                    profile.whatsapp = user.username
                profile.save()
            login(request, user)
            messages.success(request, "Votre espace pro est prêt. Publiez votre première création !")
            return redirect("creation_create")

    jobs = [(p.label, PROFESSION_HINTS[p]) for p in Profession]
    return render(request, "accounts/signup_pro.html", {"user_form": user_form, "pro_form": pro_form, "jobs": jobs})


@login_required
def profile_edit(request):
    profile = getattr(request.user, "pro_profile", None)
    if profile is None:
        return redirect("signup_pro")
    form = ProProfileForm(request.POST or None, request.FILES or None, instance=profile)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Profil mis à jour.")
        return redirect("dashboard")
    return render(request, "accounts/profile_form.html", {"form": form})
