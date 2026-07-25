from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render

from dashboard.forms import CategoryForm, ProductForm
from inventory.models import StockBalance

from .models import Category, Product


@login_required
def product_list(request):
    q = request.GET.get('q', '').strip()
    category_id = request.GET.get('category')
    products = Product.objects.select_related('category', 'unit')
    if q:
        products = products.filter(
            Q(sku__icontains=q) | Q(name__icontains=q) | Q(barcode__icontains=q)
        )
    if category_id:
        products = products.filter(category_id=category_id)
    return render(
        request,
        'catalog/product_list.html',
        {
            'products': products,
            'categories': Category.objects.filter(is_active=True),
            'q': q,
            'category_id': category_id or '',
        },
    )


@login_required
def product_detail(request, pk):
    product = get_object_or_404(
        Product.objects.select_related('category', 'unit'), pk=pk
    )
    balances = (
        StockBalance.objects.filter(product=product)
        .select_related('warehouse')
        .order_by('warehouse__code')
    )
    total_on_hand = balances.aggregate(t=Sum('quantity_on_hand'))['t'] or 0
    return render(
        request,
        'catalog/product_detail.html',
        {'product': product, 'balances': balances, 'total_on_hand': total_on_hand},
    )


@login_required
def product_create(request):
    form = ProductForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        product = form.save()
        messages.success(request, f'Product {product.sku} created.')
        return redirect('catalog:product_detail', pk=product.pk)
    return render(request, 'catalog/product_form.html', {'form': form, 'title': 'New product'})


@login_required
def product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)
    form = ProductForm(request.POST or None, instance=product)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Product {product.sku} updated.')
        return redirect('catalog:product_detail', pk=product.pk)
    return render(
        request,
        'catalog/product_form.html',
        {'form': form, 'title': f'Edit {product.sku}'},
    )


@login_required
def category_list(request):
    categories = Category.objects.order_by('name')
    form = CategoryForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Category saved.')
        return redirect('catalog:category_list')
    return render(
        request,
        'catalog/category_list.html',
        {'categories': categories, 'form': form},
    )
