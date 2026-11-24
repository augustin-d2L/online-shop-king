from django.urls import path
from django.views.generic import TemplateView
from .views import IndexView, ShopView

urlpatterns = [
    path('', IndexView.as_view(), name="index"),
    path('shop/', ShopView.as_view(), name="shop"),
    path('contact/', TemplateView.as_view(template_name="shopKingApp/contact.html"), name="contact"),
    path('panier/', TemplateView.as_view(template_name="shopKingApp/panier.html"), name="cart"),
]
