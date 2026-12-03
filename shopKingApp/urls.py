from django.urls import path
from django.views.generic import TemplateView
from .views import IndexView, ShopView, ProductView, ContactView, AboutView, AddToCartView

urlpatterns = [
    path('', IndexView.as_view(), name="index"),
    path('shop/', ShopView.as_view(), name="shop"),
    path('panier/', TemplateView.as_view(template_name="shopKingApp/panier.html"), name="cart"),
    path('contact/', ContactView.as_view(), name="contact"),
    path('product/<int:pk>/', ProductView.as_view(template_name="shopKingApp/product.html"), name="product"),
    path('product/<int:pk>/ajouter', AddToCartView.as_view(), name='add_to_cart'),
    path('a-propos', AboutView.as_view(), name="about")
]
