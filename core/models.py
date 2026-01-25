from decimal import Decimal
from django.db import models
from datetime import timedelta
from django.utils import timezone
from django.dispatch import receiver
from django.contrib.auth.models import User
from django.db.models.signals import post_save


class Category(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name


class City(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name


class ShopApplication(models.Model):
    STATUS_CHOICES = (
        ("pending", "Pending"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    shop_name = models.CharField(max_length=255)
    owner_name = models.CharField(max_length=255)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    city = models.ForeignKey(City, on_delete=models.CASCADE, related_name='shops_applications')
    address = models.TextField()
    shop_image = models.ImageField(upload_to='shop_images/')
    business_category = models.CharField(max_length=50)
    description = models.TextField(blank=True, null=True)
    license_document = models.FileField(upload_to="shop_docs/", blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    applied_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.shop_name} ({self.status})"

@receiver(post_save, sender=ShopApplication)
def create_shop_when_approved(sender, instance, **kwargs):
    if instance.status == "approved":
        shop_exists = Shop.objects.filter(owner=instance.user).exists()
        if not shop_exists:
            Shop.objects.create(
                name=instance.shop_name,
                category=instance.business_category,
                image=instance.shop_image,
                city=instance.city,
                business_address=instance.address,
                owner=instance.user
            )

class Shop(models.Model):
    name = models.CharField(max_length=100)
    category = models.CharField(max_length=100)
    image = models.ImageField(upload_to='shop_images/')
    city = models.ForeignKey(City, on_delete=models.CASCADE, related_name='shops')
    business_address = models.TextField()
    owner = models.ForeignKey(User, on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.name} ({self.city.name})"
    

class FoodItem(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    shop = models.ForeignKey(Shop, on_delete=models.CASCADE, related_name='food_items')
    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=6, decimal_places=2)
    image = models.ImageField(upload_to='food_images/')
    description = models.TextField(blank=True)

    def __str__(self):
        return f"{self.name} - {self.shop.name}"


class Order(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('picked', 'Picked'),
        ('done', 'Done'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    shop = models.ForeignKey(Shop, on_delete=models.CASCADE, related_name="orders")
    ordered_at = models.DateTimeField(auto_now_add=True)
    is_canceled = models.BooleanField(default=False)

    total_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    discount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    final_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    delivery_city = models.ForeignKey(City, on_delete=models.SET_NULL, null=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    rider = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="assigned_orders")

    def __str__(self):
        return f"Order #{self.id} by {self.user.username} ({self.user.first_name}) | Total = {self.total_price} | Discount = {self.discount} | NetPrice = {self.final_price} |"


class CartItem(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    food_item = models.ForeignKey(FoodItem, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    is_ordered = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.quantity} x {self.food_item.name} by {self.user.username}"


class CartItemBackup(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('picked', 'Picked'),
        ('delivered', 'Delivered'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    
    quantity = models.PositiveIntegerField()
    is_handovered = models.BooleanField(default=False)
    is_ordered = models.BooleanField(default=False)
    added_at = models.DateTimeField(auto_now_add=True)
    shop = models.ForeignKey(Shop, on_delete=models.CASCADE)
    food_item = models.ForeignKey(FoodItem, on_delete=models.CASCADE)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    delivery_city = models.ForeignKey(City, on_delete=models.SET_NULL, null=True, blank=True)
    order = models.ForeignKey(Order, on_delete=models.SET_NULL, null=True, blank=True, related_name="items")
    rider = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="rider_cart_items")


    def __str__(self):
        return f"{self.quantity} x {self.food_item.name} by {self.user.username}"
    
    class Meta:
        get_latest_by = 'added_at'


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    phone = models.CharField(max_length=20)
    address = models.TextField()

    def __str__(self):
        return self.user.username
    

class SelectedCartItem(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    food_item = models.ForeignKey(FoodItem, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'food_item')


def default_end_time():
    return timezone.now() + timedelta(days=1)
class DailyDeal(models.Model):
    shop = models.ForeignKey(Shop, on_delete=models.CASCADE, related_name="daily_deals")
    food_item = models.ForeignKey(FoodItem, on_delete=models.CASCADE, related_name="deals")
    discount_percentage = models.PositiveIntegerField(default=10)
    start_time = models.DateTimeField(default=timezone.now)
    end_time = models.DateTimeField(default=default_end_time)

    def is_active(self):
        now = timezone.now()
        return self.start_time <= now <= self.end_time


    @property
    def discounted_price(self):
        discount_factor = Decimal(self.discount_percentage) / Decimal(100)
        discounted = self.food_item.price * (Decimal(1) - discount_factor)
        return int(discounted)


    def __str__(self):
        return f"{self.food_item.name} - {self.discount_percentage}% off"
    

class Coupon(models.Model):
    code = models.CharField(max_length=50, unique=True)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    min_purchase = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    is_active = models.BooleanField(default=True)
    valid_from = models.DateTimeField(default=timezone.now)
    valid_to = models.DateTimeField(null=True, blank=True)
    usage_limit_per_user = models.PositiveIntegerField(default=1)
    max_uses = models.PositiveIntegerField(null=True, blank=True)
    used_count = models.PositiveIntegerField(default=0)

    def is_valid(self):
        now = timezone.now()
        return (
            self.is_active
            and self.valid_from <= now
            and (self.valid_to is None or now <= self.valid_to)
            and (self.max_uses is None or self.used_count < self.max_uses)
        )

    def save(self, *args, **kwargs):
        if self.max_uses is not None and self.used_count >= self.max_uses:
            self.is_active = False
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.code} - {self.discount_amount} Tk"


class CouponUsage(models.Model):
    coupon = models.ForeignKey(Coupon, on_delete=models.CASCADE, related_name="usages")
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    used_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user} used {self.coupon.code}"


class DeliveryManApplication(models.Model):
    STATUS_CHOICES = (
        ("pending", "Pending"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
    )

    user = models.OneToOneField(User, on_delete=models.CASCADE)
    full_name = models.CharField(max_length=255)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    address = models.TextField()
    nid_number = models.CharField(max_length=50, unique=True)
    driving_license = models.FileField(upload_to="delivery_docs/", blank=True, null=True)
    vehicle_type = models.CharField(max_length=50)
    experience_years = models.PositiveIntegerField(default=0)
    cities = models.ManyToManyField(City, related_name="deliverymen")
    photo = models.ImageField(upload_to="delivery_photos/")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    applied_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.full_name} ({self.status})"


class BillingInfo(models.Model):
    PAYMENT_CHOICES = [
        ("Cash on Delivery", "Cash on Delivery"),
        ("Credit/Debit Card", "Credit/Debit Card"),
        ("Bkash", "Bkash"),
        ("Nagad", "Nagad"),
    ]

    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="billing_info")
    name = models.CharField(max_length=255)
    phone = models.CharField(max_length=15)
    address = models.TextField()
    payment_method = models.CharField(max_length=50, choices=PAYMENT_CHOICES)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Billing Info for Order #{self.order.id}"
