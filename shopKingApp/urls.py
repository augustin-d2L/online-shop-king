
from django.urls import path
from .views import IndexView, ShopView, ProductView

urlpatterns = [
    path('', IndexView.as_view(), name="index"),
    path('shop/', ShopView.as_view(), name="shop"),
    path('product/<int:pk>/', ProductView.as_view(), name="product"),
]