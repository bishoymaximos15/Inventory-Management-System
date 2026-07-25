from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.utils import timezone

from catalog.models import Product
from inventory.models import MovementType, apply_stock_change
from partners.models import Supplier
from warehouses.models import Warehouse


class PurchaseOrder(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'DRAFT', 'Draft'
        ORDERED = 'ORDERED', 'Ordered'
        PARTIAL = 'PARTIAL', 'Partially received'
        RECEIVED = 'RECEIVED', 'Fully received'
        CANCELLED = 'CANCELLED', 'Cancelled'

    number = models.CharField(max_length=32, unique=True)
    supplier = models.ForeignKey(
        Supplier, on_delete=models.PROTECT, related_name='purchase_orders'
    )
    warehouse = models.ForeignKey(
        Warehouse, on_delete=models.PROTECT, related_name='purchase_orders'
    )
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.DRAFT
    )
    order_date = models.DateField(default=timezone.localdate)
    expected_date = models.DateField(null=True, blank=True)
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


class PurchaseOrderLine(models.Model):
    purchase_order = models.ForeignKey(
        PurchaseOrder, on_delete=models.CASCADE, related_name='lines'
    )
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity_ordered = models.DecimalField(max_digits=14, decimal_places=2)
    quantity_received = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal('0')
    )
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    class Meta:
        unique_together = [('purchase_order', 'product')]

    @property
    def quantity_open(self):
        return self.quantity_ordered - self.quantity_received

    @property
    def line_total(self):
        return self.quantity_ordered * self.unit_cost

    def __str__(self):
        return f'{self.purchase_order.number}: {self.product.sku}'


class GoodsReceipt(models.Model):
    number = models.CharField(max_length=32, unique=True)
    purchase_order = models.ForeignKey(
        PurchaseOrder, on_delete=models.PROTECT, related_name='receipts'
    )
    received_at = models.DateTimeField(default=timezone.now)
    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-received_at']

    def __str__(self):
        return self.number


class GoodsReceiptLine(models.Model):
    receipt = models.ForeignKey(
        GoodsReceipt, on_delete=models.CASCADE, related_name='lines'
    )
    po_line = models.ForeignKey(PurchaseOrderLine, on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=14, decimal_places=2)

    def __str__(self):
        return f'{self.receipt.number}: {self.po_line.product.sku}'


@transaction.atomic
def receive_purchase_order(purchase_order, line_quantities, user=None, notes=''):
    """
    Receive quantities against open PO lines.
    line_quantities: dict[po_line_id, Decimal]
    """
    if purchase_order.status in (
        PurchaseOrder.Status.CANCELLED,
        PurchaseOrder.Status.RECEIVED,
        PurchaseOrder.Status.DRAFT,
    ):
        raise ValidationError('This purchase order cannot be received in its current status.')

    from django.utils.crypto import get_random_string

    receipt = GoodsReceipt.objects.create(
        number=f'GR-{timezone.now().strftime("%y%m%d")}-{get_random_string(4).upper()}',
        purchase_order=purchase_order,
        received_by=user,
        notes=notes,
    )

    any_received = False
    for line in purchase_order.lines.select_related('product'):
        qty = Decimal(str(line_quantities.get(line.id, 0) or 0))
        if qty <= 0:
            continue
        if qty > line.quantity_open:
            raise ValidationError(
                f'Cannot receive {qty} of {line.product.sku}; open qty is {line.quantity_open}.'
            )
        GoodsReceiptLine.objects.create(receipt=receipt, po_line=line, quantity=qty)
        line.quantity_received += qty
        line.save(update_fields=['quantity_received'])
        apply_stock_change(
            product=line.product,
            warehouse=purchase_order.warehouse,
            quantity_delta=qty,
            movement_type=MovementType.RECEIPT,
            reference=receipt.number,
            notes=f'PO {purchase_order.number}',
            user=user,
        )
        any_received = True

    if not any_received:
        raise ValidationError('Enter at least one quantity to receive.')

    remaining = sum(l.quantity_open for l in purchase_order.lines.all())
    purchase_order.status = (
        PurchaseOrder.Status.RECEIVED
        if remaining <= 0
        else PurchaseOrder.Status.PARTIAL
    )
    purchase_order.save(update_fields=['status', 'updated_at'])
    return receipt
