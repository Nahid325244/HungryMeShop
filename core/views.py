import re
from functools import wraps
from datetime import timedelta
from django.utils import timezone
from django.db import transaction
from rest_framework import viewsets
from collections import defaultdict
from django.http import JsonResponse
from django.contrib.auth import logout
from django.contrib.auth.models import User
from rest_framework.response import Response
from django.contrib.auth import authenticate, login
from django.views.decorators.csrf import csrf_exempt
from rest_framework.permissions import IsAuthenticated
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.shortcuts import render, get_object_or_404,redirect
from rest_framework.decorators import api_view, permission_classes
from .serializers import CategorySerializer, FoodItemSerializer, CartItemSerializer, ShopSerializer
from .models import SelectedCartItem, Coupon, CouponUsage, CartItemBackup, DailyDeal, ShopApplication
from .models import Category, FoodItem, UserProfile, CartItem, Order, City, Shop, DeliveryManApplication, BillingInfo


def login_required_custom(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return render(request, "error.html", {"error": "You must be logged in to access this page."})
        return view_func(request, *args, **kwargs)
    return wrapper


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer


class FoodItemViewSet(viewsets.ModelViewSet):
    queryset = FoodItem.objects.all()
    serializer_class = FoodItemSerializer


def index_view(request):
    now = timezone.now()
    deals = DailyDeal.objects.filter(start_time__lte=now, end_time__gte=now)
    return render(request, "index.html", {"deals": deals})


def category_view(request):
    return render(request, 'category.html')


@api_view(['POST'])
def signup(request):
    email = request.data.get('email')
    name = request.data.get('name')
    password = request.data.get('password')
    phone = request.data.get('phone', '')
    address = request.data.get('address', '')

    if (re.fullmatch(r'[A-Za-z .]+', name)):
        if not User.objects.filter(username=email).exists():
            print(phone)
            if (re.fullmatch(r'\+8801[5-9][0-9]{8}', phone)):
                if (re.fullmatch(r'[A-Za-z ,]+', address)):
                    pattern = r'^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*#?&])[A-Za-z\d@$!#%*?&]{8,}$'
                    if (re.fullmatch(pattern, password)):

                        user = User.objects.create_user(username=email, email=email, password=password, first_name=name)
                        
                        profile = UserProfile.objects.get(user=user)
                        profile.phone = phone
                        profile.address = address
                        profile.save()
                        
                        return Response({'success': True})
                    
                    else:
                        return Response({'error': 'Password must contains letter, digit and special character.'})
                else:
                    return Response({'error': 'Address Contains Only Letter Space and (,).'})
            else:
                return Response({'error': 'Phone must be in (+8801[5-6]xxxxxxxx) form.'})
        else:
            return Response({'error': 'This email already registered.'})
    else:
        return Response({'error': 'Name Contains Only Letter Space and (.).'})


@api_view(['POST'])
def login_view(request):
    email = request.data.get('email')
    password = request.data.get('password')
    user = authenticate(username=email, password=password)

    if user:
        login(request, user)
        return Response({
            'success': True,
            })
    else:
        return Response({
            'error': 'Invalid credentials',
            'error': 'Invalid credentials ❌'
            })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout_view(request):
    logout(request)
    return Response({'success': True})


@api_view(['GET'])
def get_user_status(request):
    if request.user.is_authenticated:
        try:
            profile = request.user.userprofile
        except UserProfile.DoesNotExist:
            profile = None

        return Response({
            'authenticated': True,
            'name': request.user.first_name or request.user.username,
            'email': request.user.email,
            'phone': profile.phone if profile else "",
            "address": profile.address if profile else ""
        })
    else:
        return Response({'authenticated': False})


def city_shops_view(request):
    city_name = request.GET.get("city")
    city = get_object_or_404(City, name__iexact=city_name)
    shops = Shop.objects.filter(city=city)
    return render(request, 'city_shops.html', {'city': city, 'shops': shops})


def items_view(request):
    shop_id = request.GET.get("shop")
    shop = get_object_or_404(Shop, id=shop_id)
    return render(request, 'product.html', {'shop': shop})


@api_view(['GET'])
def items_by_shop(request):
    shop_id = request.GET.get("shop")
    shop = Shop.objects.filter(id=shop_id).first()
    if shop:
        items = shop.food_items.all()
        serializer = FoodItemSerializer(items, many=True)
        return Response(serializer.data)
    return Response([])


@api_view(['GET'])
def shops_by_city(request):
    city_name = request.GET.get("city")
    city = City.objects.filter(name__iexact=city_name).first()
    if city:
        shops = city.shops.all()
        serializer = ShopSerializer(shops, many=True)
        return Response(serializer.data)
    return Response([])


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def add_to_cart(request):
    food_id = request.data.get('food_id')
    quantity = int(request.data.get('quantity', 1))

    if not food_id or quantity <= 0:
        return Response({'error': 'Invalid data'}, status=400)

    try:
        food_item = FoodItem.objects.get(id=food_id)
    except FoodItem.DoesNotExist:
        return Response({'error': 'Food item not found'}, status=404)

    cart_item, created = CartItem.objects.get_or_create(
        user=request.user,
        food_item=food_item,
        defaults={'quantity': quantity}
    )

    if not created:
        cart_item.quantity += quantity
        cart_item.save()

    shop = getattr(food_item, 'shop', None)
    if shop is None:
        return Response({'error': 'This food item is not linked to any shop.'}, status=400)

    backup, created = CartItemBackup.objects.get_or_create(
        user=request.user,
        food_item=food_item,
        shop=shop,
        is_ordered=False,
        defaults={'quantity': quantity}
    )

    if not created:
        backup.quantity += quantity
        backup.save()

    return Response({'success': True})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_cart(request):
    cart_items = CartItem.objects.filter(user=request.user)
    data = [{
        'food_item': item.food_item.id,
        'food_name': item.food_item.name,
        'food_price': item.food_item.price,
        'food_image': item.food_item.image.url if item.food_item.image else '',
        'quantity': item.quantity
    } for item in cart_items]
    return Response(data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def update_cart_item(request):
    product_id = request.data.get('product_id')
    quantity = int(request.data.get('quantity', 0))

    if not product_id or quantity <= 0:
        return Response({'error': 'Invalid data'}, status=400)

    try:
        cart_item = CartItem.objects.get(user=request.user, food_item_id=product_id)
        cart_item.quantity = quantity
        cart_item.save()
        backup = CartItemBackup.objects.get(user=request.user, food_item_id=product_id, is_ordered=False)
        backup.quantity = quantity
        backup.save()
        return Response({'success': True})
    except CartItem.DoesNotExist:
        return Response({'error': 'Cart item not found'}, status=404)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def delete_cart_item(request):
    food_id = request.data.get('food_id')
    try:
        CartItem.objects.get(user=request.user, food_item_id=food_id).delete()
        CartItemBackup.objects.get(user=request.user, food_item_id=food_id, is_ordered=False).delete()
        return Response({'success': True})
    except CartItem.DoesNotExist:
        return Response({'error': 'Item not found'}, status=404)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def clear_cart(request):
    cart_items = CartItem.objects.filter(user=request.user)
    backup_items = CartItemBackup.objects.filter(user=request.user, is_ordered=False)

    if not cart_items.exists() and not backup_items.exists():
        return Response({'message': 'Your cart is already empty.'}, status=200)

    cart_items.delete()
    backup_items.delete()

    return Response({'success': True, 'message': 'Your cart has been cleared.'}, status=200)


@login_required
def payment_page(request):
    selected_ids = request.session.get('selected_cart_items', [])
    cart_items = CartItemBackup.objects.filter(user=request.user, food_item__id__in=selected_ids)

    total = sum(item.quantity * item.food_item.price for item in cart_items)
    
    request.session.pop('selected_cart_items', None)

    return render(request, 'payment.html', {
        'cart_items': cart_items,
        'total': total
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_selected_cart_items(request):
    selected_items = SelectedCartItem.objects.filter(user=request.user)
    cart_items = CartItemBackup.objects.filter(
        user=request.user,
        food_item__in=[item.food_item for item in selected_items],
        is_ordered=False
    )

    data = [{
        'food_name': item.food_item.name,
        'food_price': str(item.food_item.price),
        'food_image': item.food_item.image.url if item.food_item.image else '',
        'quantity': item.quantity
    } for item in cart_items]

    return Response(data)


@api_view(['GET'])
def items_by_category(request):
    category_name = request.GET.get('category')

    if not category_name:
        return Response([], status=400)

    items = FoodItem.objects.filter(category__name=category_name)
    serializer = FoodItemSerializer(items, many=True)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_cart_items(request):
    cart_items = CartItemBackup.objects.filter(user=request.user, is_ordered=False)
    serializer = CartItemSerializer(cart_items, many=True)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def item_shop_check(request):
    user = request.user

    selected_items = SelectedCartItem.objects.filter(user=user)
    selected_ids = [item.food_item.id for item in selected_items]

    backups = CartItemBackup.objects.filter(
        user=user, food_item_id__in=selected_ids, is_ordered=False
    )

    if not backups.exists():
        return Response({'message': 'Cart is empty'}, status=200)
    
    cart_shops = set(item.food_item.shop for item in backups)
    if len(cart_shops) > 1:
        return Response({
            'message': 'You can only order from one shop at a time.'
        }, status=200)
    
    return Response({'success': 'All items are from the same city'}, status=200)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def place_order(request):
    user = request.user

    name = request.data.get("name")
    phone = request.data.get("phone")
    address = request.data.get("address")
    payment_method = request.data.get("paymentMethod")

    selected_items = SelectedCartItem.objects.filter(user=user)
    selected_ids = [item.food_item.id for item in selected_items]

    backups = CartItemBackup.objects.filter(
        user=user, food_item_id__in=selected_ids, is_ordered=False
    )

    if not backups.exists():
        return Response({'message': 'Cart is empty'}, status=200)

    cart_shops = set(item.food_item.shop for item in backups)
    if len(cart_shops) > 1:
        return Response({
            'message': 'You can only order from one shop at a time.'
        }, status=200)
    
    shop = backups.first().food_item.shop
    delivery_city = shop.city

    total_price = sum(item.quantity * item.food_item.price for item in backups)

    coupon_code = request.data.get("coupon")
    coupon = None
    discount = 0
    if coupon_code:
        try:
            coupon = Coupon.objects.get(code__iexact=coupon_code)
            if coupon.is_valid():
                if total_price >= coupon.min_purchase:
                    discount = coupon.discount_amount
                    CouponUsage.objects.create(coupon=coupon, user=request.user)
                    coupon.used_count += 1
                    coupon.save()
            else:
                return Response({'message': 'Invalid or expired coupon'}, status=200)
        except Coupon.DoesNotExist:
            return Response({'message': 'Coupon not found'}, status=200)

    final_price = max(total_price - discount, 0)

    with transaction.atomic():
        order = Order.objects.create(
        user=request.user,
        shop=shop,
        total_price=total_price,
        discount=discount,
        final_price=final_price,
        delivery_city=delivery_city
    )

        for item in backups:
            item.is_ordered = True
            item.order = order
            item.delivery_city = delivery_city
            item.save()

            CartItem.objects.filter(user=request.user, food_item=item.food_item).delete()

        SelectedCartItem.objects.filter(user=request.user).delete()

        order.save()
        BillingInfo.objects.create(
                order=order,
                name=name,
                phone=phone,
                address=address,
                payment_method=payment_method,
            )

    return Response({
        'success': 'Order placed successfully',
        'order_id': order.id,
        'total': total_price,
        'discount': discount,
        'final_total': final_price
    }, status=200)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
@login_required
def order_history_view(request):
    orders = Order.objects.filter(user=request.user, is_canceled=False).order_by('-ordered_at')
    return render(request, 'order_history.html', {'orders': orders})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
@login_required
def cart_item_view(request):
    return render(request, 'cart.html')


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def save_selected_items(request):
    selected = request.data.get('selected', [])

    SelectedCartItem.objects.filter(user=request.user).delete()

    for food_id in selected:
        food_item = FoodItem.objects.filter(id=food_id).first()
        if food_item:
            SelectedCartItem.objects.create(user=request.user, food_item=food_item)

    return Response({'success': True})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def shop_orders_view(request):
    shop = get_object_or_404(Shop, owner=request.user)

    if request.user != shop.owner:
        return render(request, '403.html', status=403)

    ordered_items = CartItemBackup.objects.filter(
        shop=shop,
        is_ordered=True
    ).select_related('order', 'user', 'food_item', 'rider').order_by('-order__ordered_at')

    orders_dict = defaultdict(list)
    for item in ordered_items:
        orders_dict[item.order].append(item)

    return render(request, 'shop_orders.html', {
        'shop': shop,
        'orders_dict': dict(orders_dict),
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def mark_order_done(request, order_id):
    try:
        order_items = CartItemBackup.objects.filter(order_id=order_id, shop__owner=request.user)
        if not order_items.exists():
            return Response({'error': 'Order not found or permission denied.'}, status=404)
        order_items.update(is_handovered=True)
        return Response({'success': 'Order marked as done.'})
    except Exception as e:
        return Response({'error': str(e)}, status=400)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def user_type(request):
    is_shop_owner = Shop.objects.filter(owner=request.user).exists()
    return Response({"is_shop_owner": is_shop_owner})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def shop_info(request):
    try:
        shop = Shop.objects.get(owner=request.user)
        return Response({'shop_id': shop.id})
    except Shop.DoesNotExist:
        return Response({'shop_id': None})
    

@login_required
def shop_items_page(request):
    try:
        shop = Shop.objects.get(owner=request.user)
    except Shop.DoesNotExist:
        return render(request, "error.html", {"error": "You don’t own a shop."})

    items = shop.food_items.all()
    categories = Category.objects.all()
    return render(request, "shop_menu.html", {"shop": shop, "food_items": items, "categories": categories})


@login_required
def add_new_item_page(request):
    try:
        shop = Shop.objects.get(owner=request.user)
    except Shop.DoesNotExist:
        return render(request, "error.html", {"error": "You don’t own a shop."})

    success = False

    if request.method == "POST":
        name = request.POST.get("name")
        price = request.POST.get("price")
        description = request.POST.get("description", "")
        category_id = request.POST.get("category")
        image = request.FILES.get("image")

        if not name or not price:
            return render(request, "add_new_item.html", {
                "shop": shop,
                "categories": Category.objects.all(),
                "error": "Name and Price are required."
            })

        category = Category.objects.get(id=category_id) if category_id else None

        FoodItem.objects.create(
            category=category,
            shop=shop,
            name=name,
            price=price,
            description=description,
            image=image,
        )

        success = True

    categories = Category.objects.all()
    return render(request, "add_new_item.html", {
        "shop": shop,
        "categories": categories,
        "success": success
    })


def get_item_info(request, item_id):
    try:
        item = FoodItem.objects.get(id=item_id, shop=Shop.objects.get(owner=request.user))
        return JsonResponse({
            "id": item.id,
            "name": item.name,
            "price": float(item.price),
            "description": item.description,
            "category_id": item.category.id if item.category else None,
            "image_url": item.image.url if item.image else None,
        })
    except FoodItem.DoesNotExist:
        return JsonResponse({"error": "Item not found"}, status=404)


@login_required
@csrf_exempt
def update_item_info(request):
    if request.method == "POST":
        food_id = request.POST.get("food_id")
        try:
            item = FoodItem.objects.get(id=food_id, shop=Shop.objects.get(owner=request.user))
        except FoodItem.DoesNotExist:
            return JsonResponse({"error": "Food item not found"}, status=404)

        item.name = request.POST.get("name", item.name)
        item.price = request.POST.get("price", item.price)
        item.description = request.POST.get("description", item.description)
        category_id = request.POST.get("category")
        if category_id:
            item.category = Category.objects.get(id=category_id)
        if request.FILES.get("image"):
            item.image = request.FILES.get("image")
        item.save()
        return JsonResponse({"success": True})


@login_required
@csrf_exempt
def delete_item_info(request, item_id):
    if request.method == "POST":
        try:
            item = FoodItem.objects.get(id=item_id, shop=Shop.objects.get(owner=request.user))
            item.delete()
            return JsonResponse({"success": True})
        except FoodItem.DoesNotExist:
            return JsonResponse({"error": "Food item not found"}, status=404)
        

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def create_daily_deal(request):
    try:
        shop = Shop.objects.get(owner=request.user)
    except Shop.DoesNotExist:
        return Response({"error": "Only shop owners can create deals"}, status=403)


    item_id = request.data.get("item_id")
    discount = int(request.data.get("discount_percentage", 10))
    duration_hours = int(request.data.get("duration_hours", 24))

    try:
        item = FoodItem.objects.get(id=item_id, shop=Shop.objects.get(owner=request.user))
    except FoodItem.DoesNotExist:
        return Response({"error": "Food item not found or not yours"}, status=404)

    deal = DailyDeal.objects.create(
        shop=Shop.objects.get(owner=request.user),
        food_item=item,
        discount_percentage=discount,
        start_time=timezone.now(),
        end_time=timezone.now() + timezone.timedelta(hours=duration_hours),
    )

    return Response({"success": True, "deal_id": deal.id})


@login_required
def all_items_list(request):
    return render(request, "all_items_list.html")


@login_required
def get_all_items(request):
    items = FoodItem.objects.all()
    data = []

    for item in items:
        data.append({
            "id": item.id,
            "name": item.name,
            "description": item.description,
            "price": float(item.price),
            "cities": [item.shop.city.name] if item.shop.city else [],
            "image": request.build_absolute_uri(item.image.url) if item.image else None,
        })

    return JsonResponse(data, safe=False)


@login_required
def validate_coupon(request):
    code = request.GET.get("code", "").strip()
    user = request.user

    try:
        coupon = Coupon.objects.get(code__iexact=code)
        if not coupon.is_valid():
            return JsonResponse({"valid": False, "message": "This Coupon is expired!"})

        usage_count = CouponUsage.objects.filter(coupon=coupon, user=user).count()
        if usage_count >= coupon.usage_limit_per_user:
            return JsonResponse({"valid": False, "message": "You’ve reached you limit for this coupon."})
        
        from django.db.models import F, Sum
        cart_total = (
            CartItem.objects.filter(
                user=user,
                food_item__in=SelectedCartItem.objects.filter(user=user).values("food_item")
            )
            .aggregate(total=Sum(F("quantity") * F("food_item__price")))["total"] or 0
        )

        if cart_total < coupon.min_purchase:
            return JsonResponse({
                "valid": False,
                "message": f"Minimum purchase of ৳{coupon.min_purchase} required to use this coupon."
            })

        return JsonResponse({
            "valid": True,
            "discount": float(coupon.discount_amount),
            "message": f"Coupon applied! ৳{coupon.discount_amount} off."
        })

    except Coupon.DoesNotExist:
        return JsonResponse({"valid": False, "message": "Invalid coupon code."})


@login_required_custom
def apply_for_shop_page(request):
    cities = City.objects.all()
    return render(request, "apply_for_shop.html", {"cities": cities})


@login_required
def apply_for_shop(request):
    if request.method == "POST":
        shop_app, created = ShopApplication.objects.get_or_create(
            user=request.user,
            defaults={
                "shop_name": request.POST.get("shop_name"),
                "owner_name": request.POST.get("owner_name"),
                "email": request.POST.get("email"),
                "phone": request.POST.get("phone"),
                "city": City.objects.get(id=request.POST.get("business_city")),
                "business_category": request.POST.get("business_category"),
                "address": request.POST.get("address"),
                "description": request.POST.get("description"),
                "shop_image": request.FILES.get("business_document"),
                "license_document": request.FILES.get("license_document"),
            }
        )

        message = "Your shop application has been submitted successfully!" if created else "You have already submitted an application."
        
        summary = {
            "shop_name": shop_app.shop_name,
            "owner_name": shop_app.owner_name,
            "email": shop_app.email,
            "phone": shop_app.phone,
            "city": shop_app.city.name,
            "business_category": shop_app.business_category,
            "address": shop_app.address,
            "shop_image": shop_app.shop_image.url if shop_app.shop_image else None,
            "description": shop_app.description,
            "status": shop_app.status,
        }

        return JsonResponse({
            "success": True,
            "message": message,
            "summary": summary
        })

    return JsonResponse({"error": "Invalid request"}, status=400)


@login_required
def get_user_application(request):
    if request.user.is_authenticated:
        try:
            app = ShopApplication.objects.get(user=request.user)
            summary = {
                "shop_name": app.shop_name,
                "owner_name": app.owner_name,
                "email": app.email,
                "phone": app.phone,
                "business_category": app.business_category,
                "address": app.address,
                "description": app.description,
                "status": app.status,
            }
            return JsonResponse({"exists": True, "summary": summary})
        except ShopApplication.DoesNotExist:
            return JsonResponse({"exists": False})
    return JsonResponse({"exists": False})


@login_required_custom
def rider_application_page(request):
    cities = City.objects.all()
    return render(request, "apply_for_rider.html", {"cities": cities})


@csrf_exempt
@login_required
@require_http_methods(["POST"])
def apply_for_rider(request):
    if DeliveryManApplication.objects.filter(user=request.user).exists():
        return JsonResponse({"success": False, "error": "You have already applied."})

    selected_city_ids = request.POST.getlist("cities")  
    cities = City.objects.filter(id__in=selected_city_ids)

    full_name = request.POST.get("full_name")
    email = request.POST.get("email")
    phone = request.POST.get("phone")
    address = request.POST.get("address")
    nid_number = request.POST.get("nid_number")
    vehicle_type = request.POST.get("vehicle_type")
    experience_years = request.POST.get("experience_years", 0)

    driving_license = request.FILES.get("driving_license")
    photo = request.FILES.get("photo")

    application = DeliveryManApplication.objects.create(
        user=request.user,
        full_name=full_name,
        email=email,
        phone=phone,
        address=address,
        nid_number=nid_number,
        vehicle_type=vehicle_type,
        experience_years=experience_years,
        driving_license=driving_license,
        photo=photo,
    )

    application.cities.set(cities)

    return JsonResponse({"success": True, "message": "Application submitted successfully!"})



@login_required
def rider_application_status(request):
    try:
        app = DeliveryManApplication.objects.get(user=request.user)
        return JsonResponse({
            "applied": True,
            "status": app.status,
            "full_name": app.full_name,
            "phone": app.phone,
            "nid_number": app.nid_number,
            "vehicle_type": app.vehicle_type,
            "experience_years": app.experience_years,
            "email": app.email,
            "address": app.address,
            "applied_at": app.applied_at,
            "photo_url": app.photo.url if app.photo else None,
            "license_url": app.driving_license.url if app.driving_license else None,
        })
    except DeliveryManApplication.DoesNotExist:
        return JsonResponse({"applied": False})


@login_required
def rider_validation_info(request):
    try:
        rider = DeliveryManApplication.objects.get(user=request.user)
        return JsonResponse({
            "rider_id": rider.id,
            "status": rider.status,
            "vehicle_type": rider.vehicle_type,
        })
    except DeliveryManApplication.DoesNotExist:
        return JsonResponse({
            "rider_id": None,
            "status": None
        })


@login_required
def rider_order_dashboard(request):
    try:
        app = DeliveryManApplication.objects.get(user=request.user)
        if app.status != 'approved':
            return render(request, "rider_dashboard.html", {"approved": False})

        city_ids = app.cities.values_list('id', flat=True)

        orders = (
            Order.objects.filter(
                delivery_city_id__in=city_ids,
                status__in=['pending', 'picked'],
                is_canceled=False
            )
            .select_related("rider", "delivery_city")
            .prefetch_related(
                "items__shop",
                "items__food_item"
            )
            .order_by('-ordered_at')
        )

        return render(request, "rider_dashboard.html", {
            "approved": True,
            "orders": orders,
            "cities": app.cities.all()
        })

    except DeliveryManApplication.DoesNotExist:
        return redirect("deliveryman-apply-page")


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def pick_order(request, order_id):
    try:
        order = Order.objects.get(id=order_id, status="pending")
    except Order.DoesNotExist:
        return Response({"error": "Order not found or already picked"}, status=404)

    rider_app = DeliveryManApplication.objects.filter(user=request.user, status="approved").first()
    if not rider_app:
        return Response({"error": "You are not an approved rider"}, status=403)
    
    items = CartItemBackup.objects.filter(order=order, status="pending")
    updated = items.update(rider=request.user, status="picked")

    order.rider = request.user
    order.status = "picked"
    order.save()

    return Response({"success": True, "message": f"Order {order_id} assigned to you!"})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def mark_order_delivered(request, order_id):
    order = get_object_or_404(Order, id=order_id)

    if order.rider != request.user:
        return Response({"error": "You are not assigned to this order."}, status=403)

    if order.status == "done":
        return Response({"error": "Order is already delivered."}, status=400)

    order.status = "done"
    order.save()

    return Response({"success": True, "message": f"Order #{order.id} marked as delivered."})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def unpick_order(request, order_id):
    try:
        order = Order.objects.get(id=order_id, status="picked")
    except Order.DoesNotExist:
        return Response({"error": "Order not found or already picked"}, status=404)

    rider_app = DeliveryManApplication.objects.filter(user=request.user, status="approved").first()
    if not rider_app:
        return Response({"error": "You are not an approved rider"}, status=403)
    
    items = CartItemBackup.objects.filter(order=order, status="picked")
    updated = items.update(rider=None, status="pending", is_handovered=False)

    order.rider = None
    order.status = "pending"
    order.save()

    return Response({"success": True, "message": f"Order {order_id} Unpicked by you!"})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def cancel_order(request, order_id):
    try:
        order = Order.objects.get(id=order_id, user=request.user)
    except Order.DoesNotExist:
        return Response({'error': 'Order not found'}, status=404)

    now = timezone.now()
    cancel_window = order.ordered_at + timedelta(minutes=15)
    if now > cancel_window:
        return Response({'error': 'Cancellation window expired'}, status=400)

    if order.status == 'done':
        return Response({'error': 'Order already delivered'}, status=400)

    CartItemBackup.objects.filter(order=order).update(is_ordered=False, order=None)
    order.is_canceled = True
    order.save()

    return Response({'success': 'Order cancelled successfully'})


@login_required
def user_profile_edit(request):
    return render(request, "edit_profile.html")


@login_required
def shop_profile_edit(request):
    return render(request, "edit_shop_info.html")


@login_required
def rider_profile_edit(request):
    return render(request, "edit_rider_info.html")
