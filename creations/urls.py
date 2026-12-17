from django.urls import path

from . import views

urlpatterns = [
    path("", views.feed, name="feed"),
    path("creation/<int:pk>/", views.creation_detail, name="creation_detail"),
    path("creation/<int:pk>/favori/", views.toggle_favorite, name="toggle_favorite"),
    path("creation/<int:pk>/whatsapp/", views.contact_creation, name="contact_creation"),
    path("pro/<slug:slug>/", views.pro_detail, name="pro_detail"),
    path("pro/<slug:slug>/whatsapp/", views.contact_pro, name="contact_pro"),
    path("mes-inspirations/", views.favorites, name="favorites"),
    path("espace-pro/", views.dashboard, name="dashboard"),
    path("espace-pro/creations/nouvelle/", views.creation_create, name="creation_create"),
    path("espace-pro/creations/<int:pk>/modifier/", views.creation_edit, name="creation_edit"),
    path("espace-pro/creations/<int:pk>/supprimer/", views.creation_delete, name="creation_delete"),
]
