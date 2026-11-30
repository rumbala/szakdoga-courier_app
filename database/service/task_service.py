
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
        print("megnyitáááás")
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
    def create_assignement_for_task(task: Task,order: Order) -> TaskAssignment:
        """
        TaskAssignements létrehozása PICKUP és DELIVERY Task-okhoz.
        is_active=True szűrő feltétel biztosítja, hogy nem keletkezik duplikáció.
        Futárcsere esetén először le kell zárni az aktív assignementet.
        TODO: tesztelési lehetőségek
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
        
        """
        Futár számára felajánláshoz tökéletes
        """
        #if self.(courier) >= COURIER_MAX_ACTIVE_TASKS:
        #    raise ValueError(f"{courier} elérte a maximális aktív feladatszámot ({COURIER_MAX_ACTIVE_TASKS}).")

        initial_status = (
            TaskAssignment.Status.OFFERED
            if task.task_type == Task.TaskType.PICKUP
            else TaskAssignment.Status.ACCEPTED
        )

        assignment = TaskAssignment.objects.create(
            task=task,
            courier=courier,
            status=initial_status,
            assignment_fee=TEST_ASSIGNMENT_FEE,
            matching_snapshot=matching_snapshot,
            route_sequence=TaskAssignmentService._next_route_sequence(courier),
            is_active=(initial_status == TaskAssignment.Status.ACCEPTED),
        )

        if initial_status == TaskAssignment.Status.ACCEPTED:
            assignment.assigned_at = timezone.now()
            assignment.save(update_fields=["assigned_at"])
            task.status = Task.Status.ASSIGNED
            task.save(update_fields=["status", "updated_at"])

        return assignment

    @staticmethod
    @transaction.atomic
    def accept_assignment(assignment: TaskAssignment) -> TaskAssignment:
        """Courier elfogadja a felajánlott PICKUP task-ot."""
        #TODO: egyéb ellenőrzések
        if assignment.status != TaskAssignment.Status.OFFERED:
            raise ValueError("Csak felajánlott (OFFERED) assignment fogadható el.")

        assignment.status = TaskAssignment.Status.ACCEPTED
        assignment.is_active = True
        assignment.assigned_at = timezone.now()
        assignment.save(update_fields=["status", "is_active", "assigned_at", "updated_at"])

        assignment.task.status = Task.Status.ASSIGNED
        assignment.task.save(update_fields=["status", "updated_at"])

        return assignment

    @staticmethod
    @transaction.atomic
    def reject_assignment(assignment: TaskAssignment):
        #TODO: egyéb ellenőrzések
        """
        Courier elutasítja a felajánlott PICKUP task-ot.
        Pickup estében csak lekerül a futárról. Késbbi javaslatként megfogalmazható, hoyg ezt is mentsük. TODO —
        a hívó (matching-algoritmus) felelőssége új courier-t keresni.
        """
        if assignment.status != TaskAssignment.Status.OFFERED:
            raise ValueError("Csak felajánlott (OFFERED) assignment utasítható el.")

        return None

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