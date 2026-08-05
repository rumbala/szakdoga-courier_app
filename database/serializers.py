from rest_framework import serializers #library - package
from .models import Image #Maga az Image user
#Miként alakuljanak a model-ek JSON formátumó objektummá
class ImageSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = Image
        fields = ['image_id', 'image_name', 'image_url', 'image_alt']

    def get_image_url(self, obj):
        request = self.context.get('request')
        if obj.image_file:
            return request.build_absolute_uri(obj.image_file.url)
        return None
