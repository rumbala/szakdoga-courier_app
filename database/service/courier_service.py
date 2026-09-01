import datetime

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

    # ---------- ÉLŐ POZÍCIÓ (Redis) ----------
    @staticmethod
    def update_live_position(courier, latitude, longitude, order=None):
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
        active_orders = CourierPositionService.get_active_orders_for_courier(courier)
        for order in active_orders:
            CourierPositionService._buffer_for_history(courier, order, latitude, longitude, timestamp)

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
        """Courier saját magát húzza elérhetőre - geofence-ellenőrzés"""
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
        if not position:
            raise serializers.ValidationError("Nincs elérhető pozícióadat - küldj be előbb GPS-koordinátát.")

        if not CourierStatusService._is_within_city(position, city):
            raise serializers.ValidationError("A jelenlegi pozíciód nem esik a kiválasztott város területére.")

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

        if timezone.now() - updated_at > datetime.timedelta(minutes=5):
            return False
        """Pontos geometriai ellenőrzés a City.location poligonon belül."""
        courier_point = Point(
            float(position["longitude"]),
            float(position["latitude"]),
            srid=4326,
        )
        return city.location.covers(courier_point)