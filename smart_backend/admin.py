from django.contrib import admin
from .models import SmartShopProduct, SmartShopPurchaseOrder

# Register your models here.
admin.site.register(SmartShopProduct)
admin.site.register(SmartShopPurchaseOrder)