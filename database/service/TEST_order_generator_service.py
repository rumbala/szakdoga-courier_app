# services/test_order_service.py
"""
order_generator_service - kizárólag TEST környezetben.
Rendeléseket generál, létező Customer/Restaurant/RestaurantProduct adatokból.
"""
import random
import time
from collections import Counter
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from database.service.courier_matching_service import CourierMatchingService
from ..models import (
    Customer,
    CustomerDeliveryAddress,
    CustomerBillingAddress,
    Restaurant,
    RestaurantProduct,
    Order,
    OrderItem,
    TaskAssignment,
)

from django.db.models import Count
from ..models import City, Task
from .task_service import TaskService, TaskAssignmentService


TEST_BASE_FEE = Decimal("300.00")
TEST_DELIVERY_FEE = Decimal("500.00")
TEST_SERVICE_FEE = Decimal("100.00")
TEST_TAX_RATE = Decimal("0.27")  # ÁFA, tételenként számolva
TEST_CURRENCY = Order.Currency.HUF
TEST_MIN_ITEMS = 1
TEST_MAX_ITEMS = 7

class OrderMonitoringService:

    MIN_PICKUP_TASKS = 3
    INTERVAL_SECONDS = 60

    # Szerver memóriájában tárolt tesztadatok
    collected_orders = {}
    collected_tasks = {}
    @staticmethod
    def check_cities():

        results = []

        for city in City.objects.all():
            # 1. CREATED rendelések lekérése városonként
            new_orders = list(
                Order.objects.filter(
                    restaurant__address__city=city,
                    status=Order.Status.CREATED,
                ).select_related(
                    "restaurant",
                    "restaurant__address",
                ).order_by("restaurant_submit_time")
            )

            missing_count = max(
                0,
                OrderMonitoringService.MIN_PICKUP_TASKS - len(new_orders),
            )

            print(f"[MONITOR] {city.name}: {len(new_orders)} CREATED rendelés.")
            # 2. Hiányzó rendelések létrehozása
            for _ in range(missing_count):

                order = TestOrderService.create_order(city=city)
                new_orders.append(order)

                print(f"[MONITOR] Új rendelés létrehozva:#{order.pk} - {city.name}")

            # 3. Rendelések tárolása memóriában
            OrderMonitoringService.collected_orders[city.pk] = new_orders

            # 4. Taskok ellenőrzése és pótlása
            city_tasks = []

            for order in new_orders:

                tasks = Task.objects.filter(order=order)
                
                pickup_task = tasks.filter(
                    task_type=Task.TaskType.PICKUP
                ).first()

                delivery_task = tasks.filter(
                    task_type=Task.TaskType.DELIVERY
                ).first()

                if not pickup_task or not delivery_task:

                    created_pickup, created_delivery = (
                        TaskService.create_tasks_from_order(order)
                    )

                    pickup_task = pickup_task or created_pickup
                    delivery_task = delivery_task or created_delivery

                    print(
                        f"[MONITOR] Taskok létrehozva: "
                        f"Order #{order.pk}"
                    )

                # 5. Assignmentek ellenőrzése és pótlása
                for task in (pickup_task,delivery_task):

                    if not TaskAssignment.objects.filter(
                        task=task,
                        is_active=True,
                    ).exists():

                        TaskAssignmentService.create_assignement_for_task(
                            task,
                            order,
                        )

                city_tasks.extend([
                    pickup_task,
                    delivery_task,
                ])

            # 6. Taskok tárolása
            OrderMonitoringService.collected_tasks[city.pk] = city_tasks
            # Kizárólag a pickup taskok kiosztása
            for pickup_task in city_tasks:
                if pickup_task.task_type != Task.TaskType.PICKUP:
                    continue

                if TaskAssignment.objects.filter(
                    task=pickup_task,
                    is_active=True,
                ).exists():
                    continue

                assignment = CourierMatchingService.get_ranked_candidates(pickup_task)

                if assignment:
                    delivery_task = next(
                        (
                            task for task in city_tasks
                            if task.order_id == pickup_task.order_id
                            and task.task_type == Task.TaskType.DELIVERY
                        ),
                        None,
                    )

                    if delivery_task and not TaskAssignment.objects.filter(
                        task=delivery_task,
                        is_active=True,
                    ).exists():
                        TaskAssignmentService.create_assignement_for_task(
                            delivery_task,
                            assignment.courier,
                            initial_status=TaskAssignment.Status.CREATED,
                        )

            print(
                f"[MONITOR] {city.name}: "
                f"{len(new_orders)} rendelés, "
                f"{len(city_tasks)} task a memóriában."
            )

        return OrderMonitoringService.collected_orders

    @staticmethod
    def run_forever():

        print("[MONITOR] Elindult.")

        try:
            while True:

                print("[MONITOR] Rendelések és taskok ellenőrzése.")

                OrderMonitoringService.check_cities()

                print("[MATCHING] Batch kiosztás indul.")

                assigned = CourierMatchingService.assign_pending_pickups()

                print(
                    f"[MATCHING] Sikeresen kiosztott feladatok: "
                    f"{len(assigned)}"
                )

                time.sleep(OrderMonitoringService.INTERVAL_SECONDS)

        except KeyboardInterrupt:
            print("[MONITOR] Leállítva.")

    
class TestOrderService:

    @staticmethod
    def _get_random_customer_with_address():
        """Olyan random customer és delivery address visszaadása,
            amelyhez tartozik default delivery cím."""
        customer_delivery_address = (
            CustomerDeliveryAddress.objects
            .select_related("customer", "delivery_address")
            .filter(is_default=True)
            .order_by("?")
            .first()
        )

        if not customer_delivery_address:
            raise ValueError("Nincs olyan customer, akinek van default delivery címe.")

        return (
            customer_delivery_address.customer,
            customer_delivery_address,
        )

    @staticmethod
    def _get_default_delivery_address(customer):
        delivery_link = CustomerDeliveryAddress.objects.filter(
                    customer=customer, is_default=True
                ).select_related("delivery_address").first()
        if not delivery_link:
            raise ValueError(f"{customer} customernek nincs default szállítási címe.")
        return delivery_link
    
    @staticmethod
    def _get_default_billing_address(customer):
        address_link = CustomerBillingAddress.objects.filter(
            customer=customer, is_default=True
        ).select_related("address").first()
        if not address_link:
            raise ValueError(f"{customer} customernek nincs default számlázási címe.")
        return address_link

    @staticmethod
    def _get_random_restaurant(city=None):
        """Csak olyan étterem, aminek van aktív terméke."""
        filters = {
            "products__is_active": True,
        }

        if city is not None:
            filters["address__city"] = city

        restaurant = (
            Restaurant.objects
            .filter(**filters)
            .distinct()
            .order_by("?")
            .first()
        )
        if restaurant is None:
            raise ValueError(
                f"Nincs aktív termékkel rendelkező étterem. Város: {city}"
            )

        return restaurant

    @staticmethod
    def _get_random_products(restaurant):
        """1 DB query -> Python random.choices, ismétlés megengedett, majd összesítve."""
        products = list(RestaurantProduct.objects.filter(restaurant=restaurant, is_active=True))
        if not products:
            raise ValueError(f"{restaurant} étteremnek nincs aktív terméke.")

        count = random.randint(TEST_MIN_ITEMS, TEST_MAX_ITEMS)
        chosen = random.choices(products, k=count)

        quantities = Counter(chosen)
        return quantities  # {RestaurantProduct: quantity}

    @staticmethod
    @transaction.atomic
    def create_order(customer=None, restaurant=None, city="Pécs"):
        """Teszt-rendelés generálása. customer/restaurant opcionálisan megadható, egyébként random."""
        if customer is None:
            customer, delivery_link = TestOrderService._get_random_customer_with_address()
        else:
            delivery_link = TestOrderService._get_default_delivery_address(customer)
        # Alapértelmezett város: Pécs
        restaurant = restaurant or TestOrderService._get_random_restaurant(city)

        billing_link = TestOrderService._get_default_billing_address(customer)

        product_quantities = TestOrderService._get_random_products(restaurant)

        order = Order.objects.create(
            customer=customer,
            restaurant=restaurant,
            customer_delivery_address=delivery_link,
            customer_billing_address=billing_link,
            restaurant_submit_time=timezone.now(),
            min_to_ready=None,  # egyelőre nincs számolva
            payment_mode=Order.PaymentMode.CARD,
            food_price=Decimal("0.00"),   # lent frissítjük
            base_fee=TEST_BASE_FEE,
            delivery_fee=TEST_DELIVERY_FEE,
            service_fee=TEST_SERVICE_FEE,
            total_price=Decimal("0.00"),  # lent frissítjük
            currency=TEST_CURRENCY,
            status=Order.Status.CREATED,
        )

        order_items = []
        food_price = Decimal("0.00")
        min_to_ready = 0
        for product, quantity in product_quantities.items():
            unit_price = product.price
            total_price = unit_price * quantity

            tax = (total_price * TEST_TAX_RATE).quantize(Decimal("0.01"))
            order_items.append(OrderItem(
                order=order,
                product=product,
                quantity=quantity,
                unit_price=unit_price,
                total_price=total_price,
                tax=tax,
            ))
            food_price += total_price

            min_to_ready = max( # v1.0 szimplán a legnagyobb érték
                min_to_ready,
                product.preparation_time_minutes
            )

        OrderItem.objects.bulk_create(order_items)

        order.food_price = food_price
        order.total_price = food_price + TEST_BASE_FEE + TEST_DELIVERY_FEE + TEST_SERVICE_FEE
        order.min_to_ready = min_to_ready
        order.save(update_fields=["food_price", "total_price", "min_to_ready"])
        print(f"City:{city} rendelése létrehozva {restaurant}-ban")
        return order

if __name__ == "__main__":
    OrderMonitoringService.run_forever()