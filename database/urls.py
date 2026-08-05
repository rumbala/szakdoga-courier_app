from django.urls import path

from . import views

from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static

from .views import CourierRegistrationView


urlpatterns = [
    #path("", views.index, name="index"), -> API végpontko külön jönnek majd API-val
    #path('api/', include('database.urls')),
    path('admin/', admin.site.urls),
    path('couriers/register/',CourierRegistrationView.as_view(),name='courier-register'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)