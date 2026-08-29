from django.shortcuts import render

# Create your views here.
from django.http import HttpResponse
from rest_framework import generics
from rest_framework.permissions import AllowAny, IsAuthenticated

def index(request):
    return HttpResponse("Hello, world. You're at the polls index.")

# #for image handling
# from rest_framework import viewsets
# from .models import Image
# from .serializers import ImageSerializer
#  class ImageViewSet(viewsets.ModelViewSet):
#     queryset = Image.objects.all()
#     serializer_class = ImageSerializer
    
# init api_view 07.29
from rest_framework.decorators import api_view
from .serializers import CourierRegistrationSerializer
#----------------------------------------
#------Courier registration--------------
#----------------------------------------
from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny

from .serializers import (
    CourierRegistrationSerializer,
    CourierLoginSerializer,
    CourierSelect2FASerializer,
    CourierLoginWith2FASerializer,
    CourierPositionSerializer,
)
from .service.auth_service import CourierAuthService
#----------------------------------------
#------Courier login--------------
#----------------------------------------
from .service.permission_service import HasValidPreAuthToken 
class CourierRegistrationView(generics.CreateAPIView):
    serializer_class = CourierRegistrationSerializer
    permission_classes = [AllowAny]
    #nincs szükség perform_create felülírásra, serializer.create() már a service-t hívja

class CourierLoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = CourierLoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = CourierAuthService.login_start(
            username=serializer.validated_data["username"],
            password=serializer.validated_data["password"],
        )
        return Response(result, status=status.HTTP_200_OK)


class CourierSelect2FAView(APIView):
    permission_classes = [HasValidPreAuthToken]

    def post(self, request):
        serializer = CourierSelect2FASerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        CourierAuthService.send_and_cache_otp(
            pre_auth_token=serializer.validated_data["pre_auth_token"],
            two_fa_type=serializer.validated_data["two_fa_type"],
        )
        return Response({"status": "OTP elküldve."}, status=status.HTTP_200_OK)


class CourierLoginWith2FAView(APIView):
    permission_classes = [HasValidPreAuthToken]

    def post(self, request):
        serializer = CourierLoginWith2FASerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        tokens = CourierAuthService.verify_otp_and_generate_jwt(
            pre_auth_token=serializer.validated_data["pre_auth_token"],
            user_code=serializer.validated_data["otp_code"],
        )
        return Response(tokens, status=status.HTTP_200_OK)
#amit megjeleniteni akarunk azt is .model és a serializer hozzá https://www.youtube.com/watch?v=NoLF7Dlu5mc
#https://www.reddit.com/r/django/comments/s54925/is_there_an_easy_way_to_create_rest_apis_for_an/

#----------------------------------------
#-------------Courier position--------------
#----------------------------------------
from django.shortcuts import get_object_or_404
from .service.courier_service import CourierPositionService
from .models import Courier

class CourierPositionView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, courier_id):
        courier = get_object_or_404(Courier, pk=courier_id)

        if request.user.is_staff:
            position = CourierPositionService.get_live_position_for_admin(courier)
        else:
            customer = getattr(request.user, "customer", None)
            if not customer:
                return Response({"detail": "Csak vásárló vagy admin kérdezheti le a pozíciót."}, status=403)
            position = CourierPositionService.get_live_position_for_customer(
                    customer=customer, courier=courier
                )

        if not position:
            return Response(None, status=status.HTTP_200_OK)

        return Response(
            CourierPositionSerializer(position).data,
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        courier = getattr(request.user, "courier", None)
        if not courier:
            return Response({"detail": "Csak futár küldhet pozíciót."}, status=status.HTTP_403_FORBIDDEN)

        serializer = CourierPositionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        CourierPositionService.update_live_position(
            courier=courier,
            longitude=serializer.validated_data["longitude"],
            latitude=serializer.validated_data["latitude"],
        )
        return Response(status=status.HTTP_202_ACCEPTED)