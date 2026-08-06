import uuid
import random
from django.core.cache import cache
from rest_framework import serializers
from django.contrib.auth.models import User
from ..models import Courier
from django.core.mail import send_mail
from database.service.sms_service import SMSService
from rest_framework_simplejwt.tokens import RefreshToken
from ..utils.security_utils import SecurityUtilService
from django.contrib.auth import authenticate
class CourierAuthService:
    @staticmethod
    def login_start(username, password):
        if not username or not password:
            raise serializers.ValidationError("A felhasználónév és a jelszó megadása kötelező!")
        
        user = authenticate(
            username=username,
            password=password
        )

        if not user:
            raise serializers.ValidationError("Hibás bejelentkezési adatok!")

        if not user.is_active:
            raise serializers.ValidationError("Ez a fiók fel van függesztve!")

        pre_auth_token = CourierAuthService.initiate_pre_auth(user)
        twofa_methods = CourierAuthService.get_available_2fa_methods(user)

        return {"pre_auth_token": pre_auth_token, **twofa_methods}

    @staticmethod
    def initiate_pre_auth(user) -> str:
        """pre_auth token és munkamenet létrehozása a cacheben"""
        pre_auth_token = str(uuid.uuid4())
        cache_data = {
            "user_id": user.id,
            "otp_code": None
        }
        # 5 percig érvényes a munkamenet
        cache.set(f"pre_auth_{pre_auth_token}", cache_data, timeout=300)
        
        return pre_auth_token

    @staticmethod
    def get_available_2fa_methods(user) -> dict:
        """Visszaadja az elérhető 2FA módokat maszkolt adatokkal."""
        response_data = {"available_methods": []}
        courier = getattr(user, "courier", None)

        if user.email:
            response_data["available_methods"].append("email")
            response_data["masked_email"] = SecurityUtilService.mask_email(user.email)

        if courier and courier.phone_number:
            response_data["available_methods"].append("sms")
            response_data["masked_phone"] = SecurityUtilService.mask_phone(courier.phone_number)

        return response_data
    
    @staticmethod
    def send_and_cache_otp(pre_auth_token: str, two_fa_type: str) -> None:
        """Generálja, cache-eli és kiküldi az OTP kódot"""
        cache_key = f"pre_auth_{pre_auth_token}"
        cache_data = cache.get(cache_key)

        if not cache_data:
            raise serializers.ValidationError("Lejárt vagy érvénytelen munkamenet!")
        #User
        try:
            user = User.objects.get(pk=cache_data.get("user_id"))
        except User.DoesNotExist:
            raise serializers.ValidationError("A felhasználó nem található.")

        #Courier
        try:
            courier = user.courier
        except Courier.DoesNotExist:
            raise serializers.ValidationError("Hiányzó futár profil — forduljon az ügyfélszolgálathoz.")

        #OTP generálás
        otp_code = f"{random.randint(100000, 999999)}"

        if two_fa_type == 'email':
            email = user.email
            if not email:
                raise serializers.ValidationError("A felhasználónak nincs e-mail címe!")
            send_mail(
                subject="2FA kód",
                message=f"A belépési kódod: {otp_code}",
                from_email=None,
                recipient_list=[email],
            )
        elif two_fa_type == 'sms':
            phone_number = user.phone_number
            if not phone_number:
                raise serializers.ValidationError("A felhasználónak nincs beállítva telefonszáma!")
                        
            SMSService.send_sms(
                phone_number,
                f"A belépési kódod: {otp_code}"
            )

        # Cache frissítése, 5perc
        cache_data["otp_code"] = otp_code
        cache.set(cache_key, cache_data, timeout=300)

    @staticmethod
    def verify_otp_and_generate_jwt(pre_auth_token: str, user_code: str) -> dict:
        """OTP kód ellenőrzés, JWT visszaadás."""
        cache_key = f"pre_auth_{pre_auth_token}"
        cache_data = cache.get(cache_key)

        if not cache_data or not cache_data.get("otp_code"):
            raise serializers.ValidationError("Lejárt vagy érvénytelen munkamenet!")

        if cache_data.get("otp_code") != user_code:
            raise serializers.ValidationError("A megadott biztonsági kód hibás!")

        try:
            user = User.objects.get(pk=cache_data.get("user_id"))
        except User.DoesNotExist:
            raise serializers.ValidationError("A felhasználó nem található.")

        #cache Single-use
        cache.delete(cache_key)

        #JWT generálás
        refresh = RefreshToken.for_user(user)
        return {
            "refresh": str(refresh),
            "access": str(refresh.access_token),
        }    