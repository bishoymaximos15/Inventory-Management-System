from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.utils import timezone
from django.utils.crypto import get_random_string

from catalog.models import Product
from inventory.models import MovementType, apply_stock_change
from partners.models import Customer
from warehouses.models import Warehouse


class SalesOrder(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'DRAFT', 'Draft'
        CONFIRMED = 'CONFIRMED', 'Confirmed'
        PARTIAL = 'PARTIAL', 'Partially shipped'
        SHIPPED = 'SHIPPED', 'Fully shipped'
        CANCELLED = 'CANCELLED', 'Cancelled'

    number = models.CharField(max_length=32, unique=True)
    customer = models.ForeignKey(
        Customer, on_delete=models.PROTECT, related_name='sales_orders'
    )
    warehouse = models.ForeignKey(
        Warehouse, on_delete=models.PROTECT, related_name='sales_orders'
    )
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.DRAFT
    )
    order_date = models.DateField(default=timezone.localdate)
    required_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-order_date', '-id']

    def __str__(self):
        return self.number

    @property
    def total_amount(self):
        return sum((line.line_total for line in self.lines.all()), Decimal('0'))


class SalesOrderLine(models.Model):
    sales_order = models.ForeignKey(
        SalesOrder, on_delete=models.CASCADE, related_name='lines'
    )
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity_ordered = models.DecimalField(max_digits=14, decimal_places=2)
    quantity_shipped = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal('0')
    )
    unit_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    class Meta:
        unique_together = [('sales_order', 'product')]

    @property
    def quantity_open(self):
        return self.quantity_ordered - self.quantity_shipped

    @property
    def line_total(self):
        return self.quantity_ordered * self.unit_price

    def __str__(self):
        return f'{self.sales_order.number}: {self.product.sku}'


class Shipment(models.Model):
    number = models.CharField(max_length=32, unique=True)
    sales_order = models.ForeignKey(
        SalesOrder, on_delete=models.PROTECT, related_name='shipments'
    )
    shipped_at = models.DateTimeField(default=timezone.now)
    shipped_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    tracking_ref = models.CharField(max_length=80, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-shipped_at']

    def __str__(self):
        return self.number


class ShipmentLine(models.Model):
    shipment = models.ForeignKey(
        Shipment, on_delete=models.CASCADE, related_name='lines'
    )
    so_line = models.ForeignKey(SalesOrderLine, on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=14, decimal_places=2)

    def __str__(self):
        return f'{self.shipment.number}: {self.so_line.product.sku}'


@transaction.atomic
def ship_sales_order(sales_order, line_quantities, user=None, tracking_ref='', notes=''):
    if sales_order.status in (
        SalesOrder.Status.CANCELLED,
        SalesOrder.Status.SHIPPED,
        SalesOrder.Status.DRAFT,
    ):
        raise ValidationError('This sales order cannot be shipped in its current status.')

    shipment = Shipment.objects.create(
        number=f'SH-{timezone.now().strftime("%y%m%d")}-{get_random_string(4).upper()}',
        sales_order=sales_order,
        shipped_by=user,
        tracking_ref=tracking_ref,
        notes=notes,
    )

    any_shipped = False
    for line in sales_order.lines.select_related('product'):
        qty = Decimal(str(line_quantities.get(line.id, 0) or 0))
        if qty <= 0:
            continue
        if qty > line.quantity_open:
            raise ValidationError(
                f'Cannot ship {qty} of {line.product.sku}; open qty is {line.quantity_open}.'
            )
        ShipmentLine.objects.create(shipment=shipment, so_line=line, quantity=qty)
        line.quantity_shipped += qty
        line.save(update_fields=['quantity_shipped'])
        apply_stock_change(
            product=line.product,
            warehouse=sales_order.warehouse,
            quantity_delta=-qty,
            movement_type=MovementType.ISSUE,
            reference=shipment.number,
            notes=f'SO {sales_order.number}',
            user=user,
        )
        any_shipped = True

    if not any_shipped:
        raise ValidationError('Enter at least one quantity to ship.')

    remaining = sum(l.quantity_open for l in sales_order.lines.all())
    sales_order.status = (
        SalesOrder.Status.SHIPPED if remaining <= 0 else SalesOrder.Status.PARTIAL
    )
    sales_order.save(update_fields=['status', 'updated_at'])
    return shipment
