from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum
from django.shortcuts import get_object_or_404, redirect, render

from dashboard.forms import WarehouseForm
from inventory.models import StockBalance

from .models import Warehouse


@login_required
def warehouse_list(request):
    warehouses = Warehouse.objects.annotate(
        sku_count=Count('balances'),
        total_units=Sum('balances__quantity_on_hand'),
    )
    return render(request, 'warehouses/warehouse_list.html', {'warehouses': warehouses})


@login_required
def warehouse_detail(request, pk):
    warehouse = get_object_or_404(Warehouse, pk=pk)
    balances = (
        StockBalance.objects.filter(warehouse=warehouse, quantity_on_hand__gt=0)
        .select_related('product', 'product__unit')
        .order_by('product__sku')
    )
    return render(
        request,
        'warehouses/warehouse_detail.html',
        {'warehouse': warehouse, 'balances': balances},
    )


@login_required
def warehouse_create(request):
    form = WarehouseForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        wh = form.save()
        messages.success(request, f'Warehouse {wh.code} created.')
        return redirect('warehouses:detail', pk=wh.pk)
    return render(
        request,
        'warehouses/warehouse_form.html',
        {'form': form, 'title': 'New warehouse'},
    )


@login_required
def warehouse_edit(request, pk):
    warehouse = get_object_or_404(Warehouse, pk=pk)
    form = WarehouseForm(request.POST or None, instance=warehouse)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Warehouse updated.')
        return redirect('warehouses:detail', pk=warehouse.pk)
    return render(
        request,
        'warehouses/warehouse_form.html',
        {'form': form, 'title': f'Edit {warehouse.code}'},
    )
