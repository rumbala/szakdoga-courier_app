# services/test_order_service.py
"""
order_generator_service - kizárólag TEST környezetben.
Rendeléseket generál, létező Customer/Restaurant/RestaurantProduct adatokból.
"""
import random
from collections import Counter
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from ..models import (
    Customer,
    CustomerDeliveryAddress,
    CustomerBillingAddress,
    Restaurant,
    RestaurantProduct,
    Order,
    OrderItem,
)

TEST_BASE_FEE = Decimal("300.00")
TEST_DELIVERY_FEE = Decimal("500.00")
TEST_SERVICE_FEE = Decimal("100.00")
TEST_TAX_RATE = Decimal("0.27")  # ÁFA, tételenként számolva
TEST_CURRENCY = Order.Currency.HUF
TEST_MIN_ITEMS = 1
TEST_MAX_ITEMS = 7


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
    def _get_random_restaurant():
        """Csak olyan étterem, aminek van aktív terméke."""
        restaurant = (
            Restaurant.objects
            .filter(products__is_active=True)
            .distinct()
            .order_by("?")
            .first()
        )

        if restaurant is None:
            raise ValueError("Nincs aktív termékkel rendelkező étterem.")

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
    def create_order(customer=None, restaurant=None):
        """Teszt-rendelés generálása. customer/restaurant opcionálisan megadható, egyébként random."""
        if customer is None:
            customer, delivery_link = TestOrderService._get_random_customer_with_address()
        else:
            delivery_link = TestOrderService._get_default_delivery_address(customer)

        restaurant = restaurant or TestOrderService._get_random_restaurant()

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

        return order