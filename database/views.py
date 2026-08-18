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
from .service.courier_service import CourierPositionService

class CourierPositionView(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request):
        position = CourierPositionService.get(
            request.user.courier
        )

        return Response(
            CourierPositionSerializer(position).data,
            status=status.HTTP_200_OK
        )
    
    def post(self, request):
        serializer = CourierPositionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        position = CourierPositionService.update(
            courier=request.user.courier,
            latitude=serializer.validated_data["latitude"],
            longitude=serializer.validated_data["longitude"],
        )

        return Response(
            CourierPositionSerializer(position).data,
            status=status.HTTP_200_OK
        )