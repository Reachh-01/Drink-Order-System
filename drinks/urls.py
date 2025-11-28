from django.urls import path
from .views import MenuView, AddToOrderView, CartView, CheckoutView, OrderListView, OrderReceiptView, CartController

urlpatterns = [
    path('', MenuView.as_view(), name='menu'),
    path('add-to-order/', AddToOrderView.as_view(), name='add_to_order'),
    path('cart/', CartView.as_view(), name='cart'),
    path('cart/action/', CartController.as_view(), name='cart_controller'),
    path('checkout/', CheckoutView.as_view(), name='checkout'),
    path('orders/', OrderListView.as_view(), name='order_list'),
    path('receipt/<int:order_id>/', OrderReceiptView.as_view(), name='order_receipt'),
]