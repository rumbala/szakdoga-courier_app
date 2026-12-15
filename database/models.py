#from django.db import models
import uuid

from django.contrib.gis.db import models
from django.contrib.auth.models import User
from django.db.models import Q
#from django.contrib.postgres.fields import JSONField --- elavult(?)
# Új (Django 3.1+) - minden DB-re működik
from django.db.models import JSONField
from phonenumber_field.modelfields import PhoneNumberField
#Current Activity calculation on Runtime Backend
# Majd telepítés:
###pip install -r requirements.txt
### ---------------------------------------------------- ###
### -----------------Country related----------------- ###
### ---------------------------------------------------- ###
class Country(models.Model):
    code = models.CharField(max_length=2, unique=True)  # ISO: HU, DE, AT
    name = models.CharField(max_length=100)

    def __str__(self):
        return f"{self.code} - ({self.code})"
    
class Region(models.Model):
    country = models.ForeignKey(Country, on_delete=models.PROTECT, related_name='regions')
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=10, blank=True, null=True)
    def __str__(self):
        return f"{self.name} ({self.country.code})"
    
class Holiday(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    def __str__(self):
         return f"{self.name} ({self.description})"
    
class CountryHoliday(models.Model):
    country = models.ForeignKey(Country,on_delete=models.PROTECT,related_name='holidays')
    holiday = models.ForeignKey(Holiday,on_delete=models.CASCADE,related_name='country_definitions')

    date = models.DateField()
    is_public_holiday = models.BooleanField(help_text="Munkaszüneti nap-e az adott országban")

    class Meta:
        unique_together = ('holiday', 'country', 'date')
        verbose_name = 'Országos szabadnapok'
    def __str__(self):
         return f"{self.country.name} ({self.holiday.name}) {self.date}"
class RegionHoliday(models.Model):
    holiday = models.ForeignKey(Holiday,on_delete=models.CASCADE,related_name='region_definitions')

    region = models.ForeignKey(Region,on_delete=models.PROTECT,related_name='holidays')

    date = models.DateField()

    is_public_holiday = models.BooleanField()

    class Meta:
        unique_together = ('holiday', 'region', 'date')
    def __str__(self):
        return f"{self.region.name} - {self.holiday.name} ({self.date})"
class VehicleType(models.TextChoices):
    CAR = 'CAR', 'Car'
    SCOOTER = 'SCOOTER', 'Scooter'
    BICYCLE = 'BICYCLE', 'Bicycle'

### ---------------------------------------------------- ###
### -----------------City related----------------- ###
### ---------------------------------------------------- ###
class City(models.Model):
    name = models.CharField(max_length=100)
    country = models.ForeignKey(Country,on_delete=models.PROTECT,related_name='cities')
    region = models.ForeignKey(Region,on_delete=models.PROTECT,null=True,blank=True,related_name='cities')
    base_fee = models.DecimalField(max_digits=10, decimal_places=2,help_text="Courier base free")
    location = models.PolygonField(srid=4326, null=True, blank=True)
    
    def __str__(self):
        return f"{self.name} ({self.country.code})" 

class Address(models.Model):
    city = models.ForeignKey(City, on_delete=models.SET_NULL,related_name="addresses", null=True)

    postal_code = models.CharField(max_length=20)
    street = models.CharField(max_length=255)
    house_number = models.CharField(max_length=10)
    doorbell = models.CharField(max_length=10,null=True, blank=True)

    floor_number = models.IntegerField(null=True, blank=True)
    door_number = models.CharField(max_length=10, blank=True)

    gps_location = models.PointField(srid=4326,spatial_index=True, null=True, blank=True)

    def __str__(self):
        return f"{self.street} {self.house_number}, {self.city}"
class Weekday(models.IntegerChoices):
    MONDAY = 0, 'Monday'
    TUESDAY = 1, 'Tuesday'
    WEDNESDAY = 2, 'Wednesday'
    THURSDAY = 3, 'Thursday'
    FRIDAY = 4, 'Friday'
    SATURDAY = 5, 'Saturday'
    SUNDAY = 6, 'Sunday'

class BonusType(models.TextChoices):
        PERCENTAGE = 'PERCENTAGE'
        FIXED = 'FIXED'

class TimeBonus(models.Model):
    city = models.ForeignKey(City,on_delete=models.SET_NULL,related_name='time_bonuses', null=True)
    weekday = models.PositiveSmallIntegerField(choices=Weekday.choices)

    start_time = models.TimeField()
    end_time = models.TimeField()

    bonus_type = models.CharField(max_length=10,choices=BonusType.choices)
    bonus_value = models.DecimalField(max_digits=6,decimal_places=2)

    class Meta:
        unique_together = (
            'city', 'weekday', 'start_time', 'end_time'
        )

class TimeBonusVehicle(models.Model):
    time_bonus = models.ForeignKey(TimeBonus, on_delete=models.SET_NULL, related_name='vehicle_rules', null=True)#cascade a sok kapcsolat miatt, protectnél minden timebonveh-t törölni kellene, hogy timebonus törölhető legyen
    vehicle_type = models.CharField(max_length=20,choices=VehicleType.choices)

    class Meta:
        unique_together = ('time_bonus', 'vehicle_type')

class DailyBonus(models.Model):
    city = models.ForeignKey(City,on_delete=models.PROTECT,related_name='daily_bonuses')

    date = models.DateField()

    start_time = models.TimeField()
    end_time = models.TimeField()

    bonus_type = models.CharField(max_length=10,choices=BonusType.choices)

    bonus_value = models.DecimalField(max_digits=6,decimal_places=2)

    reason = models.CharField(max_length=255,blank=True)

    class Meta:
        unique_together = (
            'city', 'date', 'start_time', 'end_time'
        )

class DailyBonusVehicle(models.Model):
    daily_bonus = models.ForeignKey(DailyBonus, on_delete=models.CASCADE, related_name='vehicle_rules')
    vehicle_type = models.CharField(max_length=20, choices=VehicleType.choices)


    class Meta:
        unique_together = ('daily_bonus', 'vehicle_type')

class ActivityLevel(models.TextChoices):
        LOW = 'LOW', 'Low'
        MEDIUM = 'MEDIUM', 'Medium'
        HIGH = 'HIGH', 'High'

class ActivityLevelThreshold(models.Model):#Runtime data: load_ratio = orders_count / available_couriers, 
    
    city = models.ForeignKey(City,on_delete=models.SET_NULL,related_name='activities_treshold', null=True)
    min_ratio_top = models.DecimalField(max_digits=5, decimal_places=2,help_text="bottom ratio to activity level;minimum")
    
    level = models.CharField(
        max_length=10,
        choices=[
            ('LOW', 'Low'),
            ('MEDIUM', 'Medium'),
            ('HIGH', 'High')
        ]
    )
    class Meta:
        unique_together = ('city', 'level')

class ActivityStat(models.Model):#Aggregated
    city = models.ForeignKey(City,on_delete=models.SET_NULL,related_name='activity_stats', null=True)

    weekday = models.PositiveSmallIntegerField(choices=Weekday.choices)

    start_time = models.TimeField()
    end_time = models.TimeField()

    avg_ratio_top = models.DecimalField(max_digits=5, decimal_places=2,help_text="Átlagos terheltségi arány (orders_count / available_couriers) az elmúlt hetek alapján.")

    class Meta:
        unique_together = ('city', 'weekday', 'start_time', 'end_time')

class ActivityStatHistory(models.Model):#Raw history data
    city = models.ForeignKey(City,on_delete=models.SET_NULL,related_name='activity_stats_history', null=True)

    weekday = models.PositiveSmallIntegerField(choices=Weekday.choices)
    date = models.DateField()
    
    start_time = models.TimeField()
    end_time = models.TimeField()

    order_count = models.PositiveIntegerField()
    available_couriers = models.PositiveIntegerField()

    historical_ratio  = models.DecimalField(max_digits=5,decimal_places=2,help_text="Pl. az adott órában a tophoz viszonyított arány")

    class Meta:
        unique_together = ('city', 'date', 'start_time', 'end_time')

class WeatherCondition(models.TextChoices):
    CLEAR = "CLEAR", "Clear"
    RAIN = "RAIN", "Rain"
    SNOW = "SNOW", "Snow"
    STORM = "STORM", "Storm"
    HEATWAVE = "HEATWAVE", "Heatwave"
    COLD = "COLD", "Cold"

class CityWeather(models.Model):
    city = models.ForeignKey(City, on_delete=models.SET_NULL, related_name="weather_rules", null=True)
    condition = models.CharField(max_length=20, choices=WeatherCondition.choices)

    vehicle_type = models.CharField(max_length=20, choices=VehicleType.choices)

    fee_type = models.CharField(max_length=10, choices=BonusType.choices)
    fee_adjustment = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        unique_together = ('city', 'condition', 'vehicle_type')


    
### ---------------------------------------------------- ###
### -----------------Courier related----------------- ###
### ---------------------------------------------------- ###
#TODO átfedés a cityweatherrel a rainbponus, érdemes átgondlni
class CityVehicle(models.Model):
    city = models.ForeignKey(City, on_delete=models.PROTECT, related_name='vehicle_bonuses')
    vehicle_type = models.CharField(max_length=20,choices=VehicleType.choices)
    mountain_bonus = models.DecimalField(max_digits=5, decimal_places=2, default=0.0)
    #rain_bonus = models.DecimalField(max_digits=5, decimal_places=2, default=0.0)
    base_fee = models.DecimalField(max_digits=5, decimal_places=2, default=1)
    class Meta:
        unique_together = ('city', 'vehicle_type')

    def __str__(self):
        return f"{self.city} - {self.vehicle_type}"

class CourierStatus(models.TextChoices):
    AVAILABLE = 'available', 'Available'
    BUSY = 'busy', 'Busy'
    OFFLINE = 'offline', 'Offline'
class Courier(models.Model):
    STATUS_CHOICES = [
        ('available', 'Available'),
        ('busy', 'Busy'),
        ('offline', 'Offline')
    ]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="courier")
    phone_number = PhoneNumberField(region=None)
    cities = models.ManyToManyField(City, through='CourierCity')
    vehicle_type = models.CharField(max_length=20,choices=VehicleType.choices, default=VehicleType.CAR)
    status = models.CharField(max_length=20, choices=CourierStatus.choices, default=CourierStatus.OFFLINE)
    #TODO is_online = /last activity
    def __str__(self):
        return self.user.username
    
class CourierPosition(models.Model):
    """Jelenleg csak >>BACKUP<< ként marad. Positiont >>Redis<< fogja tárolni."""
    courier = models.OneToOneField(Courier,on_delete=models.CASCADE,related_name="position")
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    updated_at = models.DateTimeField(auto_now=True)

class CourierPositionHistory(models.Model):
    """Ritkított GPS snapshotok"""
    snapshot_id = models.UUIDField(default=uuid.uuid4,unique=True,editable=False)
    courier = models.ForeignKey(Courier, on_delete=models.CASCADE, related_name="position_history")
    order = models.ForeignKey("Order", on_delete=models.CASCADE, related_name="position_history")
    position = models.PointField(srid=4326,spatial_index=True,null=True, blank=True)
    recorded_at = models.DateTimeField()

    class Meta:
        indexes = [
            models.Index(fields=["order", "recorded_at"]),
            models.Index(fields=["courier", "recorded_at"]),
        ]
class CourierBillingAddress(models.Model):
    courier = models.ForeignKey(Courier,on_delete=models.CASCADE,related_name='billing_addresses')
    address = models.ForeignKey(Address, on_delete=models.CASCADE, null=True)
    is_default = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['courier'],
                condition=models.Q(is_default=True),
                name='one_active_billing_address_per_courier'
            )
        ]

    def __str__(self):
        return f"{self.courier.name} billing address"

class CourierBillingAccount(models.Model):
    courier = models.ForeignKey('Courier',on_delete=models.CASCADE,related_name='billing_accounts')

    iban = models.CharField(max_length=34)
    tax_number = models.CharField(max_length=50, blank=True)
    account_holder_name = models.CharField(max_length=200)

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['courier'],
                condition=models.Q(is_active=True),
                name='one_active_billing_account_per_courier'
            )
        ]

    def __str__(self):
        return f"{self.courier.username} - {self.iban}"

class Equipment(models.Model):
    class EquipmentType(models.TextChoices): #TODO kibővíteni a listát
        BAG = "BAG", "Delivery Bag"
        RAINCOAT = "RAINCOAT", "Raincoat"
        POWERBANK = "POWERBANK", "Powerbank"
        HELMET = "HELMET", "Helmet"

    courier = models.ForeignKey(Courier, on_delete=models.SET_NULL, null=True, related_name='equipments')
    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    size = models.CharField(max_length=50)
    type = models.CharField(max_length=20, choices=EquipmentType.choices)
    production_date = models.DateField()
    release_date = models.DateField()
    return_date = models.DateField(null=True, blank=True)
   

class CourierPayment(models.Model):
    courier = models.ForeignKey(Courier, on_delete=models.SET_NULL, null=True)
    period_start = models.DateField()
    period_end = models.DateField()
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    note = models.TextField(blank=True)
    class Meta:
        unique_together = ('courier', 'period_start', 'period_end')

    def __str__(self):
        return f"{self.courier} - {self.period_start} / {self.period_end}"

class CourierCity(models.Model):
    courier = models.ForeignKey(Courier, on_delete=models.SET_NULL, null=True)
    city = models.ForeignKey(City, on_delete=models.SET_NULL, null=True)
    start_date = models.DateField(null=True,blank=True)
    last_active = models.DateField(null=True,blank=True)
    is_active = models.BooleanField(default=True)
    class Meta:
        unique_together = ('courier', 'city')

    def __str__(self):
        return f"{self.courier} - {self.city}"


### ---------------------------------------------------- ###
### -------------------Product related------------------ ###
### ---------------------------------------------------- ###
#TODO fejlesztési javaslat: Product -> global/local product

class Allergen(models.Model):# Ingredients-ből lesz származtatva
    code = models.CharField(max_length=20, unique=True) 
    name = models.CharField(max_length=100, unique=True)
    class Meta:
        unique_together = ('code', 'name')
    def __str__(self):
        return f"{self.code} - {self.name}"

class Ingredient(models.Model): 
    name = models.CharField(max_length=100, unique=True)
    allergens = models.ManyToManyField(Allergen, related_name='ingredients', blank=True)
    def __str__(self):
        return self.name

class Product(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)#általános termékinformáció
    is_global = models.BooleanField(default=False)
    #általános összetevők
    ingredients = models.ManyToManyField(Ingredient, related_name='products', blank=True)
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['name'],
                condition=models.Q(is_global=True),
                name='unique_global_product_name'
            )
        ]

    def __str__(self):
        return self.name
    
class ProductImage(models.Model):
    product = models.ForeignKey(Product,on_delete=models.CASCADE,related_name='images')
    image = models.ImageField(upload_to='products/originals/')
    thumbnail = models.ImageField(upload_to='products/thumbnails/', null=True, blank=True)
    is_primary = models.BooleanField(default=False)
    upload_date = models.DateField(auto_now_add=True)
    order = models.PositiveSmallIntegerField(default=0)
    
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['product'],
                condition=models.Q(is_primary=True),
                name='unique_primary_image_per_product'
            )
        ]

    def __str__(self):
        return f"{self.product.name} - {'primary' if self.is_primary else 'secondary'}"

### ---------------------------------------------------- ###
### -----------------Restaurant related----------------- ###
### ---------------------------------------------------- ###  
class Restaurant(models.Model):
    user = models.OneToOneField(User, on_delete=models.SET_NULL, null=True)
    name = models.CharField(max_length=255)
    address = models.ForeignKey(Address, on_delete=models.SET_NULL, null=True, related_name="address")
    phone_number = PhoneNumberField(region=None)
    comment = models.TextField(blank=True)
        ## Removed -- Address contains this two information.
    #location = models.PointField(srid=4326,spatial_index=True, null=False, blank=True)
    #city = models.ForeignKey(City, on_delete=models.PROTECT, null=True, related_name='restaurants')

    class Meta:
        unique_together = ('name', 'address')
    def __str__(self):
        return f"{self.name} restaurant"

class OpeningTime(models.Model):
    restaurant = models.ForeignKey(Restaurant,on_delete=models.SET_NULL,related_name='weekly_opening_hours', null=True)
    weekday = models.PositiveSmallIntegerField(choices=Weekday.choices)
    open_time = models.TimeField()
    close_time = models.TimeField()

    class Meta:
        unique_together = ('restaurant', 'weekday')

    def __str__(self):
        return f"{self.get_weekday_display()}: {self.open_time} - {self.close_time}"
    
#legmagasabb prioritás
class SpecialOpeningHours(models.Model):#nem egyszerre vonatkozik minden étteremre, felújítás,spontán zárás...
    restaurant = models.ForeignKey(Restaurant,on_delete=models.SET_NULL,null=True, related_name='special_opening_hours')
    date = models.DateField()
    is_closed = models.BooleanField(default=False)
    open_time = models.TimeField(null=True, blank=True)
    close_time = models.TimeField(null=True, blank=True)
    reason = models.CharField(max_length=255, blank=True)

    class Meta:
        unique_together = ('restaurant', 'date')
    def __str__(self):
        return f"{self.restaurant.name} - {self.date} ({'Zárva' if self.is_closed else 'Nyitva'})"
#------------------------------------------------------
#--------------Restaurant product related--------------
class ProductCategory(models.Model):
    restaurant = models.ForeignKey(Restaurant,on_delete=models.CASCADE,related_name='categories')
    name = models.CharField(max_length=100)
    parent = models.ForeignKey('self',null=True,blank=True,on_delete=models.CASCADE,related_name='children')

    class Meta:
        unique_together = ('restaurant', 'parent', 'name')
    def __str__(self):
        return f"{self.restaurant.name} - {self.name}"

class RestaurantProduct(models.Model):
    restaurant = models.ForeignKey(Restaurant,on_delete=models.CASCADE,related_name='products')
    product = models.ForeignKey(Product,on_delete=models.CASCADE,related_name='restaurant_products')
    category = models.ManyToManyField(ProductCategory)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    weight_grams = models.PositiveIntegerField(default=0)
    creation_date = models.DateField(auto_now_add=True)
    preparation_time_minutes = models.PositiveIntegerField()
    ingredients = models.ManyToManyField(Ingredient,related_name='restaurant_products',blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ('restaurant', 'product')
    def __str__(self):
        return f"{self.restaurant.name} - {self.product.name}"

class RestaurantProductImage(models.Model):
    product = models.ForeignKey(RestaurantProduct,on_delete=models.CASCADE,related_name='images')
    image = models.ImageField(upload_to='products/originals/')
    thumbnail = models.ImageField(upload_to='products/thumbnails/', null=True, blank=True)
    is_primary = models.BooleanField(default=False) # ha esetleg lenne alapból kép hozzá, de fel akar rakni egy ujat
    order = models.PositiveSmallIntegerField(default=0)
    upload_date = models.DateField(auto_now_add=True)

    class Meta:
        ordering = ['order']
        constraints = [
            models.UniqueConstraint(
                fields=['product'],
                condition=models.Q(is_primary=True),
                name='unique_primary_image_per_restaurant_product'
            )
        ]
    def __str__(self):
        return f"{self.product} - {'primary' if self.is_primary else 'secondary'}"


#-----------------------------------------------
#class RestaurantOpening(models.Model):
#    restaurant = models.ForeignKey(Restaurant, on_delete=models.SET_NULL, null=True, related_name='opening_hours')
    
#    opening_time = models.ForeignKey(OpeningTime, on_delete=models.SET_NULL, null=True)
#    class Meta:
#        unique_together = ('restaurant', 'opening_time')

class RestaurantHolidays(models.Model):
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE)
    holiday_date = models.DateField()
    description = models.CharField(max_length=255, blank=True)

    class Meta:
        unique_together = ('restaurant', 'holiday_date')

    def __str__(self):
        return f"{self.restaurant.name} - {self.holiday_date}"
    

### ---------------------------------------------------- ###
### -----------------Customer related----------------- ###
### ---------------------------------------------------- ###
class Customer(models.Model):
    user = models.OneToOneField(User, on_delete=models.SET_NULL, null=True)
    phone_number = PhoneNumberField(region=None)
    date_of_birth = models.DateField(null=True, blank=True)
    credits = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    def __str__(self):
        return self.user.username if self.user else f"Customer {self.id}"

class CustomerBillingAddress(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='billing_addresses')
    address = models.ForeignKey(Address, on_delete=models.SET_NULL, null=True)
    is_default = models.BooleanField(default=False)

    class Meta: #TODO - ez elvileg jobb sql szinten, mivel a defaultot tudja kezelni egyszerre. Többinél is recheck
        constraints = [
            models.UniqueConstraint(
                fields=['customer', 'address'],
                name='unique_customer_address'
            ),
            models.UniqueConstraint(
                fields=['customer'],
                condition=Q(is_default=True),
                name='unique_default_billing_address'
            )
        ]
    def __str__(self):
        return f"{self.customer} - {self.address}"

class CustomerPaymentMethod(models.Model):
    customer = models.ForeignKey(Customer,on_delete=models.CASCADE,related_name='payment_methods')

    provider = models.CharField(max_length=50)  # pl. stripe
    token = models.CharField(max_length=255) #TODO Érzékeny adat, Production szinten titkositva tárolandó

    last4 = models.CharField(max_length=4)
    brand = models.CharField(max_length=50)

    is_default = models.BooleanField(default=False)
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['customer'],
                condition=Q(is_default=True),
                name='unique_default_payment_method'
            )
        ]
    def __str__(self):
        return f"{self.customer} - {self.brand} *{self.last4}"

class CustomerDeliveryAddress(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE)
    delivery_address = models.ForeignKey(Address, on_delete=models.SET_NULL, null=True)
    is_default = models.BooleanField(default=False)

    class Meta:
        unique_together = ('customer', 'delivery_address')
        constraints = [
            models.UniqueConstraint(
                fields=['customer'],
                condition=Q(is_default=True),
                name='unique_default_delivery_address'
            )
        ]

### ---------------------------------------------------- ###
### -----------------Order related----------------- ###
### ---------------------------------------------------- ###
class Order(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.SET_NULL, null=True)
    restaurant = models.ForeignKey(Restaurant, on_delete=models.SET_NULL, null=True)

    customer_billing_address = models.ForeignKey(CustomerBillingAddress, related_name="billing_orders",on_delete=models.SET_NULL, null=True, blank=True)
    customer_delivery_address = models.ForeignKey(CustomerDeliveryAddress, related_name="delivery_orders",on_delete=models.SET_NULL, null=True, blank=True)

    restaurant_submit_time = models.DateTimeField(null=True, blank=True)
    min_to_ready = models.PositiveSmallIntegerField(null=True, blank=True)

    class PaymentMode(models.TextChoices):
        CARD = "CARD", "Bank Card"
        CASH = "CASH", "Cash"
    payment_mode = models.CharField(max_length=10,choices=PaymentMode.choices,default=PaymentMode.CARD)
    cash_given = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    change_to_return = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    no_contact_delivery = models.BooleanField(default=False)

    class Currency(models.TextChoices):
        HUF = 'HUF', 'Hungarian Forint'
        EUR = 'EUR', 'Euro'
    food_price = models.DecimalField(max_digits=10, decimal_places=2)
    base_fee = models.DecimalField(max_digits=10, decimal_places=2)
    delivery_fee = models.DecimalField(max_digits=10, decimal_places=2)
    service_fee = models.DecimalField(max_digits=10, decimal_places=2)
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=10, choices=Currency.choices)

    tip_to_courier = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    #TODO food_price, base_fee, delivery_fee, service_fee, total_price — ezek mind snapshotok, tehát a rendelés pillanatában érvényes árat tárolják. Ez helyes és szándékos — ha az étterem később megváltoztatja az árat, a régi rendelés ára ne változzon. Érdemes a dolgozatban megemlíteni.
    class Status(models.TextChoices):
        CREATED = "CREATED", "Created"
        PAID = "PAID", "Paid"
        CANCELLED = "CANCELLED", "Cancelled"

    status = models.CharField(max_length=20, choices=Status.choices, default=Status.CREATED)

    paid_at = models.DateTimeField(null=True, blank=True)
    payment_transaction_id = models.CharField(max_length=255, null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Order #{self.id} - {self.customer} - {self.status}"

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(RestaurantProduct, on_delete=models.SET_NULL, null=True)

    quantity = models.PositiveSmallIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    tax = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    #class Meta:
    #    unique_together = ('order', 'product')
    def __str__(self):
        return f"{self.order} - {self.product} x{self.quantity}"

### ---------------------------------------------------- ###
### -----------------Task related----------------- ###
### ---------------------------------------------------- ### 
class Task(models.Model):
    class TaskType(models.TextChoices):
        PICKUP = "PICKUP", "Pickup"
        DELIVERY = "DELIVERY", "Delivery"

    class Status(models.TextChoices):
        CREATED = "CREATED", "Created"
        ASSIGNED = "ASSIGNED", "Assigned"
        ACCEPTED = "ACCEPTED", "Accepted"
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="tasks")

    task_type = models.CharField(max_length=20, choices=TaskType.choices, default=TaskType.PICKUP)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.CREATED)

    planned_earliest_at = models.DateTimeField(null=True, blank=True)
    planned_latest_at = models.DateTimeField(null=True, blank=True)

    actual_started_at = models.DateTimeField(null=True, blank=True)
    actual_completed_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    
    class Meta:
        unique_together = ('order', 'task_type')    
    def __str__(self):
        return f"Task #{self.id} - {self.task_type} - {self.status}"

class TaskAssignment(models.Model):
    class Status(models.TextChoices):
        CREATED = "CREATED", "Created"
        OFFERED = "OFFERED", "Offered"
        ACCEPTED = "ACCEPTED", "Accepted"
        ACTIVE = "ACTIVE", "Active"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OFFERED)
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="assignments")
    courier = models.ForeignKey(Courier, on_delete=models.SET_NULL, null=True,related_name="task_assignments")
    assigned_at = models.DateTimeField(null=True, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    assignment_fee = models.DecimalField(max_digits=10, decimal_places=2)#lehet delivery/pickup fee,a status döniti el. Igy nem kell 2 küön
    tip = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    bonus = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    matching_snapshot = JSONField(null=True, blank=True)# Döntési snapshot: Miért ezt a futárt választotta az algoritmus?
    route_sequence = models.PositiveIntegerField(null=True, blank=True) # Feladatvégzési sorrend
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    is_active = models.BooleanField(default=False)
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['task'],
                condition=models.Q(is_active=True),
                name='unique_active_assignment_per_task'
            ),
            models.UniqueConstraint(
                fields=['courier', 'route_sequence'],
                condition=models.Q(is_active=True),
                name='unique_active_assignment_root_sequence_per_courier',
            )
        ]
    def __str__(self):
        return f"Assignment #{self.id} - {self.courier} - {self.task}"
    
