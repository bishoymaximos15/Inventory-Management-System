from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.crypto import get_random_string

from dashboard.forms import SalesOrderForm, SalesOrderLineFormSet

from .models import SalesOrder, ship_sales_order


@login_required
def so_list(request):
    q = request.GET.get('q', '').strip()
    status = request.GET.get('status', '')
    orders = SalesOrder.objects.select_related('customer', 'warehouse')
    if q:
        orders = orders.filter(
            Q(number__icontains=q) | Q(customer__name__icontains=q)
        )
    if status:
        orders = orders.filter(status=status)
    return render(
        request,
        'sales/so_list.html',
        {
            'orders': orders,
            'q': q,
            'status': status,
            'statuses': SalesOrder.Status.choices,
        },
    )


@login_required
def so_create(request):
    order = SalesOrder(
        number=f'SO-{timezone.now().strftime("%y%m%d")}-{get_random_string(4).upper()}',
        created_by=request.user,
    )
    form = SalesOrderForm(request.POST or None, instance=order)
    formset = SalesOrderLineFormSet(request.POST or None, instance=order)
    if request.method == 'POST' and form.is_valid() and formset.is_valid():
        order = form.save()
        formset.instance = order
        formset.save()
        messages.success(request, f'Sales order {order.number} created.')
        return redirect('sales:so_detail', pk=order.pk)
    return render(
        request,
        'sales/so_form.html',
        {'form': form, 'formset': formset, 'title': 'New sales order'},
    )


@login_required
def so_detail(request, pk):
    order = get_object_or_404(
        SalesOrder.objects.select_related('customer', 'warehouse'), pk=pk
    )
    lines = order.lines.select_related('product', 'product__unit')
    return render(request, 'sales/so_detail.html', {'order': order, 'lines': lines})


@login_required
def so_confirm(request, pk):
    order = get_object_or_404(SalesOrder, pk=pk)
    if request.method == 'POST' and order.status == SalesOrder.Status.DRAFT:
        if not order.lines.exists():
            messages.error(request, 'Add at least one line before confirming.')
        else:
            order.status = SalesOrder.Status.CONFIRMED
            order.save(update_fields=['status', 'updated_at'])
            messages.success(request, f'{order.number} confirmed.')
    return redirect('sales:so_detail', pk=pk)


@login_required
def so_ship(request, pk):
    order = get_object_or_404(
        SalesOrder.objects.select_related('customer', 'warehouse'), pk=pk
    )
    lines = list(order.lines.select_related('product', 'product__unit'))
    if request.method == 'POST':
        quantities = {}
        for line in lines:
            raw = request.POST.get(f'qty_{line.id}', '0') or '0'
            quantities[line.id] = raw
        try:
            shipment = ship_sales_order(
                order,
                quantities,
                user=request.user,
                tracking_ref=request.POST.get('tracking_ref', ''),
                notes=request.POST.get('notes', ''),
            )
            messages.success(request, f'Shipment {shipment.number} posted.')
            return redirect('sales:so_detail', pk=pk)
        except ValidationError as exc:
            messages.error(request, '; '.join(exc.messages))
    return render(request, 'sales/so_ship.html', {'order': order, 'lines': lines})
