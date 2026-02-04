import os
from django.shortcuts import render
from rest_framework.decorators import api_view, renderer_classes
from rest_framework.response import Response
from rest_framework.renderers import JSONRenderer, BrowsableAPIRenderer

# Ensure these imports match your actual app structure
from smart_backend.models import SmartShopProduct, SmartShopPurchaseOrder
from .serializer import ProductSerializer

from django.conf import settings
from openai import OpenAI

# Initialize the OpenAI client using the key from settings.py
# Make sure OPENAI_API_KEY is defined in your settings or .env file
client = OpenAI(api_key=settings.OPENAI_API_KEY)

@api_view(['GET'])
@renderer_classes([JSONRenderer, BrowsableAPIRenderer])
def recommend_products(request, user_id):
    """
    Fetches user purchase history, sends it to OpenAI to find patterns,
    and returns recommended products from the catalog.
    """
    
    # 1. Get User History
    ordered_products = SmartShopPurchaseOrder.objects.filter(user_id=user_id)
    # Get unique product names user has already bought to avoid duplicates
    purchased_names = list(ordered_products.values_list('product__name', flat=True).distinct())
    
    # 2. Get Available Catalog
    all_products_qs = SmartShopProduct.objects.all()
    all_catalog_names = list(all_products_qs.values_list('name', flat=True))
    
    # 3. AI Recommendation Logic
    recommended_products = SmartShopProduct.objects.none()
    
    if purchased_names and all_catalog_names:
        prompt = f"""
        User Purchase History: {', '.join(purchased_names)}.
        Available Catalog: {', '.join(all_catalog_names)}.
        
        Task: Recommend 2 new items from the catalog that the user hasn't bought yet but might like.
        Instruction: Provide ONLY the names of the 2 items, separated by a comma. Do not write sentences.
        """
        
        try:
            # Call OpenAI Chat Completion
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a precise e-commerce recommendation engine."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.3, # Low temperature for more consistent, accurate catalog matching
                max_tokens=50
            )
            
            ai_output = response.choices[0].message.content.strip()
            
            # Convert comma-separated string to list
            recommended_names = [n.strip() for n in ai_output.split(',')]
            
            # Query the database for the actual product objects matching AI names
            recommended_products = SmartShopProduct.objects.filter(
                name__in=recommended_names
            ).exclude(name__in=purchased_names)[:2]
            
        except Exception as e:
            # Fallback: If AI fails, we just return an empty list or trending items
            print(f"OpenAI Error: {e}")

    # 4. Serialization
    # We return the AI-suggested products and the full catalog for the UI to display
    recommend_serializer = ProductSerializer(recommended_products, many=True)
    all_products_serializer = ProductSerializer(all_products_qs, many=True)

    return Response({
        "AIrecommend": recommend_serializer.data,
        "AllProducts": all_products_serializer.data
    })