import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from ..service.courier_service import ACTIVE_TASK_STATUSES, CourierPositionService
from ..models import Courier, Order, TaskAssignment


class CourierPositionConsumer(AsyncWebsocketConsumer):
    """Courier oldal: folyamatosan KÜLDI a saját pozícióját."""
    """Kapcsolat létrehozása Websocket-el, jogosultságok ellenőrzése"""
    @database_sync_to_async
    def get_courier(self, user):
        try:
            return user.courier
        except Courier.DoesNotExist:
            return None
        
    async def connect(self):
        user = self.scope["user"]

        if not user.is_authenticated:
            await self.close()
            return
        
        self.courier = await self.get_courier(user)

        if self.courier is None:
            await self.close()
            return

        self.group_name = None
        print(f"Websocket kapcsolat létrejött. Futár {self.courier}")
        await self.accept()
    """Kapcsolat bontása Websocket-el"""
    async def disconnect(self, close_code):
        if self.group_name:
            await self.channel_layer.group_discard(self.group_name, self.channel_name)
            print(f"Kapcsolat bontása a websocket-el. Code: {close_code}")
    """Futártól beérkező pozíció adatok feldolgozása"""
    async def receive(self, text_data):
        data = json.loads(text_data)
        order_id = data.get("order_id")
        latitude = data.get("latitude")
        longitude = data.get("longitude")

        order = await self._get_order(order_id) if order_id else None

        # 1. élő pozíció frissítése + ritkított puffer (service réteg)
        await database_sync_to_async(CourierPositionService.update_live_position)(
            self.courier, latitude, longitude, order
        )

        # 2. broadcast az adott rendelés csoportjának (admin dashboard + vásárló)
        if order:
            group_name = f"order_tracking_{order.id}"
            await self.channel_layer.group_send(
                group_name,
                {
                    "type": "position.update",
                    "latitude": latitude,
                    "longitude": longitude,
                },
            )

    @database_sync_to_async
    def _get_order(self, order_id):
        return Order.objects.filter(id=order_id, courier=self.courier).first()


class OrderTrackingConsumer(AsyncWebsocketConsumer):
    """Admin/vásárló oldal: folyamatosan KAPJA a courier pozícióját egy adott rendeléshez."""

    async def connect(self):
        self.order_id = self.scope["url_route"]["kwargs"]["order_id"]
        user = self.scope["user"]

        allowed = await self._check_permission(user, self.order_id)
        if not allowed:
            await self.close(code=4403)
            return

        self.group_name = f"order_tracking_{self.order_id}"
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def position_update(self, event):
        await self.send(text_data=json.dumps({
            "latitude": event["latitude"],
            "longitude": event["longitude"],
        }))

    @database_sync_to_async
    def _check_permission(self, user, order_id):
        if user.is_staff:
            return True
        return TaskAssignment.objects.filter(
            is_active=True,
            task__order_id=order_id,
            task__order__customer=user,
            task__status__in=ACTIVE_TASK_STATUSES,
        ).exists()