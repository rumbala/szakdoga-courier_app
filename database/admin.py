from django import forms
from django.contrib import admin
from django.contrib.auth.models import User, Group
from django.contrib.auth import get_user_model  # <-- EZ HIÁNYZIK
# Register your models here.
from .models import Country, Region, Holiday, CountryHoliday, RegionHoliday, City, Address, TimeBonus, TimeBonusVehicle, DailyBonus, DailyBonusVehicle, ActivityLevelThreshold, ActivityStat, ActivityStatHistory, CityWeather, CityVehicle, Courier, CourierBillingAddress, CourierBillingAccount, Equipment, CourierPayment, CourierCity, Allergen, Ingredient, Product, ProductImage, Restaurant, OpeningTime, SpecialOpeningHours, ProductCategory, RestaurantProduct, RestaurantProductImage, RestaurantHolidays, Customer, CustomerBillingAddress, CustomerPaymentMethod, CustomerDeliveryAddress, Order, OrderItem, Task, TaskAssignment

##alap térkép módosítás
from django.contrib import admin
from django.contrib.gis.admin import GISModelAdmin
from django.contrib.gis.forms.widgets import OSMWidget  # FONTOS IMPORT!
class CustomOSMWidget(OSMWidget):
    map_srid = 3857  #SRID (WGS 84) koordináta rendszer 4326
GIS_WIDGET_KWARGS = {
    'attrs': {
        'default_lon': 18.2281,  # Pécs hosszúság
        'default_lat': 46.0727,  # Pécs szélesség
        'default_zoom': 12,      # Város szintű zoom
        'point_zoom': 13,
    }
}

@admin.register(City)
class CityAdmin(GISModelAdmin):
    gis_widget = CustomOSMWidget
    gis_widget_kwargs = GIS_WIDGET_KWARGS

    def save_model(self, request, obj, form, change):
        print("FORM LOCATION:", form.cleaned_data.get("location"))
        print("OBJECT LOCATION:", obj.location)
        print("LOCATION SRID:", obj.location.srid if obj.location else None)

        super().save_model(request, obj, form, change)
@admin.register(Address)
class AddressAdmin(GISModelAdmin):
    gis_widget = CustomOSMWidget
    gis_widget_kwargs = GIS_WIDGET_KWARGS
    def save_model(self, request, obj, form, change):
        print("\n========== ADDRESS GPS DEBUG ==========")
        print("Cím:", obj)
        print("FORM GPS:", form.cleaned_data.get("gps_location"))

        print(
            "FORM SRID:",
            form.cleaned_data["gps_location"].srid
            if form.cleaned_data.get("gps_location")
            else None
        )

        super().save_model(request, obj, form, change)

        # Újra lekérjük az adatbázisból a ténylegesen mentett értéket
        obj.refresh_from_db()

        gps = obj.gps_location

        print("SAVED GPS:", gps)
        print("SAVED SRID:", gps.srid if gps else None)

        if gps:
            print("SAVED LONGITUDE (X):", gps.x)
            print("SAVED LATITUDE (Y):", gps.y)

            gps_wgs84 = gps.clone()

            if gps_wgs84.srid != 4326:
                gps_wgs84.transform(4326)

            print("WGS84 LONGITUDE:", gps_wgs84.x)
            print("WGS84 LATITUDE:", gps_wgs84.y)

        print("=======================================\n")
@admin.register(Restaurant)
class RestaurantAdmin(GISModelAdmin):
    gis_widget = CustomOSMWidget
    gis_widget_kwargs = GIS_WIDGET_KWARGS

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "user":
            try:
                restaurant_group = Group.objects.get(name='Restaurant')
                kwargs["queryset"] = User.objects.filter(groups=restaurant_group)
            except Group.DoesNotExist:
                kwargs["queryset"] = User.objects.none()
        return super().formfield_for_foreignkey(db_field, request, **kwargs)  
    
@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    filter_horizontal = ("ingredients",)

#
User = get_user_model()
##
models = [
    Country, Region, Holiday, CountryHoliday, RegionHoliday, TimeBonus, RestaurantProduct, TimeBonusVehicle, DailyBonus, DailyBonusVehicle, ActivityLevelThreshold, ActivityStat, ActivityStatHistory, CityWeather, CityVehicle, Courier, CourierBillingAddress, CourierBillingAccount, Equipment, CourierPayment, CourierCity, Allergen, Ingredient, ProductImage, OpeningTime, SpecialOpeningHours, ProductCategory, RestaurantProductImage, RestaurantHolidays, Customer, CustomerBillingAddress, CustomerPaymentMethod, CustomerDeliveryAddress, Order, OrderItem, Task, TaskAssignment
#City
]
 
for model in models:
    admin.site.register(model)  
##
