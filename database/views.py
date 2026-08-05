from django.shortcuts import render

# Create your views here.
from django.http import HttpResponse
from rest_framework import generics
from rest_framework.permissions import AllowAny

def index(request):
    return HttpResponse("Hello, world. You're at the polls index.")

# #for image handling
# from rest_framework import viewsets
# from .models import Image
# from .serializers import ImageSerializer
#  class ImageViewSet(viewsets.ModelViewSet):
#     queryset = Image.objects.all()
#     serializer_class = ImageSerializer
    
# init api_view 07.29
from rest_framework.decorators import api_view
from rest_framework.response import Response # rendereli a kapott adatokat
from rest_framework import status
from .serializers import CourierRegistrationSerializer
#----------------------------------------
#------Courier registration--------------
#----------------------------------------
class CourierRegistrationView(generics.CreateAPIView):
    serializer_class = CourierRegistrationSerializer
    permission_classes = [AllowAny]
#amit megjeleniteni akarunk azt is .model és a serializer hozzá https://www.youtube.com/watch?v=NoLF7Dlu5mc
#https://www.reddit.com/r/django/comments/s54925/is_there_an_easy_way_to_create_rest_apis_for_an/