from django.urls import path
from django.views.generic import TemplateView
from .views import IndexView, ShopView
from .views import IndexView, ShopView, ProductView

urlpatterns = [
    path('', IndexView.as_view(), name="index"),
    path('shop/', ShopView.as_view(), name="shop"),
    path('contact/', TemplateView.as_view(template_name="shopKingApp/contact.html"), name="contact"),
    path('panier/', TemplateView.as_view(template_name="shopKingApp/panier.html"), name="cart"),
    path('product/<int:pk>/', ProductView.as_view(template_name="shopKingApp/product.html"), name="product"),
]
