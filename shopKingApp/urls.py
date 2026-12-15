from django.urls import path
from django.views.generic import TemplateView
from .views import IndexView, ShopView, ProductView, ContactView, AboutView, RegisterView, LoginView, AccountView, LogoutView, AddToCartView, CartView, UpdateCartLineView, RemoveCartLineView, PasswordChangeView, PayPalCreateView, PayPalCaptureView


urlpatterns = [
    path('', IndexView.as_view(), name="index"),
    path('shop/', ShopView.as_view(), name="shop"),
    path('panier/', CartView.as_view(template_name="shopKingApp/panier.html"), name="cart"),
    path('panier/ligne/<int:line_id>/modifier/', UpdateCartLineView.as_view(), name="cart_update"),
    path('panier/ligne/<int:line_id>/supprimer/', RemoveCartLineView.as_view(), name="cart_remove"),
    path('panier/paypal/creer/', PayPalCreateView.as_view(), name="paypal_create"),
    path('panier/paypal/capturer/', PayPalCaptureView.as_view(), name="paypal_capture"),
    path('contact/', ContactView.as_view(), name="contact"),
    path('product/<int:pk>/', ProductView.as_view(template_name="shopKingApp/product.html"), name="product"),
    path('a-propos/', AboutView.as_view(), name="about"),
    path('product/<int:pk>/ajouter', AddToCartView.as_view(), name='add_to_cart'),
    path('login', LoginView.as_view(), name="login"),
    path('register', RegisterView.as_view(), name="register"),
    path('account', AccountView.as_view(), name="account"),
    path('accounts/logout/', LogoutView.as_view(), name='logout'),
    path("accounts/password-change/", PasswordChangeView.as_view(), name="password_change"),
]
