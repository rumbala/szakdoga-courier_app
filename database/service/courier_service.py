from ..models import CourierPosition
from rest_framework import serializers
class CourierPositionService:
    @staticmethod
    def update(courier, latitude, longitude):
        position, _ = CourierPosition.objects.update_or_create(
            courier=courier,
            defaults={
                "latitude": latitude,
                "longitude": longitude,
            }
        )
        return position

    @staticmethod
    def get(courier):
        position = CourierPosition.objects.filter(courier=courier).first()
        if not position:
            raise serializers.ValidationError(
                "A futárnak még nincs rögzített pozíciója."
            )

        return position
        return CourierPosition.objects.filter(courier=courier).first()