from rest_framework import permissions
from django.core.cache import cache
class IsCourier(permissions.BasePermission):
    def has_permission(self, request, _view):
        return (
            request.user
            and request.user.is_authenticated
            and hasattr(request.user, "courier")
        )
from django.conf import settings #TODO remove from PRODUCTION
class HasValidPreAuthToken(permissions.BasePermission):
    def has_permission(self, request, _view):
        token = request.headers.get("X-Pre-Auth-Token")

        if not token:
            return False

        data = cache.get(f"pre_auth_{token}")

        if not data:
            return False

        request.pre_auth_token = token
        request.pre_auth_data = data

        return True