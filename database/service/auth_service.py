from datetime import date
import uuid
import random
from django.core.cache import cache
from django.utils import timezone
from rest_framework import serializers
from django.contrib.auth.models import User

from ..models import City, Courier, Equipment, Restaurant, RestaurantProduct, Task, TaskAssignment
from django.core.mail import send_mail
from database.service.sms_service import SMSService
from rest_framework_simplejwt.tokens import RefreshToken
from ..utils.security_utils import SecurityUtilService
from ..models import CourierCity
from django.contrib.auth import authenticate
from django.db import transaction

class CourierRegistrationService:
    @staticmethod
    @transaction.atomic #inkonzisztencia ellen
    def register_courier(validated_data: dict) -> Courier:
        city = validated_data.pop("city_id")

        user = User.objects.create_user(
            username=validated_data.pop("username"),
            email=validated_data.pop("email"),
            password=validated_data.pop("password"),
            first_name=validated_data.pop("first_name"),
            last_name=validated_data.pop("last_name"),
        )

        courier = Courier.objects.create(user=user, **validated_data)

        CourierCity.objects.create(
            courier=courier,
            city=city,
            is_active=False
        )
        return courier
class CourierRegistrationService:
    # Teszt környezet része
    @staticmethod
    def create_default_equipments(courier: Courier): 
        # Tesztelés idejére
        equipments = [
            Equipment(
                courier=courier,
                name="Futár táska",
                price=3500,
                size="L",
                type=Equipment.EquipmentType.BAG,
                production_date=date.today(),
                release_date=date.today(),
            ),
            Equipment(
                courier=courier,
                name="Biciklis sisak",
                price=2000,
                size="M",
                type=Equipment.EquipmentType.HELMET,
                production_date=date.today(),
                release_date=date.today(),
            ),
            Equipment(
                courier=courier,
                name="Esőkabát",
                price=2800,
                size="L",
                type=Equipment.EquipmentType.RAINCOAT,
                production_date=date.today(),
                release_date=date.today(),
            ),
            Equipment(
                courier=courier,
                name="Powerbank",
                price=5000,
                size="Standard",
                type=Equipment.EquipmentType.POWERBANK,
                production_date=date.today(),
                release_date=date.today(),
            ),
        ]

        Equipment.objects.bulk_create(equipments)
        return True
    

    @staticmethod
    @transaction.atomic
    def register_courier(validated_data: dict) -> Courier:

        # User létrehozás
        user = User.objects.create_user(
            username=validated_data["username"],
            email=validated_data["email"],
            password=validated_data["password"],
            first_name=validated_data["first_name"],
            last_name=validated_data["last_name"],
        )

        # 2. UserProfile létrehozása
        # user=user,
        # birth_date=validated_data["birth_date"],
        # birth_place=validated_data["birth_place"],
        # nationality=validated_data["nationality"],
        # mothers_name=validated_data["mothers_name"],
        # postal_code=validated_data["postal_code"],
        # city=validated_data["city"],
        # street=validated_data["street"],
        # house_number=validated_data["house_number"],
        # floor=validated_data.get("floor", ""),
        # door=validated_data.get("door", ""),
        # doorbell=validated_data.get("doorbell", ""),

        # Courier létrehozás
        courier = Courier.objects.create(
            user=user,
            phone_number=validated_data["phone"],
            vehicle_type=validated_data["vehicle_type"],
        )
        # bank_account=validated_data["bank_account"],
        # has_license=validated_data["has_license"],
        
        # városok lekérése
        cities = City.objects.filter(
            name__in=["Pécs", "Magyarország"]
        )

        # CourierCity kapcsolat
        CourierCity.objects.bulk_create([
            CourierCity(
                courier=courier,
                city=city,
                start_date=date.today(),
                is_active=True
            )
            for city in cities
        ])

        CourierRegistrationService.create_default_equipments(courier)
        return courier

    
from rest_framework_simplejwt.exceptions import TokenError  
from ..models import CourierStatus
class CourierAuthService:
    @staticmethod
    @transaction.atomic
    def close_courier_active_tasks(usr) -> int:
        print("eleje")
        courier = getattr(usr, "courier", None)
        active_assignments = TaskAssignment.objects.filter(
            courier=courier,
            status__in=[
                TaskAssignment.Status.ACCEPTED,
                TaskAssignment.Status.ACTIVE,
                TaskAssignment.Status.CREATED,

            ],
            is_active=True,
        ).update(
            status=TaskAssignment.Status.CANCELLED,
            is_active=False,
            completed_at=timezone.now(),
        )

        task_ids = list(
            active_assignments.values_list("task_id", flat=True)
        )

        active_assignments.update(
            status=TaskAssignment.Status.CANCELLED,
            is_active=False,
            completed_at=timezone.now(),
        )

        Task.objects.filter(
            id__in=task_ids,
            status__in=[
                Task.Status.ACCEPTED,
                Task.Status.IN_PROGRESS,
            ],
        ).update(
            status=Task.Status.CANCELLED,
            actual_completed_at=timezone.now(),
        )
        print("Taskassignement's closed")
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
    def logout(user, refresh_token):
        token = RefreshToken(refresh_token)

        if str(token["user_id"]) != str(user.id):
            raise TokenError("Invalid refresh token.")

        token.blacklist()

        courier = getattr(user, "courier", None)

        if courier:
            courier.status = CourierStatus.OFFLINE
            courier.save(update_fields=["status"])

    @staticmethod
    def is_valid_token_format(value): 
        try: 
            uuid.UUID(value) 
            return True 
        except (ValueError, AttributeError, TypeError): 
            return False
    
    @staticmethod
    def initiate_pre_auth(user) -> str:
        """pre_auth token és munkamenet létrehozása a cacheben"""
        pre_auth_token = str(uuid.uuid4())
        cache_data = {
            "user_id": user.id,
            "otp_code": None,
            "purpose": "courier_login",
        }
        # 5 percig érvényes a munkamenet
        cache.set(f"pre_auth_{pre_auth_token}", cache_data, timeout=300)
        
        return pre_auth_token

    @staticmethod
    def get_available_2fa_methods(user) -> dict:
        """Visszaadja az elérhető 2FA módokat maszkolt adatokkal."""
        response_data = {"twofa_methods": []}
        courier = getattr(user, "courier", None)

        if user.email:
            response_data["twofa_methods"].append("email")
            response_data["masked_email"] = SecurityUtilService.mask_email(user.email)

        if courier and courier.phone_number:
            response_data["twofa_methods"].append("sms")
            response_data["masked_phone"] = SecurityUtilService.mask_phone(courier.phone_number)

        return response_data
    
    @staticmethod
    def send_and_cache_otp(pre_auth_token: str, two_fa_type: str) -> None:
        """Generálja, cache-eli és kiküldi az OTP kódot"""
        print(f"választott method:{two_fa_type} - token: {pre_auth_token}")
        cache_key = f"pre_auth_{pre_auth_token}"
        cache_data = cache.get(cache_key)

        if not cache_data:
            raise serializers.ValidationError("Lejárt vagy érvénytelen munkamenet!")
        #User
        try:
            user = User.objects.get(pk=cache_data.get("user_id"))
        except User.DoesNotExist:
            raise serializers.ValidationError("A felhasználó nem található.")
        for field in user._meta.get_fields():
            print(f"Mező neve: {field.name},Típusa: {type(field).__name__}, Kapcsolat: {field.is_relation}" )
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
            """send_mail(
                subject="2FA kód",
                message=f"A belépési kódod: {otp_code}",
                from_email=None,
                recipient_list=[email],
            )"""
            print(otp_code)
        elif two_fa_type == 'sms':
            phone_number = courier.phone_number
            if not phone_number:
                raise serializers.ValidationError("A felhasználónak nincs beállítva telefonszáma!")
                        
            SMSService.send_sms(
                phone_number,
                f"A belépési kódod: {otp_code}"
            )

        # Cache frissítése, 5perc
        cache_data["otp_code"] = otp_code
        cache.set(cache_key, cache_data, timeout=300)
        return otp_code

    @staticmethod
    def verify_otp_and_generate_jwt(pre_auth_token: str, user_code: str) -> dict:
        """OTP kód ellenőrzés, JWT visszaadás."""
        cache_key = f"pre_auth_{pre_auth_token}"
        cache_data = cache.get(cache_key)

        if not cache_data or not cache_data.get("otp_code"):
            raise serializers.ValidationError("Lejárt vagy érvénytelen munkamenet!")
        #todo secrets.compare használata biztonsági funkció lehet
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
        CourierAuthService.close_courier_active_tasks(user)
        return {
            "refresh": str(refresh),
            "access": str(refresh.access_token),
        }

    