from django.urls import path
from .views import MenuView, AddToOrderView, CartView, CheckoutView, OrderListView

urlpatterns = [
    path('', MenuView.as_view(), name='menu'),  # This is our example endpoint
    path('add-to-order/', AddToOrderView.as_view(), name='add_to_order'),
    path('cart/', CartView.as_view(), name='cart'),
    path('checkout/', CheckoutView.as_view(), name='checkout'),
    path('orders/', OrderListView.as_view(), name='order_list'),
]