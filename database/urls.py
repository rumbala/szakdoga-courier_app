from django.urls import path

from . import views

from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static

from .views import (CourierLoginView, CourierPositionView, CourierRegistrationView, CourierSelect2FAView,CourierLoginWith2FAView,
CourierProfileView,CourierLogoutView,CourierStatusView,CourierDeliveryAreasView,CourierZoneView,CourierTaskOfferedView,
CourierPushSubscribeView)
from rest_framework_simplejwt.views import TokenRefreshView

urlpatterns = [
    #path("", views.index, name="index"), -> API végpontko külön jönnek majd API-val
    path('couriers/register/',CourierRegistrationView.as_view(),name='courier-register'),
    path('courier/login/',CourierLoginView.as_view(),name='courier-login'),
    path("courier/logout/",CourierLogoutView.as_view(),name="courier-logout"),
    path('courier/login/2famethod/select/',CourierSelect2FAView.as_view(),name='courier-2fa-select'),
    path('courier/login/2famethod/auth/',CourierLoginWith2FAView.as_view(),name='courier-2fa-auth'),
    
    path("courier/position/",CourierPositionView.as_view(),name="courier-position"),
    path("token/refresh/",TokenRefreshView.as_view(),name="jwt-renew-by-refresh"),
    path("courier/profile/",CourierProfileView.as_view(),name="courier-profile"),
    path("courier/availability/",CourierStatusView.as_view(),name="courier-status"),
    path("courier/delivery-areas/",CourierDeliveryAreasView.as_view(),name="courier-delivery-areas"),
    path("courier/zones/",CourierZoneView.as_view(),name="courier-zones"),
    
    path("courier/tasks/offered/",CourierTaskOfferedView.as_view(),name="courier-task-offered"),
    path("courier/push-subscription/",CourierPushSubscribeView.as_view(),name="courier-push-subscription"),
    
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)