from django.contrib import admin
from django.utils.html import format_html

from .models import ContactEvent, Creation, Favorite


@admin.register(Creation)
class CreationAdmin(admin.ModelAdmin):
    list_display = ("thumb", "title", "pro", "category", "price_from", "is_published", "created_at")
    list_display_links = ("thumb", "title")
    list_filter = ("category", "is_published", "pro__city")
    search_fields = ("title", "description", "pro__business_name")
    list_editable = ("is_published",)
    raw_id_fields = ("pro",)

    @admin.display(description="photo")
    def thumb(self, obj):
        return format_html('<img src="{}" style="height:56px;border-radius:6px">', obj.image.url) if obj.image else ""


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ("creation", "user", "created_at")
    raw_id_fields = ("creation", "user")


@admin.register(ContactEvent)
class ContactEventAdmin(admin.ModelAdmin):
    list_display = ("pro", "creation", "user", "created_at")
    list_filter = ("pro__profession", "pro__city")
    date_hierarchy = "created_at"
    raw_id_fields = ("pro", "creation", "user")
