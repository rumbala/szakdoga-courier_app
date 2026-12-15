from django.urls import path

from . import views

from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static

from .views import (ActiveTaskView, CourierLoginView, CourierPositionView, CourierRegistrationView, CourierSelect2FAView,CourierLoginWith2FAView,
CourierProfileView,CourierLogoutView,CourierStatusView,CourierDeliveryAreasView, CourierTaskAcceptView, CourierTaskCompleteView, CourierTaskRejectView,CourierZoneView,CourierTaskOfferedView,
CourierPushSubscribeView)
from rest_framework_simplejwt.views import TokenRefreshView

urlpatterns = [
    path('courier/register/',CourierRegistrationView.as_view(),name='courier-register'),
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

    path("courier/push/subscribe/",CourierPushSubscribeView.as_view(),name="courier-push-subscription"),
    path("courier/tasks/offered/",CourierTaskOfferedView.as_view(),name="courier-task-offered"),
    path("courier/tasks/<int:assignment_id>/accept/",CourierTaskAcceptView.as_view(),name="courier-task-accept"),
    path("courier/tasks/<int:assignment_id>/reject/",CourierTaskRejectView.as_view(),name="courier-task-reject"),
    path("courier/tasks/<int:assignment_id>/complete/",CourierTaskCompleteView.as_view(),name="courier-task-complete"),

    path("courier/tasks/active/",ActiveTaskView.as_view(),name="courier-task-active"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)