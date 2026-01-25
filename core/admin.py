from django.urls import reverse
from django.utils.html import format_html
from django.contrib import admin, messages
from .models import Coupon, CouponUsage, ShopApplication, DeliveryManApplication, BillingInfo
from .models import CartItem, FoodItem, Category, CartItemBackup, UserProfile, Order, City, Shop, SelectedCartItem, DailyDeal

admin.site.register(Category)
admin.site.register(Order)
admin.site.register(City)


@admin.register(Shop)
class ShopAdmin(admin.ModelAdmin):
    list_display = ('name', 'business_type', 'owner_name', 'owner', 'city')
    list_filter = ('city', 'category')
    search_fields = ('name', 'city__name', 'owner__first_name', 'owner__username')

    def owner_name(self, obj):
        return obj.owner.first_name
    owner_name.short_description = 'Owner Name'

    def business_type(self, obj):
        return obj.category
    business_type.short_description = 'Business Type'
    business_type.admin_order_field = 'category'


@admin.register(FoodItem)
class FoodItemAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'shop', 'price')
    list_filter = ('category', 'shop__city', 'shop')
    search_fields = ('name', 'shop__name', 'shop__city__name')


@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = ('user', 'food_item', 'quantity', 'is_ordered')
    list_filter = ('user',)
    search_fields = ('food_item__name', 'user__username')


@admin.register(CartItemBackup)
class CartItemBackupAdmin(admin.ModelAdmin):
    list_display = ('user', 'food_item', 'quantity', 'is_ordered', 'added_at')
    list_filter = ('user', 'food_item')
    search_fields = ('food_item__name', 'user__username')
    ordering = ('-added_at',)


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'get_username', 'phone', 'address')
    list_filter = ('address',)
    search_fields = ('user__username', 'phone', 'address')

    def get_username(self, obj):
        return obj.user.first_name
    get_username.short_description = 'name'


@admin.register(SelectedCartItem)
class SelectedCartItemAdmin(admin.ModelAdmin):
    list_display = ('user', 'food_item')
    list_filter = ('user',)
    search_fields = ('food_item__name', 'user__username')


@admin.register(DailyDeal)
class DailyDealAdmin(admin.ModelAdmin):
    list_display = ("food_item", "shop", "discount_percentage", "start_time", "end_time", "is_active")
    list_filter = ("shop", "start_time", "end_time")
    search_fields = ("food_item__name", "shop__name")


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ("code", "discount_amount", "min_purchase", "status", "valid_from", "valid_to", "usage_limit_per_user", "max_uses", "used_count")
    search_fields = ("code",)
    list_filter = ("is_active", "valid_from", "valid_to")

    def status(self, obj):
        if not obj.is_active:
            return "❌ Disabled"
        return "✅ Active"
    
    status.short_description = "Coupon Status"


@admin.register(CouponUsage)
class CouponUsageAdmin(admin.ModelAdmin):
    list_display = ("coupon", "user", "used_at")
    search_fields = ("coupon__code", "user__username")


@admin.register(DeliveryManApplication)
class DeliveryManApplicationAdmin(admin.ModelAdmin):
    list_display = ("full_name", "phone", "vehicle_type", "experience_years", "status", "applied_at")
    list_filter = ("status", "vehicle_type", "applied_at")
    search_fields = ("full_name", "phone", "nid_number")

    actions = ["approve_applications", "reject_applications"]

    def approve_applications(self, request, queryset):
        queryset.update(status="approved")
    approve_applications.short_description = "✅ Approve selected applications"

    def reject_applications(self, request, queryset):
        queryset.update(status="rejected")
    reject_applications.short_description = "❌ Reject selected applications"


@admin.register(BillingInfo)
class BillingInfoAdmin(admin.ModelAdmin):
    list_display = ("order", "name", "phone", "address", "payment_method", "created_at")
    search_fields = ("name", "phone", "address", "order__id")
    list_filter = ("payment_method", "created_at")


@admin.register(ShopApplication)
class ShopApplicationAdmin(admin.ModelAdmin):
    list_display = ("shop_name", "owner_name", "city", "status", "applied_at", "view_shop_link")
    actions = ["approve_applications", "reject_applications"]

    def view_shop_link(self, obj):
        shop = Shop.objects.filter(owner=obj.user).first()
        if shop:
            url = reverse("admin:core_shop_change", args=[shop.id])
            return format_html('<a href="{}">View Shop</a>', url)
        return "—"
    view_shop_link.short_description = "Shop Profile"

    def approve_applications(self, request, queryset):
        approved_count = 0
        for app in queryset:
            app.status = "approved"
            app.save()
            self._approve_and_create_shop(app)
            approved_count += 1
        self.message_user(request, f"{approved_count} application(s) approved and shop(s) created.", messages.SUCCESS)
    approve_applications.short_description = "Approve selected applications and create shops"

    def reject_applications(self, request, queryset):
        rejected_count = 0
        for app in queryset:
            app.status = "rejected"
            app.save()
            Shop.objects.filter(owner=app.user, name=app.shop_name).delete()
            rejected_count += 1
        self.message_user(request, f"{rejected_count} application(s) rejected and related shop(s) removed.", messages.WARNING)
    reject_applications.short_description = "Reject selected applications and remove shops"

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if obj.status == "approved":
            self._approve_and_create_shop(obj)
        elif obj.status == "rejected":
            Shop.objects.filter(owner=obj.user, name=obj.shop_name).delete()

    def _approve_and_create_shop(self, app):
        if app.status == "approved":
            Shop.objects.get_or_create(
                owner=app.user,
                name=app.shop_name,
                defaults={
                    "category": app.business_category,
                    "image": app.shop_image,
                    "city": app.city,
                    "business_address": app.address,
                },
            )
