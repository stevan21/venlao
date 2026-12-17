from datetime import timedelta
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.files.storage import default_storage
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import HttpResponseRedirect, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.models import CATEGORY_LABELS, PROFESSION_HINTS, ProProfile, Profession

from .forms import CreationForm
from .models import ContactEvent, Creation, Favorite
from .utils import resolve_city

PAGE_SIZE = 30


def _fav_ids(request):
    if not request.user.is_authenticated:
        return set()
    return set(request.user.favorites.values_list("creation_id", flat=True))


def feed(request):
    city = resolve_city(request)
    cat = request.GET.get("cat", "")
    if cat not in Profession.values:
        cat = ""
    q = request.GET.get("q", "").strip()

    qs = Creation.objects.visible()
    if cat:
        qs = qs.filter(category=cat)
    if q:
        qs = qs.filter(
            Q(title__icontains=q) | Q(description__icontains=q)
            | Q(pro__business_name__icontains=q) | Q(pro__district__icontains=q)
        )

    scope = Creation.objects.visible()
    if city:
        scope = scope.filter(pro__city=city)
    counts = dict(scope.order_by().values_list("category").annotate(n=Count("id")))
    chips = [("", "Tout", sum(counts.values()))] + [(code, CATEGORY_LABELS[code], counts.get(code, 0)) for code in Profession.values]

    here = qs.filter(pro__city=city) if city else qs
    page = Paginator(here, PAGE_SIZE).get_page(request.GET.get("page"))

    elsewhere, elsewhere_cities = [], []
    if city and not page.has_next():
        elsewhere = list(qs.exclude(pro__city=city)[:24])
        elsewhere_cities = list(dict.fromkeys(c.pro.city.name for c in elsewhere))

    return render(request, "creations/feed.html", {
        "page": page, "chips": chips, "cat": cat, "q": q, "city": city,
        "elsewhere": elsewhere, "elsewhere_cities": elsewhere_cities, "fav_ids": _fav_ids(request),
        "jobs": [(p.label, PROFESSION_HINTS[p]) for p in Profession],
    })


def creation_detail(request, pk):
    creation = get_object_or_404(Creation.objects.visible(), pk=pk)
    more = Creation.objects.visible().filter(category=creation.category).exclude(pk=pk)[:12]
    return render(request, "creations/detail.html", {
        "c": creation, "pro": creation.pro, "more": more, "fav_ids": _fav_ids(request),
    })


def pro_detail(request, slug):
    pro = get_object_or_404(ProProfile.objects.select_related("city"), slug=slug, is_active=True)
    creations = pro.creations.visible()
    return render(request, "creations/pro_detail.html", {"pro": pro, "creations": creations, "fav_ids": _fav_ids(request)})


def contact_creation(request, pk):
    creation = get_object_or_404(Creation.objects.visible(), pk=pk)
    ContactEvent.objects.create(pro=creation.pro, creation=creation, user=_user_or_none(request))
    return HttpResponseRedirect(creation.pro.whatsapp_link(creation.whatsapp_message()))


def contact_pro(request, slug):
    pro = get_object_or_404(ProProfile, slug=slug, is_active=True)
    ContactEvent.objects.create(pro=pro, user=_user_or_none(request))
    return HttpResponseRedirect(pro.whatsapp_link("Bonjour, je vous ai trouvée sur Venlao."))


def _user_or_none(request):
    return request.user if request.user.is_authenticated else None


@login_required
def toggle_favorite(request, pk):
    creation = get_object_or_404(Creation.objects.visible(), pk=pk)
    if request.method != "POST":
        return redirect(creation)
    fav, created = Favorite.objects.get_or_create(user=request.user, creation=creation)
    if not created:
        fav.delete()
    if request.headers.get("x-requested-with") == "fetch":
        return JsonResponse({"saved": created, "count": request.user.favorites.count()})
    return redirect(request.POST.get("next") or creation.get_absolute_url())


@login_required
def favorites(request):
    creations = Creation.objects.visible().filter(favorites__user=request.user).order_by("-favorites__created_at")
    return render(request, "creations/favorites.html", {"creations": creations, "fav_ids": _fav_ids(request)})


# ----- Espace pro -----

def pro_required(view):
    @login_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        pro = getattr(request.user, "pro_profile", None)
        if pro is None:
            messages.info(request, "Créez d’abord votre espace pro.")
            return redirect("signup_pro")
        request.pro = pro
        return view(request, *args, **kwargs)
    return wrapper


@pro_required
def dashboard(request):
    pro = request.pro
    creations = pro.creations.annotate(
        n_contacts=Count("contact_events", distinct=True), n_favs=Count("favorites", distinct=True)
    )
    since = timezone.now() - timedelta(days=30)
    stats = {
        "published": pro.creations.filter(is_published=True).count(),
        "contacts_30": pro.contact_events.filter(created_at__gte=since).count(),
        "favs": Favorite.objects.filter(creation__pro=pro).count(),
    }
    return render(request, "creations/dashboard.html", {"pro": pro, "creations": creations, "stats": stats})


@pro_required
def creation_create(request):
    form = CreationForm(request.POST or None, request.FILES or None, pro=request.pro)
    if request.method == "POST" and form.is_valid():
        creation = form.save(commit=False)
        creation.pro = request.pro
        creation.save()
        messages.success(request, "Création publiée !")
        return redirect("dashboard")
    return render(request, "creations/creation_form.html", {"form": form})


@pro_required
def creation_edit(request, pk):
    creation = get_object_or_404(Creation, pk=pk, pro=request.pro)
    old_image = creation.image.name
    form = CreationForm(request.POST or None, request.FILES or None, instance=creation, pro=request.pro)
    if request.method == "POST" and form.is_valid():
        creation = form.save()
        if old_image and creation.image.name != old_image:
            default_storage.delete(old_image)
        messages.success(request, "Création mise à jour.")
        return redirect("dashboard")
    return render(request, "creations/creation_form.html", {"form": form, "creation": creation})


@pro_required
def creation_delete(request, pk):
    creation = get_object_or_404(Creation, pk=pk, pro=request.pro)
    if request.method == "POST":
        creation.delete()
        messages.success(request, "Création supprimée.")
        return redirect("dashboard")
    return render(request, "creations/creation_confirm_delete.html", {"creation": creation})
