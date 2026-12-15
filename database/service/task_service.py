
#https://www.youtube.com/watch?v=QgBrKVpIrgU

##################
"""
Task és TaskAssignment életciklus-kezelés.
Egy Order-hez pontosan 1 PICKUP és 1 DELIVERY Task tartozik.
Egy Task-hoz több TaskAssignment is létrejöhet (matching-próbálkozásonként),
de egyszerre csak 1 lehet is_active=True (DB constraint garantálja).
Elutasított ajánlatokat nem tároljuk — a rekord törlődik, új jön létre a következő jelöltnek.
"""
from decimal import Decimal
from django.db import transaction
from django.utils import timezone

from database import serializers

from ..models import Task, TaskAssignment, Order

# ---------- Konstansok ----------
PICKUP_BUFFER_MINUTES = 10       # amíg a courier odaér és átveszi, az elkészülés után
DELIVERY_DURATION_MINUTES = 15   # becsült szállítási idő, útvonal-adat nélkül egyelőre
TEST_ASSIGNMENT_FEE = Decimal("800.00")
COURIER_MAX_ACTIVE_TASKS = 3     # bag-limit: max ennyi aktív assignment lehet egy courier-nek


class TaskService:
    @staticmethod
    @transaction.atomic
    def create_tasks_from_order(order: Order) -> tuple[Task, Task]:
        """PICKUP + DELIVERY task létrehozása egy order-hez, egyszerre."""
        for field in order._meta.get_fields():
            print(field.name, "=", getattr(order, field.name, None))
        ready_at = order.restaurant_submit_time + timezone.timedelta(minutes=order.min_to_ready)
        pickup_latest = ready_at + timezone.timedelta(minutes=PICKUP_BUFFER_MINUTES)

        # pickup_task = Task.objects.create(
        #     order=order,
        #     task_type=Task.TaskType.PICKUP,
        #     status=Task.Status.CREATED,
        #     planned_earliest_at=ready_at,
        #     planned_latest_at=pickup_latest,
        # )
        pickup_task, pickup_created = Task.objects.get_or_create(
                order=order,
                task_type=Task.TaskType.PICKUP,
                defaults={
                    "status": Task.Status.CREATED,
                    "planned_earliest_at": ready_at,
                    "planned_latest_at": pickup_latest,
                },
        )
        # A delivery legkorábban a pickup befejezése után indulhat -> még nincs route-adat,
        # ezért a pickup várható legkésőbbi időpontjából indulunk ki, konstans szállítási idővel.
        delivery_earliest = pickup_latest
        delivery_latest = delivery_earliest + timezone.timedelta(minutes=DELIVERY_DURATION_MINUTES)

        delivery_task, delivery_created = Task.objects.get_or_create(
                order=order,
                task_type=Task.TaskType.DELIVERY,
                defaults={
                    "status": Task.Status.CREATED,
                    "planned_earliest_at": delivery_earliest,
                    "planned_latest_at": delivery_latest,
                },
        )

        return pickup_task, delivery_task
########################################
    @staticmethod
    def start_task(task: Task):
        """Courier ténylegesen elkezdi végrehajtani"""
        task.status = Task.Status.IN_PROGRESS
        task.actual_started_at = timezone.now()
        task.save(update_fields=["status", "actual_started_at", "updated_at"])
        return task

    @staticmethod
    def complete_task(task: Task):
        """Task lezárása - a kapcsolódó aktív assignment is lezárul."""
        task.status = Task.Status.COMPLETED
        task.actual_completed_at = timezone.now()
        task.save(update_fields=["status", "actual_completed_at", "updated_at"])
        return task


class TaskAssignmentService:
    @staticmethod
    def serialize_address(address):
        if not address:
            return None
        gps = address.gps_location

        return {
            "id": address.id,
            "city": str(address.city) if address.city else None,
            "postal_code": address.postal_code,
            "street": address.street,
            "house_number": address.house_number,
            "doorbell": address.doorbell,
            "floor_number": address.floor_number,
            "door_number": address.door_number,
                "gps_location": {
                "latitude": gps.y,
                "longitude": gps.x,
            } if gps else None,
        }
    @staticmethod
    def get_active_task(courier):
        assignment = (
            TaskAssignment.objects
            .filter(
                courier=courier,
                is_active=True,
                status__in=[
                    TaskAssignment.Status.ACCEPTED,
                    TaskAssignment.Status.ACTIVE,
                ],
                task__status__in=[
                    Task.Status.CREATED,
                    Task.Status.ASSIGNED,
                    Task.Status.ACCEPTED,
                    Task.Status.IN_PROGRESS,
                ],
            )
            .select_related("task", "task__order")
            .order_by("-assigned_at")
            .first()
        )

        if not assignment:
            return None

        return TaskAssignmentService.get_accepted_task(assignment)

    @staticmethod
    def get_offered_task(courier):
        # aktív feladat ellenőrzés
        has_active_task = TaskAssignment.objects.filter(
            courier=courier,
            is_active=True,
            status=TaskAssignment.Status.ACTIVE,
        ).exists()

        if has_active_task:
            return None
    
        assignment = (
            TaskAssignment.objects
            .select_related(
                "task",
                "task__order",
                "task__order__restaurant",
                "task__order__restaurant__address",
                "task__order__customer_delivery_address",
                "task__order__customer_delivery_address__delivery_address",
            )
            .filter(
                courier=courier,
                status=TaskAssignment.Status.OFFERED,
                is_active=True,
            )
            .order_by("-assigned_at", "-created_at")
            .first()
        )

        if not assignment:
            return None

        task = assignment.task
        order = task.order

        restaurant = order.restaurant
        restaurant_address = restaurant.address if restaurant else None
        restaurant_gps = restaurant_address.gps_location if restaurant_address else None
        
        customer = order.customer
        delivery_address = order.customer_delivery_address.delivery_address
        delivery_gps = delivery_address.gps_location if delivery_address else None

        return {
            "id": assignment.id,
            "type": task.task_type,
            "status": task.status,

            "pickup": {
                "name": restaurant.name if restaurant else None,
                "address": TaskAssignmentService.serialize_address(
                    restaurant_address
                ),
                "latitude": restaurant_gps.y if restaurant_gps else None,
                "longitude": restaurant_gps.x if restaurant_gps else None,
            },

            "dropoff": {
                "name": customer.user.get_short_name() if customer else None,
                "address": TaskAssignmentService.serialize_address(
                    delivery_address
                ),
                "latitude": delivery_gps.y if delivery_gps else None,
                "longitude": delivery_gps.x if delivery_gps else None,
            },

            "fee": assignment.assignment_fee,
            "bonus": assignment.bonus,
            "tip": order.tip_to_courier,
            "currency": order.currency,
        }
        
    @staticmethod
    def get_accepted_task(assignment: TaskAssignment):
        assignment = (
            TaskAssignment.objects
            .select_related(
                "task",
                "task__order",
                "task__order__restaurant",
                "task__order__restaurant__address",
                "task__order__customer",
                "task__order__customer__user",
                "task__order__customer_delivery_address",
                "task__order__customer_delivery_address__delivery_address",
            )
            .prefetch_related(
                "task__order__items",
            )
            .get(pk=assignment.pk)
        )

        task = assignment.task
        order = task.order

        restaurant = order.restaurant
        restaurant_address = restaurant.address if restaurant else None
        restaurant_gps = (
            restaurant_address.gps_location
            if restaurant_address else None
        )

        customer = order.customer
        delivery_link = order.customer_delivery_address
        delivery_address = (
            delivery_link.delivery_address
            if delivery_link else None
        )
        delivery_gps = (
            delivery_address.gps_location
            if delivery_address else None
        )

        items = [
            {
                "id": item.id,
                "name": item.product.product.name if item.product else None,
                "quantity": item.quantity,
            }
            for item in order.items.select_related(
                "product",
                "product__product",
            ).all()
        ]
        return {
            "id": assignment.id,
            "status": task.status,
            "type": task.task_type,

            "pickup": {
                "name": restaurant.name if restaurant else None,
                "address": str(restaurant_address) if restaurant_address else None,
                "latitude": getattr(restaurant_gps, "y", None),
                "longitude": getattr(restaurant_gps, "x", None),
            },

            "dropoff": {
                "name": (
                    customer.user.get_short_name()
                    if customer and customer.user else None
                ),
                "address": str(delivery_address) if delivery_address else None,
                "latitude": getattr(delivery_gps, "y", None),
                "longitude": getattr(delivery_gps, "x", None),
                "phone": str(customer.phone_number) if customer else None,
            },

            "restaurant": {
                "name": restaurant.name if restaurant else None,
                "address": str(restaurant_address) if restaurant_address else None,
            },

            "customer": {
                "name": (
                    customer.user.get_short_name()
                    if customer and customer.user else None
                ),
                "address": str(delivery_address) if delivery_address else None,
                "phone": str(customer.phone_number) if customer else None,
            },

            "order_code": order.id,

            "items": items,

            "fee": assignment.assignment_fee,
            "bonus": assignment.bonus,
            "tip": order.tip_to_courier,
            "currency": order.currency,

            "pickup_eta_minutes": None,
            "delivery_eta_minutes": None,

            "route_geometry": None,
            "distance_km": (
                assignment.matching_snapshot.get("distance_km")
                if assignment.matching_snapshot else None
            ),
        }

    @staticmethod
    def _active_assignment_count(courier) -> int:
        return TaskAssignment.objects.filter(
            courier=courier,
            status__in=[TaskAssignment.Status.ACCEPTED, TaskAssignment.Status.ACTIVE],
        ).count()

    @staticmethod
    def _next_route_sequence(courier) -> int:
        last = (
            TaskAssignment.objects.filter(
                courier=courier,
                status__in=[TaskAssignment.Status.ACCEPTED, TaskAssignment.Status.ACTIVE],
            )
            .order_by("-route_sequence")
            .first()
        )
        return (last.route_sequence + 1) if last else 1


    @staticmethod
    @transaction.atomic
    def create_assignement_for_task(
        task: Task,
        courier,
        matching_snapshot=None,
    ) -> TaskAssignment:

        if task.task_type != Task.TaskType.PICKUP:
            raise ValueError("Automatikus ajánlat csak PICKUP feladathoz készíthető.")

        if TaskAssignment.objects.filter(
            task=task,
            is_active=True,
        ).exists():
            return None

        assignment = TaskAssignment.objects.create(
            task=task,
            courier=courier,
            status=TaskAssignment.Status.OFFERED,
            assignment_fee=TEST_ASSIGNMENT_FEE,
            tip=task.order.tip_to_courier,
            matching_snapshot=matching_snapshot,
            assigned_at=timezone.now(),
            is_active=True,
        )

        return assignment

    @staticmethod
    @transaction.atomic
    def create_assignement_for_task(task: Task,order: Order) -> TaskAssignment:
        """
        TaskAssignements létrehozása PICKUP és DELIVERY Task-okhoz.
        is_active=True szűrő feltétel biztosítja, hogy nem keletkezik duplikáció.
        Futárcsere esetén először le kell zárni az aktív assignementet.
        """
        assignment, created = (
            TaskAssignment.objects.get_or_create(
                task=task,
                is_active=True,
                defaults={
                    "status": TaskAssignment.Status.ACTIVE,
                    "assignment_fee": TEST_ASSIGNMENT_FEE,
                },
            )
        )
        if created:
            print(f"[create_assignement_for_task]: Sikeres létrehozás. Assignement ID:{assignment.pk}")
            return assignment
        else:
            print(
                f"[create_assignement_for_task]: Sikertelen létrehozás. "
                f"Oka: Létezik a Task rendelkezik aktív Assignement-el."
                f"Assignement ID:{assignment.pk}"
            )
            return None

    @staticmethod
    @transaction.atomic
    def accept_assignment(assignment: TaskAssignment):
        assignment = (
            TaskAssignment.objects
            .select_for_update()
            .get(pk=assignment.pk)
        )

        if assignment.status != TaskAssignment.Status.OFFERED:
            raise ValueError("Csak OFFERED assignment fogadható el.")

        assignment.status = TaskAssignment.Status.ACCEPTED
        assignment.assigned_at = timezone.now()

        assignment.save(
            update_fields=[
                "status",
                "assigned_at",
                "updated_at",
            ]
        )

        assignment.task.status = Task.Status.ASSIGNED
        assignment.task.save(
            update_fields=["status", "updated_at"]
        )
        
        return assignment

    @staticmethod
    @transaction.atomic
    def reject_assignment(assignment: TaskAssignment):
        """
        - Futár elutasítja a PICKUP ajánlatot
        - Mindkét meglévő assignment visszaáll kiosztatlan állapotba
        - A matching újraindítását a hívó végzi
        """

        pickup_assignment = (
            TaskAssignment.objects
            .select_for_update()
            .select_related("task")
            .get(pk=assignment.pk)
        )

        if pickup_assignment.status != TaskAssignment.Status.OFFERED:
            raise ValueError("Csak felajánlott (OFFERED) assignment utasítható el")

        if pickup_assignment.task.task_type != Task.TaskType.PICKUP:
            raise ValueError("Csak PICKUP assignment utasítható el.")

        rejected_courier_id = pickup_assignment.courier_id
        pickup_task = pickup_assignment.task

        delivery_assignment = (
            TaskAssignment.objects
            .select_for_update()
            .filter(
                task__order_id=pickup_task.order_id,
                task__task_type=Task.TaskType.DELIVERY,
                is_active=True,
            )
            .first()
        )

        if not delivery_assignment:
            raise ValueError("Nem található aktív DELIVERY assignment.")

        # PICKUP visszaállítása
        pickup_assignment.courier = None
        pickup_assignment.status = TaskAssignment.Status.CREATED
        pickup_assignment.assigned_at = None
        pickup_assignment.matching_snapshot = None

        pickup_assignment.save(
            update_fields=[
                "courier",
                "status",
                "assigned_at",
                "matching_snapshot",
                "updated_at",
            ]
        )

        # DELIVERY visszaállítása
        delivery_assignment.courier = None
        delivery_assignment.status = TaskAssignment.Status.CREATED

        delivery_assignment.save(
            update_fields=[
                "courier",
                "status",
                "updated_at",
            ]
        )

        return {
            "pickup_task": pickup_task,
            "rejected_courier_id": rejected_courier_id,
        }

    @staticmethod
    @transaction.atomic
    def complete_assignment(assignment: TaskAssignment) -> TaskAssignment:
        """Assignment lezárása — a task lezárásával együtt hívandó."""
        assignment.status = TaskAssignment.Status.COMPLETED
        assignment.is_active = False
        assignment.completed_at = timezone.now()
        assignment.save(update_fields=["status", "is_active", "completed_at", "updated_at"])
        return assignment

    @staticmethod
    @transaction.atomic
    def cancel_assignment(assignment: TaskAssignment, reason: str = None):
        """Admin/ügyfélszolgálat visszavonja (pl. DELIVERY-nél, mivel a courier itt nem dönthet)."""
        assignment.status = TaskAssignment.Status.CANCELLED
        assignment.is_active = False
        assignment.save(update_fields=["status", "is_active", "updated_at"])
        # TODO: audit log (reason), ha lesz hozzá infrastruktúra
        return assignment

    @staticmethod
    @transaction.atomic
    def close_courier_active_tasks(courier) -> int:

        active_assignments = TaskAssignment.objects.filter(
            courier=courier,
            status__in=[
                TaskAssignment.Status.ACCEPTED,
                TaskAssignment.Status.ACTIVE,
            ],
            is_active=True,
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