from rest_framework import serializers #library - package
from django.contrib.auth.models import User
#from .models import Image #Maga az Image user
from .models import Courier, City, CourierCity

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
    def validate_username(self, value): #todo telefonszám ellenőrzés is futár esetében. validate_<field_name>
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("Ez a felhasználónév már foglalt.")
        return value
    def validate_phone_number(self, value):
        if Courier.objects.filter(phone_number=value).exists():
            raise serializers.ValidationError(
                "Ez a telefonszám már regisztrálva van."
            )
        return value

    def create(self, validated_data):
        city = validated_data.pop("city_id")

        user = User.objects.create_user(
            username=validated_data.pop("username"),
            email=validated_data.pop("email"),
            password=validated_data.pop("password"),
            first_name=validated_data.pop("first_name"),
            last_name=validated_data.pop("last_name"),
        )

        courier = Courier.objects.create(
            user=user,
            **validated_data
        )

        CourierCity.objects.create(
            courier=courier,
            city=city,
            is_active=False
        )
        return courier

    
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
    def validate(self, attrs):
        username = attrs.get("username")
        password = attrs.get("password")

        if not username or not password:
            raise serializers.ValidationError("A felhasználónév és a jelszó megadása kötelező!")
        
        #authenticate None-t ad vissza, ha nem stimmelnek az adatok
        authenticated_user = authenticate(
            username=username,
            password=password
        )
        if not authenticated_user:
            raise serializers.ValidationError("Hibás bejelentkezési adatok!")

        if not authenticated_user.is_active:
            raise serializers.ValidationError("Ez a fiók fel van függesztve!")

        pre_auth_token = CourierAuthService.initiate_pre_auth(authenticated_user)
        twofa_methods_data = CourierAuthService.get_available_2fa_methods(authenticated_user)

        return {"pre_auth_token": pre_auth_token, **twofa_methods_data}
    
class CourierSelect2FASerializer(serializers.Serializer):
    pre_auth_token = serializers.CharField(write_only=True)
    two_fa_type = serializers.ChoiceField(
        choices=["email", "sms"],
        write_only=True
    )

class CourierLoginWith2FASerializer(serializers.Serializer):
    pre_auth_token = serializers.CharField(write_only=True)
    otp_code = serializers.CharField(write_only=True, max_length=6, min_length=6)
