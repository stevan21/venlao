from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import City, ProProfile, User


@admin.register(User)
class NyangaUserAdmin(UserAdmin):
    list_display = ("username", "first_name", "is_pro_display", "date_joined", "is_staff")
    search_fields = ("username", "first_name", "last_name", "pro_profile__business_name")

    @admin.display(boolean=True, description="pro")
    def is_pro_display(self, obj):
        return obj.is_pro


@admin.register(City)
class CityAdmin(admin.ModelAdmin):
    list_display = ("name", "country", "is_default", "order")
    list_editable = ("is_default", "order")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(ProProfile)
class ProProfileAdmin(admin.ModelAdmin):
    list_display = ("business_name", "profession", "city", "district", "whatsapp", "is_verified", "is_active", "created_at")
    list_filter = ("profession", "city", "is_verified", "is_active")
    search_fields = ("business_name", "district", "whatsapp", "user__username")
    raw_id_fields = ("user",)
    actions = ("verify", "suspend", "reactivate")

    @admin.action(description="Marquer comme vérifiées")
    def verify(self, request, qs):
        qs.update(is_verified=True)

    @admin.action(description="Suspendre (masquer du site)")
    def suspend(self, request, qs):
        qs.update(is_active=False)

    @admin.action(description="Réactiver")
    def reactivate(self, request, qs):
        qs.update(is_active=True)
