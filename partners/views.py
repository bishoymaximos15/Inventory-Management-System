from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from dashboard.forms import CustomerForm, SupplierForm

from .models import Customer, Supplier


@login_required
def supplier_list(request):
    q = request.GET.get('q', '').strip()
    suppliers = Supplier.objects.all()
    if q:
        suppliers = suppliers.filter(
            Q(code__icontains=q) | Q(name__icontains=q) | Q(contact_name__icontains=q)
        )
    return render(
        request, 'partners/supplier_list.html', {'suppliers': suppliers, 'q': q}
    )


@login_required
def supplier_form(request, pk=None):
    instance = get_object_or_404(Supplier, pk=pk) if pk else None
    form = SupplierForm(request.POST or None, instance=instance)
    if request.method == 'POST' and form.is_valid():
        supplier = form.save()
        messages.success(request, f'Supplier {supplier.code} saved.')
        return redirect('partners:supplier_list')
    return render(
        request,
        'partners/partner_form.html',
        {
            'form': form,
            'title': f'Edit {instance.code}' if instance else 'New supplier',
            'back_url': 'partners:supplier_list',
        },
    )


@login_required
def customer_list(request):
    q = request.GET.get('q', '').strip()
    customers = Customer.objects.all()
    if q:
        customers = customers.filter(
            Q(code__icontains=q) | Q(name__icontains=q) | Q(contact_name__icontains=q)
        )
    return render(
        request, 'partners/customer_list.html', {'customers': customers, 'q': q}
    )


@login_required
def customer_form(request, pk=None):
    instance = get_object_or_404(Customer, pk=pk) if pk else None
    form = CustomerForm(request.POST or None, instance=instance)
    if request.method == 'POST' and form.is_valid():
        customer = form.save()
        messages.success(request, f'Customer {customer.code} saved.')
        return redirect('partners:customer_list')
    return render(
        request,
        'partners/partner_form.html',
        {
            'form': form,
            'title': f'Edit {instance.code}' if instance else 'New customer',
            'back_url': 'partners:customer_list',
        },
    )
