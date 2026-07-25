from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.db.models import Count, F, Sum
from django.shortcuts import render
from django.utils import timezone

from catalog.models import Product
from inventory.models import StockBalance, StockMovement
from purchasing.models import PurchaseOrder
from sales.models import SalesOrder
from warehouses.models import Warehouse


@login_required
def home(request):
    today = timezone.localdate()
    balances = StockBalance.objects.select_related('product', 'warehouse')

    inventory_value = balances.aggregate(
        total=Sum(F('quantity_on_hand') * F('product__cost_price'))
    )['total'] or Decimal('0')

    low_stock = (
        balances.filter(
            product__is_active=True,
            quantity_on_hand__lte=F('product__reorder_level'),
        )
        .exclude(product__reorder_level=0)
        .select_related('product', 'warehouse')[:8]
    )

    open_pos = PurchaseOrder.objects.filter(
        status__in=['ORDERED', 'PARTIAL']
    ).count()
    open_sos = SalesOrder.objects.filter(
        status__in=['CONFIRMED', 'PARTIAL']
    ).count()

    recent_moves = (
        StockMovement.objects.select_related('product', 'warehouse', 'created_by')[:12]
    )

    warehouse_summary = (
        balances.values('warehouse__code', 'warehouse__name')
        .annotate(
            sku_count=Count('product', distinct=True),
            units=Sum('quantity_on_hand'),
        )
        .order_by('warehouse__code')
    )

    context = {
        'inventory_value': inventory_value,
        'sku_count': Product.objects.filter(is_active=True).count(),
        'warehouse_count': Warehouse.objects.filter(is_active=True).count(),
        'open_pos': open_pos,
        'open_sos': open_sos,
        'low_stock': low_stock,
        'recent_moves': recent_moves,
        'warehouse_summary': warehouse_summary,
        'orders_today': SalesOrder.objects.filter(order_date=today).count(),
    }
    return render(request, 'dashboard/home.html', context)
