from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.views import View
from .models import Drink, Category, Order, OrderItem
from django.db.models import Sum, F
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
import json


class MenuView(View):
    def get(self, request):
        categories = Category.objects.all()
        drinks = Drink.objects.filter(is_available=True)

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
        # Debug: Print everything
        print("=== FULL REQUEST INSPECTION ===")
        print("Method:", request.method)
        print("Content-Type:", request.content_type)
        print("Body raw:", request.body)

        # Try multiple parsing methods
        data_sources = {}

        # Try JSON
        try:
            json_data = json.loads(request.body.decode("utf-8"))
            data_sources['json'] = json_data
            print("JSON parse success:", json_data)
        except Exception as e:
            data_sources['json'] = f"Error: {str(e)}"
            print("JSON parse failed:", e)

        # Try POST
        data_sources['post'] = dict(request.POST)
        print("POST data:", dict(request.POST))

        # Try GET (should be empty for POST)
        data_sources['get'] = dict(request.GET)
        print("GET data:", dict(request.GET))

        # Find drink_id in any source
        drink_id = None
        for source_name, source_data in data_sources.items():
            if isinstance(source_data, dict) and 'drink_id' in source_data:
                drink_id = source_data['drink_id']
                print(f"Found drink_id in {source_name}: {drink_id}")
                break

        if not drink_id:
            return JsonResponse({
                "success": False,
                "error": "Missing drink_id in all data sources",
                "debug_info": data_sources
            }, status=400)


class CartView(View):
    def get(self, request):
        order_id = request.session.get("current_order_id")

        if order_id:
            order = get_object_or_404(Order, id=order_id)
            cart_items = order.items.all()
        else:
            order = None
            cart_items = []

        return render(request, "drinks/cart.html", {
            "order": order,
            "cart_items": cart_items,
        })


class CheckoutView(View):
    def post(self, request):
        order_id = request.session.get("current_order_id")

        if not order_id:
            return redirect("menu")

        order = get_object_or_404(Order, id=order_id)

        order.customer_name = request.POST.get("customer_name", "Walk-in Customer")
        order.table_number = request.POST.get("table_number", 1)
        order.status = "preparing"
        order.save()

        del request.session["current_order_id"]

        return render(request, "drinks/order_list.html", {"order": order})


class OrderListView(View):
    def get(self, request):
        orders = Order.objects.all().order_by("-created_at")

        orders_list = [
            {
                "order": order,
                "item_count": order.items.count(),
                "status_class": self.get_status_class(order.status)
            }
            for order in orders
        ]

        return render(request, "drinks/order_list.html", {"orders_data": orders_list})

    def get_status_class(self, status):
        return {
            "pending": "warning",
            "preparing": "info",
            "ready": "success",
            "completed": "secondary",
            "cancelled": "danger"
        }.get(status, "secondary")
