from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.crypto import get_random_string

from dashboard.forms import PurchaseOrderForm, PurchaseOrderLineFormSet

from .models import PurchaseOrder, receive_purchase_order


@login_required
def po_list(request):
    q = request.GET.get('q', '').strip()
    status = request.GET.get('status', '')
    orders = PurchaseOrder.objects.select_related('supplier', 'warehouse')
    if q:
        orders = orders.filter(
            Q(number__icontains=q) | Q(supplier__name__icontains=q)
        )
    if status:
        orders = orders.filter(status=status)
    return render(
        request,
        'purchasing/po_list.html',
        {
            'orders': orders,
            'q': q,
            'status': status,
            'statuses': PurchaseOrder.Status.choices,
        },
    )


@login_required
def po_create(request):
    order = PurchaseOrder(
        number=f'PO-{timezone.now().strftime("%y%m%d")}-{get_random_string(4).upper()}',
        created_by=request.user,
    )
    form = PurchaseOrderForm(request.POST or None, instance=order)
    formset = PurchaseOrderLineFormSet(request.POST or None, instance=order)
    if request.method == 'POST' and form.is_valid() and formset.is_valid():
        order = form.save()
        formset.instance = order
        formset.save()
        messages.success(request, f'Purchase order {order.number} created.')
        return redirect('purchasing:po_detail', pk=order.pk)
    return render(
        request,
        'purchasing/po_form.html',
        {'form': form, 'formset': formset, 'title': 'New purchase order'},
    )


@login_required
def po_detail(request, pk):
    order = get_object_or_404(
        PurchaseOrder.objects.select_related('supplier', 'warehouse'), pk=pk
    )
    lines = order.lines.select_related('product', 'product__unit')
    return render(
        request,
        'purchasing/po_detail.html',
        {'order': order, 'lines': lines},
    )


@login_required
def po_confirm(request, pk):
    order = get_object_or_404(PurchaseOrder, pk=pk)
    if request.method == 'POST' and order.status == PurchaseOrder.Status.DRAFT:
        if not order.lines.exists():
            messages.error(request, 'Add at least one line before confirming.')
        else:
            order.status = PurchaseOrder.Status.ORDERED
            order.save(update_fields=['status', 'updated_at'])
            messages.success(request, f'{order.number} marked as ordered.')
    return redirect('purchasing:po_detail', pk=pk)


@login_required
def po_receive(request, pk):
    order = get_object_or_404(
        PurchaseOrder.objects.select_related('supplier', 'warehouse'), pk=pk
    )
    lines = list(order.lines.select_related('product', 'product__unit'))
    if request.method == 'POST':
        quantities = {}
        for line in lines:
            raw = request.POST.get(f'qty_{line.id}', '0') or '0'
            quantities[line.id] = raw
        try:
            receipt = receive_purchase_order(
                order, quantities, user=request.user, notes=request.POST.get('notes', '')
            )
            messages.success(request, f'Receipt {receipt.number} posted.')
            return redirect('purchasing:po_detail', pk=pk)
        except ValidationError as exc:
            messages.error(request, '; '.join(exc.messages))
    return render(
        request,
        'purchasing/po_receive.html',
        {'order': order, 'lines': lines},
    )
