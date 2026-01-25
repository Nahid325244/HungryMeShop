from rest_framework import serializers
from .models import Category, FoodItem, CartItem, Shop, CartItemBackup

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = '__all__'

class FoodItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = FoodItem
        fields = '__all__'

class CartItemSerializer(serializers.ModelSerializer):
    food_name = serializers.CharField(source='food_item.name')
    food_price = serializers.DecimalField(source='food_item.price', max_digits=6, decimal_places=2)
    food_image = serializers.ImageField(source='food_item.image')
    shop_name = serializers.CharField(source="shop.name", read_only=True)
    shop_city = serializers.CharField(source="shop.city", read_only=True)

    class Meta:
        model = CartItemBackup
        fields = ['id', 'food_name', 'food_price', 'food_image', 'quantity', 'food_item', 'is_ordered', 'shop_name', 'shop_city']

class FoodItemSerializer(serializers.ModelSerializer):
    cities = serializers.SerializerMethodField()

    class Meta:
        model = FoodItem
        fields = ['id', 'name', 'price', 'image', 'description', 'cities']

    def get_cities(self, obj):
        return [obj.shop.city.name]

class ShopSerializer(serializers.ModelSerializer):
    image = serializers.ImageField(source='image.url')

    class Meta:
        model = Shop
        fields = ['id', 'name', 'category', 'image', 'city']