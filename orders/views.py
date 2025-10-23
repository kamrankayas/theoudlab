from django.shortcuts import render, redirect, get_object_or_404
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse
from products.models import Product
from orders.models import Order, OrderItem

CART_SESSION_ID = 'cart'


# 🛒 Cart detail / add / remove
class CartDetailView(View):
    def get(self, request):
        cart = request.session.get(CART_SESSION_ID, {})
        items, total = [], 0

        for slug, data in cart.items():
            try:
                product = Product.objects.get(slug=slug)
            except Product.DoesNotExist:
                continue

            qty = data.get('quantity', 0)
            line_total = product.price * qty
            items.append({'product': product, 'quantity': qty, 'line_total': line_total})
            total += line_total

        return render(request, 'orders/cart.html', {'items': items, 'total': total})


class CartAddView(View):
    def post(self, request, slug):
        qty = int(request.POST.get('quantity', 1))
        cart = request.session.setdefault(CART_SESSION_ID, {})
        cart[slug] = {'quantity': cart.get(slug, {}).get('quantity', 0) + qty}
        request.session[CART_SESSION_ID] = cart
        return redirect('orders:cart_detail')


class CartRemoveView(View):
    def post(self, request, slug):
        cart = request.session.get(CART_SESSION_ID, {})
        if slug in cart:
            del cart[slug]
            request.session[CART_SESSION_ID] = cart
        return redirect('orders:cart_detail')


# 💳 Checkout - must be logged in
class CheckoutView(LoginRequiredMixin, View):
    login_url = 'users:login'

    def get(self, request):
        cart = request.session.get(CART_SESSION_ID, {})
        items, total = [], 0

        for slug, data in cart.items():
            try:
                product = Product.objects.get(slug=slug)
            except Product.DoesNotExist:
                continue

            qty = data.get('quantity', 0)
            line_total = product.price * qty
            items.append({'product': product, 'quantity': qty, 'line_total': line_total})
            total += line_total

        return render(request, 'orders/checkout.html', {'items': items, 'total': total})

    def post(self, request):
        cart = request.session.get(CART_SESSION_ID, {})
        if not cart:
            return redirect('orders:cart_detail')

        items, total = [], 0
        for slug, data in cart.items():
            product = Product.objects.get(slug=slug)
            qty = data.get('quantity', 0)
            items.append({'product': product, 'quantity': qty, 'price': product.price})
            total += product.price * qty

        # ✅ Create order (safe - user is logged in)
        order = Order.objects.create(user=request.user, total=total)

        for item in items:
            OrderItem.objects.create(
                order=order,
                product=item['product'],
                quantity=item['quantity'],
                price=item['price']
            )

        # Clear cart
        request.session[CART_SESSION_ID] = {}

        # Redirect to PayPal sandbox
        return redirect('orders:paypal_payment', order_id=order.id)


# 💰 PayPal Payment
class PaypalPaymentView(View):
    def get(self, request, order_id):
        order = get_object_or_404(Order, id=order_id)

        paypal_url = (
            "https://www.sandbox.paypal.com/cgi-bin/webscr?"
            "cmd=_xclick"
            f"&business=sb-ujtpl46933713@business.example.com"
            f"&amount={order.total}"
            f"&item_name=Order_{order.id}"
            "&currency_code=USD"
            f"&return={request.build_absolute_uri(reverse('orders:paypal_return'))}"
            f"&cancel_return={request.build_absolute_uri(reverse('orders:paypal_cancel'))}"
        )
        return redirect(paypal_url)


# ✅ PayPal Return (Payment Successful)
def paypal_return_view(request):
    order_id = request.GET.get('item_name', '').replace('Order_', '')
    order = get_object_or_404(Order, id=order_id)
    order.status = 'Paid'
    order.save()
    return render(request, 'orders/paypal_success.html', {'order': order})


# ❌ PayPal Cancel (Payment Cancelled)
def paypal_cancel_view(request):
    return render(request, 'orders/paypal_cancel.html')
