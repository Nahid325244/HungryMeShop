from core import views
from django.contrib import admin
from django.conf import settings
from rest_framework import routers
from django.urls import path, include
from django.shortcuts import redirect
from django.conf.urls.static import static
from core.views import items_by_category, city_shops_view, shops_by_city
from core.views import payment_page, get_selected_cart_items, place_order
from core.views import signup, login_view, logout_view, get_user_status, user_type, shop_info
from core.views import add_to_cart, update_cart_item, shop_orders_view, mark_order_done
from core.views import items_by_shop, delete_cart_item, clear_cart, save_selected_items
from core.views import (
    index_view, category_view,
    items_view, CategoryViewSet, FoodItemViewSet
)

router = routers.DefaultRouter()
router.register(r'categories', CategoryViewSet)
router.register(r'fooditems', FoodItemViewSet)


urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include(router.urls)),

    path('', index_view, name='index'),

    path('api/signup/', signup, name='signup'),
    path('api/login/', login_view, name='login'),
    path('api/logout/', logout_view, name='logout'),

    path('api/clear-cart/', clear_cart),
    path('items/', items_view, name='items'),
    path('api/user-status/', get_user_status),
    path('shops/', city_shops_view, name='shops'),
    path('payment/', payment_page, name='payment'),
    path('api/delete-cart-item/', delete_cart_item),
    path('category/', category_view, name='category'),
    path('api/user-type/', user_type, name='user_type'),
    path('api/shop-info/', shop_info, name='shop_info'),
    path('api/save-selected-items/', save_selected_items),
    path('my-cart/', views.cart_item_view, name='cart_item'),
    path('api/add-to-cart/', add_to_cart, name='add-to-cart'),
    path('api/place-order/', place_order, name='place_order'),
    path('api/get-cart/', views.get_cart_items, name='get-cart'),
    path('api/items-by-shop/', items_by_shop, name='items-by-shop'),
    path('my-shop-orders/', shop_orders_view, name='shop_orders'),
    path('api/update-cart/', update_cart_item, name='update-cart'),
    path('api/shops-by-city/', shops_by_city, name='shops-by-city'),
    path('api/items-by-category/', items_by_category, name='items_by_category'),
    path('my-order-history/', views.order_history_view, name='order_history'),
    path('api/item_shop_check/', views.item_shop_check, name='item_shop_check'),
    path('order/<int:order_id>/mark_done/', mark_order_done, name='mark_order_done'),
    path('api/get-selected-cart/', get_selected_cart_items, name='get-selected-cart'),

    path('my-menu/', views.shop_items_page, name='my-menu'),
    path("add-new-item/", views.add_new_item_page, name="add-new-item"),
    path("api/create-deal/", views.create_daily_deal, name="create-deal"),
    path("api/item_info/update/", views.update_item_info, name="update-item-info"),
    path("api/item_info/<int:item_id>/", views.get_item_info, name="get-item-info"),
    path("api/item_info/delete/<int:item_id>/", views.delete_item_info, name="delete_item_info"),

    path("all-items-list/", views.all_items_list, name="all-items-list"),
    path("api/all-items/", views.get_all_items, name="all_items"),
    path("api/validate-coupon/", views.validate_coupon, name="validate_coupon"),

    path("apply-for-shop/", views.apply_for_shop_page, name="apply_for_shop"),
    path("apply-for-shop/submit/", views.apply_for_shop, name="apply_for_shop_submit"),
    path("api/get-user-application/", views.get_user_application, name="get-user-application"),
    
    path("api/apply_for_rider/", views.apply_for_rider, name="apply_for_rider"),
    path("api/rider-info/", views.rider_validation_info, name="rider_validation_info"),
    path('available-orders/', views.rider_order_dashboard, name='rider_order_dashboard'),
    path("apply-for-rider/", views.rider_application_page, name="rider_application_page"),
    path("api/rider_application_status/", views.rider_application_status, name="rider_application_status"),

    path("api/pick-order/<int:order_id>/", views.pick_order, name="pick-order"),
    path('api/rider/cancel-pick/<int:order_id>/', views.unpick_order, name='rider_cancel_pick'),
    path("api/order/<int:order_id>/mark-delivered/", views.mark_order_delivered, name="mark-order-delivered"),
    
    path('api/cancel-order/<int:order_id>/', views.cancel_order, name='cancel-order'),

    path('profile/edit/', views.user_profile_edit, name='user_profile_edit'),
    path('shop-profile/edit/', views.shop_profile_edit, name='shop_profile_edit'),
    path('rider-profile/edit/', views.rider_profile_edit, name='rider_profile_edit'),

] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)