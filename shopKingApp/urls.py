from django.urls import path
from django.views.generic import TemplateView
from .views import IndexView, ShopView, ProductView, ContactView, AboutView, RegisterView, LoginView, AccountView, LogoutView, AddToCartView, CartView, UpdateCartLineView, RemoveCartLineView
from .forms import LoginForm

urlpatterns = [
    path('', IndexView.as_view(), name="index"),
    path('shop/', ShopView.as_view(), name="shop"),
    path('panier/', CartView.as_view(template_name="shopKingApp/panier.html"), name="cart"),
    path('panier/ligne/<int:line_id>/modifier/', UpdateCartLineView.as_view(), name="cart_update"),
    path('panier/ligne/<int:line_id>/supprimer/', RemoveCartLineView.as_view(), name="cart_remove"),
    path('contact/', ContactView.as_view(), name="contact"),
    path('product/<int:pk>/', ProductView.as_view(template_name="shopKingApp/product.html"), name="product"),
    path('product/<int:pk>/ajouter', AddToCartView.as_view(), name='add_to_cart'),
    path('a-propos', AboutView.as_view(), name="about"),
    path('a-propos', AboutView.as_view(), name="about"),
    path('login', LoginView.as_view(), name="login"),
    path('register', RegisterView.as_view(), name="register"),
    path('account', AccountView.as_view(), name="account"),
    path('accounts/logout/', LogoutView.as_view(), name='logout'),
    
]
