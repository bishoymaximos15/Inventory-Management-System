from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db.models import F, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.crypto import get_random_string

from dashboard.forms import (
    AdjustmentForm,
    StockTransferForm,
    StockTransferLineFormSet,
)
from inventory.models import (
    MovementType,
    StockBalance,
    StockMovement,
    StockTransfer,
    apply_stock_change,
    complete_transfer,
)


@login_required
def stock_list(request):
    q = request.GET.get('q', '').strip()
    warehouse_id = request.GET.get('warehouse')
    low_only = request.GET.get('low') == '1'
    balances = StockBalance.objects.select_related(
        'product', 'product__unit', 'warehouse'
    ).order_by('product__sku', 'warehouse__code')
    if q:
        balances = balances.filter(
            Q(product__sku__icontains=q) | Q(product__name__icontains=q)
        )
    if warehouse_id:
        balances = balances.filter(warehouse_id=warehouse_id)
    if low_only:
        balances = balances.filter(
            quantity_on_hand__lte=F('product__reorder_level')
        ).exclude(product__reorder_level=0)

    from warehouses.models import Warehouse

    return render(
        request,
        'inventory/stock_list.html',
        {
            'balances': balances,
            'warehouses': Warehouse.objects.filter(is_active=True),
            'q': q,
            'warehouse_id': warehouse_id or '',
            'low_only': low_only,
        },
    )


@login_required
def movement_list(request):
    q = request.GET.get('q', '').strip()
    movements = StockMovement.objects.select_related(
        'product', 'warehouse', 'created_by'
    )
    if q:
        movements = movements.filter(
            Q(product__sku__icontains=q)
            | Q(reference__icontains=q)
            | Q(notes__icontains=q)
        )
    return render(
        request,
        'inventory/movement_list.html',
        {'movements': movements[:200], 'q': q},
    )


@login_required
def adjustment_create(request):
    form = AdjustmentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            apply_stock_change(
                product=form.cleaned_data['product'],
                warehouse=form.cleaned_data['warehouse'],
                quantity_delta=form.cleaned_data['quantity'],
                movement_type=MovementType.ADJUSTMENT,
                reference=f'ADJ-{timezone.now().strftime("%y%m%d%H%M")}',
                notes=form.cleaned_data['notes'],
                user=request.user,
                allow_negative=True,
            )
            messages.success(request, 'Stock adjustment posted.')
            return redirect('inventory:stock_list')
        except ValidationError as exc:
            messages.error(request, '; '.join(exc.messages))
    return render(request, 'inventory/adjustment_form.html', {'form': form})


@login_required
def transfer_list(request):
    transfers = StockTransfer.objects.select_related('source', 'destination')
    return render(request, 'inventory/transfer_list.html', {'transfers': transfers})


@login_required
def transfer_create(request):
    transfer = StockTransfer(
        number=f'TR-{timezone.now().strftime("%y%m%d")}-{get_random_string(4).upper()}',
        created_by=request.user,
    )
    form = StockTransferForm(request.POST or None, instance=transfer)
    formset = StockTransferLineFormSet(request.POST or None, instance=transfer)
    if request.method == 'POST' and form.is_valid() and formset.is_valid():
        transfer = form.save()
        formset.instance = transfer
        formset.save()
        messages.success(request, f'Transfer {transfer.number} created as draft.')
        return redirect('inventory:transfer_detail', pk=transfer.pk)
    return render(
        request,
        'inventory/transfer_form.html',
        {'form': form, 'formset': formset, 'title': 'New stock transfer'},
    )


@login_required
def transfer_detail(request, pk):
    transfer = get_object_or_404(
        StockTransfer.objects.select_related('source', 'destination'), pk=pk
    )
    return render(
        request,
        'inventory/transfer_detail.html',
        {'transfer': transfer, 'lines': transfer.lines.select_related('product')},
    )


@login_required
def transfer_complete(request, pk):
    transfer = get_object_or_404(StockTransfer, pk=pk)
    if request.method == 'POST':
        try:
            complete_transfer(transfer, user=request.user)
            messages.success(request, f'Transfer {transfer.number} completed.')
        except ValidationError as exc:
            messages.error(request, '; '.join(exc.messages))
    return redirect('inventory:transfer_detail', pk=pk)
