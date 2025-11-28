from django.shortcuts import render, get_object_or_404, redirect, redirect
from django.http import JsonResponse, HttpResponseForbidden
from django.views import View
# from future.backports.urllib import request

from .models import Drink, Category, Order, OrderItem
from django.db.models import Sum, F
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
import json

class MenuView(View):
    def get(self, request):
        categories = Category.objects.all()
        drinks = Drink.objects.filter()

        menu_dict = {}
        for category in categories:
            category_drinks = drinks.filter(category=category)
            if category_drinks.exists():
                menu_dict[category] = list(category_drinks)

        context = {
            'menu_data': menu_dict,
            'categories': categories,
        }

        return render(request, 'drinks/menu.html', context)


@method_decorator(csrf_exempt, name='dispatch')
class AddToOrderView(View):
    def post(self, request):
        try:
            # Parse the request data
            if request.content_type == 'application/json':
                data = json.loads(request.body)
            else:
                data = request.POST

            drink_id = data.get('drink_id')
            quantity = int(data.get('quantity', 1))

            if not drink_id:
                return JsonResponse({
                    "success": False,
                    "error": "Missing drink_id"
                }, status=400)

            # Get the drink
            drink = get_object_or_404(Drink, id=drink_id)

            # Get or create current order
            order_id = request.session.get('current_order_id')
            if order_id:
                try:
                    order = Order.objects.get(id=order_id)
                except Order.DoesNotExist:
                    order = None
            else:
                order = None

            if order is None:
                # Create new order
                order = Order.objects.create(
                    customer_name="Walk-in Customer",
                    table_number=1,
                    status="pending",
                    total_amount=0
                )
                request.session['current_order_id'] = order.id

            # Add or update order item
            order_item, created = OrderItem.objects.get_or_create(
                order=order,
                drink=drink,
                defaults={
                    'quantity': quantity,
                    'price': drink.price
                }
            )

            if not created:
                # Update existing item quantity
                order_item.quantity += quantity
                order_item.save()

            # Update order total
            self.update_order_total(order)

            # Calculate cart count for badge
            cart_count = order.items.aggregate(total_quantity=Sum('quantity'))['total_quantity'] or 0
            request.session['cart_count'] = cart_count

            return JsonResponse({
                "success": True,
                "message": f"Added {quantity} {drink.name}(s) to cart",
                "cart_count": cart_count
            })

        except Exception as e:
            print(f"Error in AddToOrderView: {str(e)}")
            return JsonResponse({
                "success": False,
                "error": f"An error occurred: {str(e)}"
            }, status=500)

    def update_order_total(self, order):
        """Recalculate and update order total"""
        total = order.items.aggregate(
            total=Sum(F('quantity') * F('price'))
        )['total'] or 0
        order.total_amount = total
        order.save()


class CartView(View):
    def get(self, request):
        order_id = request.session.get("current_order_id")

        if order_id:
            try:
                order = Order.objects.get(id=order_id)
                cart_items = order.items.all()
            except Order.DoesNotExist:
                order = None
                cart_items = []
                # Clear invalid session data
                if 'current_order_id' in request.session:
                    del request.session['current_order_id']
                if 'cart_count' in request.session:
                    del request.session['cart_count']
        else:
            order = None
            cart_items = []

        return render(request, "drinks/cart.html", {
            "order": order,
            "cart_items": cart_items,
        })
class CartController(View):
    def post(self, request):
        action = request.POST.get("action")
        item_id = request.POST.get("item_id")

        order_id = request.session.get("current_order_id")
        order = Order.objects.filter(id=order_id).first()
        if not order:
            return redirect("cart")

        # --- INCREASE or DECREASE ---
        if action in ["increase", "decrease"]:
            item = get_object_or_404(OrderItem, id=item_id, order=order)

            if action == "increase":
                item.quantity += 1
                item.save()

            elif action == "decrease":
                item.quantity -= 1
                if item.quantity <= 0:
                    item.delete()
                else:
                    item.save()

        # --- REMOVE ITEM ---
        elif action == "remove":
            item = get_object_or_404(OrderItem, id=item_id, order=order)
            item.delete()

        # --- CLEAR CART ---
        elif action == "clear":
            order.items.all().delete()

        # Recalculate total
        order.total_amount = order.items.aggregate(
            total=Sum(F("quantity") * F("price"))
        )['total'] or 0
        order.save()

        return redirect("cart")



class CheckoutView(View):
    def post(self, request):
        order_id = request.session.get("current_order_id")

        if not order_id:
            return redirect("menu")

        order = get_object_or_404(Order, id=order_id)

        order.customer_name = request.POST.get("customer_name", "Walk-in Customer")
        order.save()

        # Save for order list
        request.session['last_order_id'] = order.id

        # Clear cart session
        request.session.pop('current_order_id', None)
        request.session.pop('cart_count', None)

        return redirect('order_receipt', order_id=order.id)



class OrderListView(View):
    def get(self, request):
        last_order_id = request.session.get("last_order_id")

        if not last_order_id:
            return render(request, "drinks/order_list.html", {"orders_data": []})

        order = Order.objects.filter(id=last_order_id).first()

        if not order:
            return render(request, "drinks/order_list.html", {"orders_data": []})

        orders_data = [{
            "order": order,
            "item_count": order.items.count(),
        }]

        return render(request, "drinks/order_list.html", {"orders_data": orders_data})



class OrderReceiptView(View):
    def get(self, request, order_id):
        order = get_object_or_404(Order, id=order_id)
        order_items = order.items.all()

        # Calculate item totals for display
        items_with_totals = []
        for item in order_items:
            items_with_totals.append({
                'item': item,
                'total_price': item.get_total_price()
            })

        context = {
            'order': order,
            'order_items': order_items,
            'items_with_totals': items_with_totals,
        }

        return render(request, "drinks/receipt.html", context)
