from django import forms
from django.forms import inlineformset_factory

from catalog.models import Category, Product
from inventory.models import StockTransfer, StockTransferLine
from partners.models import Customer, Supplier
from purchasing.models import PurchaseOrder, PurchaseOrderLine
from sales.models import SalesOrder, SalesOrderLine
from warehouses.models import Warehouse


class StyledModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            css = field.widget.attrs.get('class', '')
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs['class'] = f'{css} form-check'.strip()
            else:
                field.widget.attrs['class'] = f'{css} form-control'.strip()


class ProductForm(StyledModelForm):
    class Meta:
        model = Product
        fields = [
            'sku', 'name', 'category', 'unit', 'barcode', 'description',
            'cost_price', 'sell_price', 'reorder_level', 'reorder_qty', 'is_active',
        ]


class CategoryForm(StyledModelForm):
    class Meta:
        model = Category
        fields = ['name', 'description', 'is_active']


class WarehouseForm(StyledModelForm):
    class Meta:
        model = Warehouse
        fields = [
            'code', 'name', 'address_line', 'city', 'phone', 'is_active', 'notes',
        ]


class SupplierForm(StyledModelForm):
    class Meta:
        model = Supplier
        fields = [
            'code', 'name', 'contact_name', 'email', 'phone',
            'address', 'payment_terms', 'is_active',
        ]


class CustomerForm(StyledModelForm):
    class Meta:
        model = Customer
        fields = [
            'code', 'name', 'contact_name', 'email', 'phone',
            'billing_address', 'shipping_address', 'credit_limit', 'is_active',
        ]


class PurchaseOrderForm(StyledModelForm):
    class Meta:
        model = PurchaseOrder
        fields = ['supplier', 'warehouse', 'order_date', 'expected_date', 'notes']
        widgets = {
            'order_date': forms.DateInput(attrs={'type': 'date'}),
            'expected_date': forms.DateInput(attrs={'type': 'date'}),
        }


class PurchaseOrderLineForm(StyledModelForm):
    class Meta:
        model = PurchaseOrderLine
        fields = ['product', 'quantity_ordered', 'unit_cost']


PurchaseOrderLineFormSet = inlineformset_factory(
    PurchaseOrder,
    PurchaseOrderLine,
    form=PurchaseOrderLineForm,
    extra=3,
    can_delete=True,
)


class SalesOrderForm(StyledModelForm):
    class Meta:
        model = SalesOrder
        fields = ['customer', 'warehouse', 'order_date', 'required_date', 'notes']
        widgets = {
            'order_date': forms.DateInput(attrs={'type': 'date'}),
            'required_date': forms.DateInput(attrs={'type': 'date'}),
        }


class SalesOrderLineForm(StyledModelForm):
    class Meta:
        model = SalesOrderLine
        fields = ['product', 'quantity_ordered', 'unit_price']


SalesOrderLineFormSet = inlineformset_factory(
    SalesOrder,
    SalesOrderLine,
    form=SalesOrderLineForm,
    extra=3,
    can_delete=True,
)


class StockTransferForm(StyledModelForm):
    class Meta:
        model = StockTransfer
        fields = ['source', 'destination', 'notes']


class StockTransferLineForm(StyledModelForm):
    class Meta:
        model = StockTransferLine
        fields = ['product', 'quantity']


StockTransferLineFormSet = inlineformset_factory(
    StockTransfer,
    StockTransferLine,
    form=StockTransferLineForm,
    extra=3,
    can_delete=True,
)


class AdjustmentForm(forms.Form):
    warehouse = forms.ModelChoiceField(queryset=Warehouse.objects.filter(is_active=True))
    product = forms.ModelChoiceField(queryset=Product.objects.filter(is_active=True))
    quantity = forms.DecimalField(max_digits=14, decimal_places=2)
    notes = forms.CharField(widget=forms.Textarea(attrs={'rows': 3}), required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if not isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs['class'] = 'form-control'
