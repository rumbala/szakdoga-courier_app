"""
URL configuration for courier project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path

# urls.py (csak fejlesztési környezetben)
from django.conf import settings
from django.conf.urls.static import static

from django.urls import include, path
urlpatterns = [
    path('admin/', admin.site.urls),
    path('datas/', include("database.urls")),
    path('api-auth/', include('rest_framework.urls')), #restframework login-out panel
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

############x

from django.contrib.auth.models import User
from rest_framework import routers, serializers, viewsets


# Serializers define the API representation.
class UserSerializer(serializers.HyperlinkedModelSerializer):
    class Meta:
        model = User
        fields = ["url", "username", "password", "email", "is_staff"]
        extra_kwargs = {
            #"password": {"write_only": True}
        }
    def create(self, validated_data):
        # Kivesszük a jelszót a nyers adatok közül
        password = validated_data.pop("password", None)
        # Létrehozzuk a felhasználót a többi adattal
        user = super().create(validated_data)

        # Ha volt megadva jelszó, titkosítva elmentjük
        if password:
            user.set_password(password)
            user.save()

        return user
    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        user = super().update(instance, validated_data)

        if password:
            user.set_password(password)
            user.save()

        return user

# ViewSets define the view behavior.
class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer


# Routers provide an easy way of automatically determining the URL conf.
router = routers.DefaultRouter()
router.register(r"users", UserViewSet)

# Wire up our API using automatic URL routing.
# Additionally, we include login URLs for the browsable API.
urlpatterns = [
    path('admin/', admin.site.urls),
    path('datas/', include("database.urls")),
    path('api-auth/', include('rest_framework.urls')), #restframework login-out panel
        #new
    path("", include(router.urls)),
    path("api-auth/", include("rest_framework.urls", namespace="rest_framework")),
]