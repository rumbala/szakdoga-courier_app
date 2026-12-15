# a kemény szűrő az elérhetőség és a keresési sugár
# a három legközelebbi futárt választja ki
# a három jelöltet a náluk lévő rendelések száma, majd a csomagok összsúlya alapján rangsorolja
# az étterem–vásárló útvonal és a további felszerelési feltételek nem részei ennek a verziónak

import math

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from database.service.task_service import TaskAssignmentService

from ..models import (
    Courier,
    CourierCity,
    CourierStatus,
    TaskAssignment,
    Task,
    OrderItem,
)
from .courier_service import CourierPositionService, CourierPushService


SEARCH_RADIUS_KM = 5.0
MAX_SEARCH_RADIUS_KM = 300.0 # Tesztelés végett, TODO
SEARCH_RADIUS_STEP_KM = 50.0
MAX_CANDIDATES = 3

ACTIVE_ASSIGNMENT_STATUSES = [
    TaskAssignment.Status.ACCEPTED,
    TaskAssignment.Status.ACTIVE,
]

ACTIVE_TASK_STATUSES = [
    Task.Status.ASSIGNED,
    Task.Status.ACCEPTED,
    Task.Status.IN_PROGRESS,
]

from django.contrib.gis.geos import Point
from django.contrib.gis.measure import D
from django.contrib.gis.db.models.functions import Distance



class CourierMatchingService:

    @staticmethod
    def _distance_km(lat1, lon1, lat2, lon2):
        """Két GPS-koordináta közötti légvonalbeli távolság. Haversine-formula használatával."""
        radius = 6371.0 # Föld átlagos sugara

        lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2]) # Fokok átalakítása radiánba a trigon. függvényhez

        dlat = lat2 - lat1
        dlon = lon2 - lon1

        # két koordináta közötti szögeltérés egy részét számolja, a föld középpontjától nézve
        a = ( 
            math.sin(dlat / 2) ** 2
            + math.cos(lat1) * math.cos(lat2)
            * math.sin(dlon / 2) ** 2
        )
        # szögeltérés átalakítása tényleges km-be
        return 2 * radius * math.asin(math.sqrt(a)) 
    
    @staticmethod
    def _get_couriers_load(courier_ids):
        """Több futár aktív rendeléseinek száma és összsúlya"""

        assignments = TaskAssignment.objects.filter(
            courier_id__in=courier_ids,
            is_active=True,
            status__in=ACTIVE_ASSIGNMENT_STATUSES,
            task__status__in=ACTIVE_TASK_STATUSES,
        )

        loads = assignments.values(
            "courier_id",
            "task__order_id",
        ).distinct()

        result = {}

        for item in loads:
            courier_id = item["courier_id"]
            order_id = item["task__order_id"]

            if courier_id not in result:
                result[courier_id] = {
                    "order_ids": set(),
                    "bag_weight_grams": 0,
                }

            result[courier_id]["order_ids"].add(order_id)

        all_order_ids = {
            order_id
            for load in result.values()
            for order_id in load["order_ids"]
        }

        items = OrderItem.objects.filter(
            order_id__in=all_order_ids
        ).values_list(
            "order_id",
            "quantity",
            "product__weight_grams",
        )

        order_weights = {}

        for order_id, quantity, weight in items:
            order_weights[order_id] = (
                order_weights.get(order_id, 0)
                + quantity * (weight or 0)
            )

        for load in result.values():
            load["active_orders"] = len(load["order_ids"])

            load["bag_weight_grams"] = sum(
                order_weights.get(order_id, 0)
                for order_id in load["order_ids"]
            )

            del load["order_ids"]

        return result

    @classmethod
    def get_ranked_candidates(cls, order, excluded_courier_ids=None):
        """
        1. Elérhető futárok keresése az étterem városában
        2. Keresési sugáron kívüliek kizárása
        3. Három legközelebbi kiválasztása
        4. Terheltség szerinti rangsorolás
        """

        excluded_courier_ids = set(excluded_courier_ids or [])

        restaurant = order.restaurant
        address = restaurant.address if restaurant else None
        pickup_point = address.gps_location if address else None

        if not pickup_point:
            print("[MATCHING] Az étterem GPS-koordinátája hiányzik.")
            return []

        city = address.city
        if not city:
            print("[MATCHING] Az étterem városa hiányzik.")
            return []

        pickup_lat = pickup_point.y
        pickup_lon = pickup_point.x

        city_couriers = CourierCity.objects.filter(
            city=city,
            is_active=True,
            courier__status=CourierStatus.AVAILABLE,
            courier__isnull=False,
        ).select_related("courier")

        nearby = []

        # Fokozatos keresés
        search_radius = SEARCH_RADIUS_KM
        while search_radius <= MAX_SEARCH_RADIUS_KM:

            print(
                f"[MATCHING] Futárkeresés: {search_radius} km | "
                f"Rendelés: #{order.pk}"
            )

            nearby = []
            print("\n========== COURIER MATCHING DEBUG ==========")
            print(f"Étterem: {restaurant}")
            print(f"Étterem városa: {city}")
            print(f"Étterem GPS: lat={pickup_lat}, lon={pickup_lon}")

            print(f"Talált aktív városkapcsolatok: {city_couriers.count()}")

            for city_link in city_couriers:
                courier = city_link.courier
                position = CourierPositionService.get_live_position(courier)

                print("-------------------------------------------")
                print(f"Futár: {courier}")
                print(f"Futár városa: {city_link.city}")
                print(f"Státusz: {courier.status}")
                print(f"GPS cache: {position}")

                if position:
                    distance = cls._distance_km(
                        float(position["latitude"]),
                        float(position["longitude"]),
                        pickup_lat,
                        pickup_lon,
                    )
                    print(f"Távolság: {distance:.3f} km")

                print("========== END MATCHING DEBUG ==========\n")
            # for city_link in city_couriers:
            #     courier = city_link.courier

                if courier.id in excluded_courier_ids:
                    continue

                # position = CourierPositionService.get_live_position(courier)

                if not position:
                    continue

                latitude = float(position["latitude"])
                longitude = float(position["longitude"])

                distance = cls._distance_km(
                    latitude,
                    longitude,
                    pickup_lat,
                    pickup_lon,
                )

                if distance > search_radius:
                    continue

                nearby.append({
                    "courier": courier,
                    "distance_km": round(distance, 3),
                })
            if nearby:
                print(
                    f"[MATCHING] {len(nearby)} futár található "
                    f"{search_radius} km-en belül."
                )
                break

            print(
                f"[MATCHING] Nincs futár {search_radius} km-en belül."
            )

            search_radius += SEARCH_RADIUS_STEP_KM
        
        if not nearby:
            print(
                f"[MATCHING] Nem található elérhető futár "
                f"{MAX_SEARCH_RADIUS_KM} km-en belül. "
                f"Rendelés: #{order.pk}"
            )
            return []

        # talált futárok listázása távolság szerint
        print(
            f"[MATCHING] Talált futárok - Rendelés: #{order.pk}"
        )

        for candidate in sorted(
            nearby,
            key=lambda item: item["distance_km"],
        ):
            courier = candidate["courier"]

            print(
                f"  Futár: {courier} | "
                f"Távolság: {candidate['distance_km']} km"
            )

        # először a három legközelebbi futár kiválasztása
        nearest = sorted(
            nearby,
            key=lambda item: item["distance_km"],
        )[:MAX_CANDIDATES]

        # ezután a terheltség alapján történő rangsorolás
        courier_ids = [
            candidate["courier"].id
            for candidate in nearest
        ]

        loads = cls._get_couriers_load(courier_ids)

        for candidate in nearest:
            courier_id = candidate["courier"].id

            candidate.update(
                loads.get(courier_id, {
                    "active_orders": 0,
                    "bag_weight_grams": 0,
                })
            )

        ranked = sorted(
            nearest,
            key=lambda item: (
                item["active_orders"],
                item["bag_weight_grams"],
                item["distance_km"],
            ),
        )
        print("[MATCHING] Végleges futár-rangsor:")

        for index, candidate in enumerate(ranked, start=1):
            print(
                f"  {index}. {candidate['courier']} | "
                f"Távolság: {candidate['distance_km']} km | "
                f"Aktív rendelések: {candidate['active_orders']} | "
                f"Csomagsúly: {candidate['bag_weight_grams']} g"
            )

        return ranked

    @classmethod
    @transaction.atomic
    def assign_next_courier(cls, pickup_task, excluded_courier_ids=None):
        candidates = cls.get_ranked_candidates(
            order=pickup_task.order,
            excluded_courier_ids=excluded_courier_ids,
        )

        # Meglévő pickup assignment
        pickup_assignment = (
            TaskAssignment.objects
            .select_for_update()
            .filter(
                task=pickup_task,
                is_active=True,
                courier__isnull=True,
                status=TaskAssignment.Status.CREATED,
            )
            .first()
        )

        if not pickup_assignment:
            print("return none pikcup")
            return None

        # Meglévő delivery task és assignment
        delivery_task = Task.objects.filter(
            order=pickup_task.order,
            task_type=Task.TaskType.DELIVERY,
        ).first()

        if not delivery_task:
            print("return delivery")
            return None

        delivery_assignment = (
            TaskAssignment.objects
            .select_for_update()
            .filter(
                task=delivery_task,
                is_active=True,
                courier__isnull=True,
                status=TaskAssignment.Status.CREATED,
            )
            .first()
        )

        if not delivery_assignment:
            print("return none deliver assign")
            return None

        for candidate in candidates:

            courier = candidate["courier"]
            now = timezone.now()

            # Pickup: ajánlat a futárnak
            pickup_assignment.courier = courier
            pickup_assignment.status = TaskAssignment.Status.OFFERED
            pickup_assignment.assigned_at = now
            pickup_assignment.matching_snapshot = {
                "distance_km": candidate["distance_km"],
                "active_orders": candidate["active_orders"],
                "bag_weight_grams": candidate["bag_weight_grams"],
            }

            
            delivery_assignment.courier = courier
            delivery_assignment.status = TaskAssignment.Status.OFFERED
            pickup_assignment.save()

            delivery_assignment.save(
                update_fields=["courier"]
            )
            # Push sikeres tranzakciós commit után
            transaction.on_commit(
                lambda courier=courier:
                    CourierPushService.send_new_task_notification(courier)
            )
            print("courier")
            return pickup_assignment
        print("semmi")
        return None

    @classmethod
    def assign_pending_pickups(cls, limit=100):
        """
        Az összes kiosztható PICKUP assignment feldolgozása
        Csak CREATED, aktív, futár nélküli assignmenteket kezel
        """

        pending_assignments = list(
            TaskAssignment.objects.filter(
                is_active=True,
                courier__isnull=True,
                status=TaskAssignment.Status.CREATED,
                task__task_type=Task.TaskType.PICKUP,
                task__status=Task.Status.CREATED,
            )
            .select_related("task", "task__order")
            .order_by("created_at")[:limit]
        )

        results = []

        for assignment in pending_assignments:
            try:
                assigned = cls.assign_next_courier(
                    pickup_task=assignment.task,
                )

                if assigned:
                    results.append(assigned)

            except Exception as error:
                print(
                    f"[MATCHING] Hiba Assignment #{assignment.pk}: {error}"
                )

        return results