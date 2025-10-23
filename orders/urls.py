# orders/urls.py
from django.urls import path
from .views import CartDetailView, CartAddView, CartRemoveView, CheckoutView, PaypalPaymentView, paypal_return_view, paypal_cancel_view


app_name = 'orders'



urlpatterns = [
    path('', CartDetailView.as_view(), name='cart_detail'),
    path('add/<slug:slug>/', CartAddView.as_view(), name='cart_add'),
    path('remove/<slug:slug>/', CartRemoveView.as_view(), name='cart_remove'),
    path('checkout/', CheckoutView.as_view(), name='checkout'),
    path('paypal/<int:order_id>/', PaypalPaymentView.as_view(), name='paypal_payment'),
    path('paypal-return/', paypal_return_view, name='paypal_return'),
    path('paypal-cancel/', paypal_cancel_view, name='paypal_cancel'),
]


