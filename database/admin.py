from django.contrib import admin
from django.contrib.auth.models import User,Group
from django.contrib.auth import get_user_model  # <-- EZ HIÁNYZIK
# Register your models here.
from .models import Country, Region, Holiday, CountryHoliday, RegionHoliday, City, Address, TimeBonus, TimeBonusVehicle, DailyBonus, DailyBonusVehicle, ActivityLevelThreshold, ActivityStat, ActivityStatHistory, CityWeather, CityVehicle, Courier, CourierBillingAddress, CourierBillingAccount, Equipment, CourierPayment, CourierCity, Allergen, Ingredient, Product, ProductImage, Restaurant, OpeningTime, SpecialOpeningHours, ProductCategory, RestaurantProduct, RestaurantProductImage, RestaurantHolidays, Customer, CustomerBillingAddress, CustomerPaymentMethod, CustomerDeliveryAddress, Order, OrderItem, Task, TaskAssignment
##alap térkép módosítás
from django.contrib.gis.admin import GISModelAdmin
class CityAdmin(GISModelAdmin):
    default_lon = 18.23 * 1000000  # Alapértelmezett hosszúság (Pécs)
    default_lat = 46.08 * 1000000  # Alapértelmezett szélesség (Pécs)
    default_zoom = 12  # Zoom szint

    # Alapértelmezett térképréteg módosítása (NASA helyett OpenStreetMap)
    map_template = "gis/admin/openstreetmap.html"

#
User = get_user_model()
##
models = [
    Country, Region, Holiday, CountryHoliday, RegionHoliday, City, Address, TimeBonus, TimeBonusVehicle, DailyBonus, DailyBonusVehicle, ActivityLevelThreshold, ActivityStat, ActivityStatHistory, CityWeather, CityVehicle, Courier, CourierBillingAddress, CourierBillingAccount, Equipment, CourierPayment, CourierCity, Allergen, Ingredient, Product, ProductImage, Restaurant, OpeningTime, SpecialOpeningHours, ProductCategory, RestaurantProduct, RestaurantProductImage, RestaurantHolidays, Customer, CustomerBillingAddress, CustomerPaymentMethod, CustomerDeliveryAddress, Order, OrderItem, Task, TaskAssignment

]
 
for model in models:
    admin.site.register(model)  
##
class RestaurantAdmin(admin.ModelAdmin):
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "user":
            try:
                restaurant_group = Group.objects.get(name='Restaurant')
                kwargs["queryset"] = User.objects.filter(groups=restaurant_group)
            except Group.DoesNotExist:
                kwargs["queryset"] = User.objects.none()
        return super().formfield_for_foreignkey(db_field, request, **kwargs)  

