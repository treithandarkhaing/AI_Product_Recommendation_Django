from rest_framework import serializers
from .models import SmartShopProduct


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = SmartShopProduct
        fields = ['id', 'name', 'category', 'price']