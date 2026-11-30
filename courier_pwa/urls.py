"""
A frontend URL-jei. A projekt gyökér urls.py-jában így kell bekötni:

    path("", include("courier_pwa.urls")),

A /sw.js és a /manifest.webmanifest szándékosan a gyökérről szolgál ki:
a Service Worker scope-ja az útvonalától függ, ezért a "/" scope-hoz
a "/sw.js" útvonal kell.
"""
from django.urls import path

from . import views

app_name = "courier_pwa"

urlpatterns = [
    path("", views.auth_shell, name="auth"),            # kijelentkezett állapot (login, regisztráció)
    path("app/", views.app_shell, name="app"),          # bejelentkezett állapot (hash-router)
    path("offline/", views.offline_page, name="offline"),
    path("sw.js", views.service_worker, name="sw"),
    path("manifest.webmanifest", views.manifest, name="manifest"),
]
