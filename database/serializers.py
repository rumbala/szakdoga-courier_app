from rest_framework import serializers #library - package
from django.contrib.auth.models import User
#from .models import Image #Maga az Image user
from .models import Courier, City, CourierCity, CourierPosition, CourierStatus
from .service.auth_service import CourierRegistrationService
from phonenumber_field.serializerfields import PhoneNumberField
#Miként alakuljanak a model-ek JSON formátumó objektummá
"""class ImageSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = Image
        fields = ['image_id', 'image_name', 'image_url', 'image_alt']

    def get_image_url(self, obj):
        request = self.context.get('request')
        if obj.image_file:
            return request.build_absolute_uri(obj.image_file.url)
        return None"""
#----------------------------------------
#------Courier registration--------------
#----------------------------------------
#[POST]
"""Serializer
    ↓
validáció
    ↓
View
    ↓
Service
    ↓
User + Courier + CourierCity létrehozása"""
class CourierRegistrationSerializer(serializers.ModelSerializer):
    username = serializers.CharField(write_only=True)
    email = serializers.EmailField(write_only=True)
    password = serializers.CharField(write_only=True)
    first_name = serializers.CharField(write_only=True)
    last_name = serializers.CharField(write_only=True)

    phone_number = PhoneNumberField()

    city_id = serializers.PrimaryKeyRelatedField( #if not exists return error code
        queryset=City.objects.all(),
        write_only=True
    )
    
    class Meta:
        model = Courier
        fields = [
            'username',
            'email',
            'password',
            'first_name',
            'last_name',
            'phone_number',
            'vehicle_type',
            'city_id'
        ]
    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("Ez a felhasználónév már foglalt.")
        return value
    
    def validate_phone_number(self, value):
        if Courier.objects.filter(phone_number=value).exists():
            raise serializers.ValidationError("Ez a telefonszám már regisztrálva van.")
        return value

    def create(self, validated_data):
        return CourierRegistrationService.register_courier(validated_data)
    
#----------------------------------------
#-------------Courier login--------------
#----------------------------------------
#[POST]
import uuid
import random
from django.contrib.auth import authenticate
from django.core.cache import cache
from django.core.mail import send_mail
from .service.auth_service import CourierAuthService

class CourierLoginSerializer(serializers.Serializer): #Szimpla Serializer, csak validálunk vele
    username = serializers.CharField(write_only=True) 
    password = serializers.CharField(write_only=True)
    #fill inputs -> trigger_check -> select2famethod -> send mail/sms -> auth: send token
    
class CourierLogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()

class CourierSelect2FASerializer(serializers.Serializer):
    #pre_auth_token = serializers.CharField(write_only=True)
    two_fa_type = serializers.ChoiceField(
        choices=["email", "sms"],
        write_only=True
    )

    #def validate_pre_auth_token(self, value):
    #    if not CourierAuthService.is_valid_token_format(value): 
     #       raise serializers.ValidationError("Érvénytelen token formátum.") 
    #    return value

class CourierLoginWith2FASerializer(serializers.Serializer):
    #pre_auth_token = serializers.CharField(write_only=True)
    otp_code = serializers.CharField(write_only=True, max_length=6, min_length=6)

#----------------------------------------
#-------------Courier position-----------
#----------------------------------------
class CourierPositionSerializer(serializers.Serializer): #0-longitute 1-latitude
    location = serializers.DictField()
    accuracy = serializers.FloatField(required=False)
    recorded_at = serializers.DateTimeField()

    def validate_location(self, value):
        if value.get("type") != "Point":
            raise serializers.ValidationError("Only Point geometry is supported.")

        coordinates = value.get("coordinates")

        if not isinstance(coordinates, list) or len(coordinates) != 2:
            raise serializers.ValidationError("Coordinates must contain longitude and latitude")

        longitude, latitude = coordinates

        if not (-180 <= longitude <= 180):
            raise serializers.ValidationError("Invalid longitude")

        if not (-90 <= latitude <= 90):
            raise serializers.ValidationError("Invalid latitude")

        return value

#----------------------------------------
#-------------Courier status-------------
#----------------------------------------
class CourierStatusSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=["available", "offline"], write_only=True)


class AdminCourierStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=CourierStatus.values, write_only=True)
    reason = serializers.CharField(required=False, allow_blank=True, write_only=True)

class CourierStatusActionSerializer(serializers.Serializer):
    action = serializers.ChoiceField(
        choices=[
            CourierStatus.AVAILABLE,
            CourierStatus.OFFLINE,
        ]
    )
#----------------------------------------
#-------------Courier profile-------------
#----------------------------------------
class CourierProfileSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=["available", "offline"], write_only=True)
