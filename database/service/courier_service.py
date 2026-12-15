from datetime import datetime, timedelta

from django.db import transaction

from ..models import Courier, CourierCity, CourierPositionHistory, CourierStatus, Task, TaskAssignment
from rest_framework import serializers
from django.core.cache import cache
from django.utils import timezone
HISTORY_POSITION_TTL_SECONDS = 60       # ha 60mp-ig nincs frissítés, a courier "eltűntnek" számít
HISTORY_BUFFER_INTERVAL_SECONDS = 15    # ritkított mintavétel a történethez
HISTORY_BUFFER_TTL_SECONDS = 60 * 5
LIVE_POSITION_TTL_SECONDS = 60 * 5
import json
import uuid
from django.contrib.gis.geos import Point
ACTIVE_TASK_STATUSES = [
    Task.Status.ASSIGNED,
    Task.Status.ACCEPTED,
    Task.Status.IN_PROGRESS,
]
from rest_framework.exceptions import PermissionDenied
from django_redis import get_redis_connection
from django.utils.dateparse import parse_datetime
from redis.exceptions import ResponseError
class CourierPositionService:

    # ---------- AKTÍV RENDELÉSEK LEKÉRDEZÉSE (batching) ----------
    @staticmethod
    def get_active_orders_for_courier(courier):
        """Batching miatt egyszerre több aktív order is tartozhat egy courier-hez."""
        assignments = TaskAssignment.objects.filter(
            courier=courier,
            is_active=True,
            task__status__in=ACTIVE_TASK_STATUSES,
        ).select_related("task__order")

        # egy order két task-hoz (PICKUP+DELIVERY) is kapcsolódhat -> dedupe kell
        orders = {a.task.order_id: a.task.order for a in assignments}
        return list(orders.values())

    # ---------- ÉLŐ POZÍCIÓ ----------
    @staticmethod  #TODO a 3 másodpercenkénti folyamatos order lekérést optimalizálni pl: Redist listába
    def update_live_position(courier, latitude, longitude, timestamp, order=None):
        """Courier POST-keep-alive kérésekből érkező pozíció-frissítés ide fut be."""
        timestamp = timezone.now()

        cache.set(
            f"courier_position:{courier.id}",
            {
                "latitude": str(latitude), 
                "longitude": str(longitude), 
                "updated_at": timestamp.isoformat(),
            },
            timeout=LIVE_POSITION_TTL_SECONDS,
        )
        # TODO: Redis szervert ellenőrizni kell, hibára fut a kérés
        # active_orders = CourierPositionService.get_active_orders_for_courier(courier)
        # for order in active_orders:
        #     CourierPositionService._buffer_for_history(courier, order, latitude, longitude, timestamp)

    @staticmethod
    def get_live_position(courier):
        return cache.get(f"courier_position:{courier.id}")

    # ---------- JOGOSULTSÁG-ELLENŐRZÉS -> CUSTOMER / ADMIN ----------
    @staticmethod
    def get_live_position_for_customer(customer, courier):
        has_active_assignment = TaskAssignment.objects.filter(
            courier=courier,
            is_active=True,
            task__order__customer=customer,
            task__status__in=ACTIVE_TASK_STATUSES,
        ).exists()

        if not has_active_assignment:
            raise PermissionDenied("Nincs jogosultságod ehhez a futárhoz.")

        return CourierPositionService.get_live_position(courier)

    @staticmethod
    def get_live_position_for_admin(courier):
        return CourierPositionService.get_live_position(courier)

    # ---------- RITKÍTOTT PUFFERELÉS (15mp) ----------

    @staticmethod #TODO recheck websocket->post
    def _buffer_for_history(courier, order, latitude, longitude, timestamp):
        redis = get_redis_connection("default")
        """Adott időközönként snapshotot tol a bufferbe, nem mindent"""

        buffer_key = f"position_history_buffer:{order.id}"
        throttle_key = f"position_history_throttle:{order.id}"
        # Atomic: csak az első request tudja létrehozni a kulcsot.
        # 15 másodpercig minden további request skip.
        should_store = redis.set(
            throttle_key,
            timestamp.isoformat(),
            nx=True,
            ex=HISTORY_BUFFER_INTERVAL_SECONDS,
        )

        if not should_store:
            return

        payload = {
                "id": str(uuid.uuid4()),
                "courier_id": courier.id,
                "latitude": str(latitude),
                "longitude": str(longitude),
                "recorded_at": timestamp.isoformat(),
            }

        redis.rpush(
            buffer_key,
            json.dumps(payload),
        )

        # Safety TTL, max 5 perces buffer
        redis.expire(buffer_key, HISTORY_BUFFER_TTL_SECONDS)


    # ---------- RENDELÉS LEZÁRÁSAKOR: PSQL-BE ÍRÁS / CACHE TÖRLÉS ----------

    @staticmethod
    def flush_history_to_db(order):
        """Rendelés lezárásakor - batch insert PSQL-be, cache törlés."""
        redis = get_redis_connection("default")

        buffer_key = f"position_history_buffer:{order.id}"
        processing_key = f"position_history_processing:{order.id}:{uuid.uuid4()}"
        throttle_key = f"position_history_throttle:{order.id}"

        # Buffer leválasztás, új snapshotok új listába kerülnek position_history_buffer
        try:
            redis.rename(buffer_key, processing_key)
        except ResponseError:
            return
        redis.expire(processing_key, 600)

                
        buffered = redis.lrange(processing_key,0,-1,)
        if not buffered:
            return
        
        history_objects = [
            CourierPositionHistory(
                courier_id=entry["courier_id"],
                order=order,
                position=Point(# GeoDjango Point: (longitude, latitude)
                    float(entry["longitude"]),
                    float(entry["latitude"]),
                    srid=4326,
                ),
                recorded_at=parse_datetime(entry["recorded_at"]),
            )
            for entry in (
                json.loads(item)
                for item in buffered
            )
        ]

        with transaction.atomic():
            CourierPositionHistory.objects.bulk_create(
                history_objects,
                batch_size=1000,
            )

        # Törlés csak sikeres DB mentés után
        redis.delete(processing_key)
        redis.delete(throttle_key)
        
class CourierStatusService:

    @staticmethod
    def set_online(courier):
        """Courier saját magát húzza elérhetőre - geofence-ellenőrzés TODO"""
        active_city_link = (
            CourierCity.objects
            .filter(courier=courier, is_active=True)
            .select_related("city")
            .first()
        )
        if not active_city_link:
            raise serializers.ValidationError("Nincs kiválasztott aktív város.")

        city = active_city_link.city
        
        if not city.location:
            raise serializers.ValidationError(
                "A kiválasztott városhoz nincs geometriai határ rögzítve - forduljon az ügyfélszolgálathoz."
            )

        position = CourierPositionService.get_live_position(courier)
        print(f"futár pozíciója {position}")
        if not position:
            raise serializers.ValidationError("Nincs elérhető pozícióadat - küldj be előbb GPS-koordinátát.")

        if not CourierStatusService._is_within_city(position, city):
            raise serializers.ValidationError("A jelenlegi pozíciód nem esik a kiválasztott város területére.")
        print(f"{courier.user.get_full_name()} - állapota változott: AVAILABLE in {city.name}")
        courier.status = CourierStatus.AVAILABLE
        courier.save(update_fields=["status"])
        return courier

    @staticmethod
    def set_offline(courier):
        courier.status = CourierStatus.OFFLINE
        courier.save(update_fields=["status"])
        return courier

    @staticmethod
    def admin_set_status(courier, new_status, admin_user, reason=None):
        if new_status not in CourierStatus.values:
            raise serializers.ValidationError("Érvénytelen státusz.")

        courier.status = new_status
        courier.save(update_fields=["status"])
        # TODO: audit log
        return courier

    @staticmethod
    def _is_within_city(position: dict, city) -> bool:
        """Utolsó ismert pozíció időablak elenőrzés"""
        updated_at = datetime.fromisoformat(position["updated_at"])

        if timezone.now() - updated_at > timedelta(minutes=5):
            return False
        """Pontos geometriai ellenőrzés a City.location poligonon belül."""
        print("cover check")
        courier_point = Point(
            float(position["longitude"]),
            float(position["latitude"]),
            srid=4326,
        )
        print("SRID city:", city.location.srid)
        print("SRID courier:", courier_point.srid)

        print("Contains:", city.location.contains(courier_point))
        print("Covers:", city.location.covers(courier_point))
        print("Intersects:", city.location.intersects(courier_point))
        return city.location.covers(courier_point)

class CourierProfileService:
    @staticmethod
    def get_profile(courier):
        user = courier.user
        for field in courier._meta.get_fields():
            print(field.name, field.__class__.__name__)
        print(user.get_full_name())
        print(courier.status == CourierStatus.AVAILABLE)
        return {
            "first_name": user.first_name,
            "last_name": user.last_name,
            "email": user.email,
            "phone": str(courier.phone_number),
            "equipment": [
                {
                    "name": item.name,
                    "size": item.size,
                    "deposit_value": item.price,
                    "deduction_date": item.production_date,
                    "handover_date": item.release_date,
                }
                for item in courier.equipments.all()
            ],
            "online": courier.status == CourierStatus.AVAILABLE,
        }
    
class CourierDeliveryAreasService:
    # A futár saját városait a CourierCity kapcsolótáblából kérjük le.
    # A CourierCity.is_active értéke határozza meg az active és egyelőre a selected mezőt is.
    # A bónuszokat a rendszer az aktuális dátum és idő alapján számolja.
    # A futár Courier.vehicle_type értéke alapján szűrjük a bónuszokat.
    # Ha mindkét bónusz érvényes, alapértelmezés szerint a DailyBonus élvez elsőbbséget. A heti bónusz csak akkor írja felül, ha ezt külön engedélyezzük.
    # Az occupancy jelenleg null, mert a meglévő modelljeidből nem számítható ki.
    @staticmethod
    def get_delivery_areas(courier):
        current_datetime = timezone.localtime()
        current_date = current_datetime.date()
        current_time = current_datetime.time()
        weekday = current_datetime.isoweekday()

        courier_cities = (
            CourierCity.objects
            .filter(courier=courier, city__isnull=False)
            .select_related("city")
            .prefetch_related(
                "city__time_bonuses__vehicle_rules",
                "city__daily_bonuses__vehicle_rules",
            )
        )

        areas = []

        for courier_city in courier_cities:
            city = courier_city.city

            bonus = None

            # Konkrét dátumhoz tartozó bónusz keresése
            daily_bonus = city.daily_bonuses.filter(
                date=current_date,
                start_time__lte=current_time,
                end_time__gt=current_time,
            )

            # Heti ismétlődésű bónusz keresése
            time_bonus = city.time_bonuses.filter(
                weekday=weekday,
                start_time__lte=current_time,
                end_time__gt=current_time,
            )

            # DailyBonus előnyt élvez a demóban
            for item in daily_bonus:
                if item.vehicle_rules.filter(
                    vehicle_type=courier.vehicle_type
                ).exists():
                    bonus = item
                    break

            if bonus is None:
                for item in time_bonus:
                    if item.vehicle_rules.filter(
                        vehicle_type=courier.vehicle_type
                    ).exists():
                        bonus = item
                        break

            areas.append({
                "id": city.id,
                "name": city.name,
                "active": courier_city.is_active,
                "selected": courier_city.is_active,
                "occupancy": "low", #TODO elfoglaltsági szint számolás
                "bonus_until": bonus.end_time.strftime("%H:%M") if bonus else None,
                "bonus_label": (
                    f"{bonus.bonus_value} – {bonus.get_bonus_type_display()}"
                    if bonus else None
                ),
                "vehicle_type": courier.vehicle_type,
            })

        return {
            "results": areas
        }

class CourierZonesService:

    @staticmethod
    def get_zones(courier):
        courier_city = (
            CourierCity.objects
            .filter(
                courier=courier,
                is_active=True,
                city__isnull=False,
                city__location__isnull=False,
            )
            .select_related("city")
            .first()
        )

        if courier_city is None:
            return None

        city = courier_city.city

        return {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "geometry": json.loads(city.location.geojson),
                    "properties": {
                        "id": city.id,
                        "name": city.name,
                    },
                }
            ],
        }

# ---------------------
# -----------Task és pushnotification ---------
# ---------------------
# //CourierPushService.send_new_task_notification(courier)
from django.conf import settings
from django.core.cache import cache
from pywebpush import webpush, WebPushException
class CourierPushService:

    @staticmethod
    def save_subscription(courier, subscription):
        cache.set(
            f"courier_push_{courier.id}",
            subscription,
            timeout=None
        )

    @staticmethod
    def send_new_task_notification(courier):
        subscription = cache.get(f"courier_push_{courier.id}")

        if not subscription:
            return False

        try:
            webpush(
                subscription_info=subscription,
                data=json.dumps({
                    "type": "NEW_TASK_OFFER"
                }),
                vapid_private_key=settings.VAPID_PRIVATE_KEY_PATH,
                vapid_claims={
                    "sub": settings.VAPID_SUBJECT
                }
            )
            print("Sikeres webpush küldés.")
            return True

        except WebPushException as error:
            response = getattr(error, "response", None)

            if response is not None and response.status_code in (404, 410):
                cache.delete(f"courier_push_{courier.id}")

            return False