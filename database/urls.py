from django.urls import path

from . import views

from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static

from .views import CourierPositionView, CourierRegistrationView


urlpatterns = [
    #path("", views.index, name="index"), -> API végpontko külön jönnek majd API-val
    path('couriers/register/',CourierRegistrationView.as_view(),name='courier-register'),
    path("courier/position/",CourierPositionView.as_view(),name="courier-position")
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)