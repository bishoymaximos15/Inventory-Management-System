from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.utils import timezone

from catalog.models import Product
from warehouses.models import Warehouse


class StockBalance(models.Model):
    product = models.ForeignKey(
        Product, on_delete=models.PROTECT, related_name='balances'
    )
    warehouse = models.ForeignKey(
        Warehouse, on_delete=models.PROTECT, related_name='balances'
    )
    quantity_on_hand = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal('0')
    )
    quantity_reserved = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal('0')
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [('product', 'warehouse')]
        verbose_name_plural = 'stock balances'

    @property
    def quantity_available(self):
        return self.quantity_on_hand - self.quantity_reserved

    def __str__(self):
        return f'{self.product.sku} @ {self.warehouse.code}: {self.quantity_on_hand}'


class MovementType(models.TextChoices):
    RECEIPT = 'RECEIPT', 'Goods receipt'
    ISSUE = 'ISSUE', 'Sales issue'
    ADJUSTMENT = 'ADJUSTMENT', 'Adjustment'
    TRANSFER_OUT = 'TRANSFER_OUT', 'Transfer out'
    TRANSFER_IN = 'TRANSFER_IN', 'Transfer in'
    RETURN = 'RETURN', 'Customer return'


class StockMovement(models.Model):
    movement_type = models.CharField(max_length=20, choices=MovementType.choices)
    product = models.ForeignKey(
        Product, on_delete=models.PROTECT, related_name='movements'
    )
    warehouse = models.ForeignKey(
        Warehouse, on_delete=models.PROTECT, related_name='movements'
    )
    quantity = models.DecimalField(max_digits=14, decimal_places=2)
    balance_after = models.DecimalField(max_digits=14, decimal_places=2)
    reference = models.CharField(max_length=64, blank=True, db_index=True)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='stock_movements',
    )
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ['-created_at', '-id']

    def __str__(self):
        return f'{self.movement_type} {self.product.sku} {self.quantity}'


class StockTransfer(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'DRAFT', 'Draft'
        COMPLETED = 'COMPLETED', 'Completed'
        CANCELLED = 'CANCELLED', 'Cancelled'

    number = models.CharField(max_length=32, unique=True)
    source = models.ForeignKey(
        Warehouse, on_delete=models.PROTECT, related_name='transfers_out'
    )
    destination = models.ForeignKey(
        Warehouse, on_delete=models.PROTECT, related_name='transfers_in'
    )
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.DRAFT
    )
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.number


class StockTransferLine(models.Model):
    transfer = models.ForeignKey(
        StockTransfer, on_delete=models.CASCADE, related_name='lines'
    )
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=14, decimal_places=2)

    def __str__(self):
        return f'{self.transfer.number}: {self.product.sku}'


def get_or_create_balance(product, warehouse):
    balance, _ = StockBalance.objects.select_for_update().get_or_create(
        product=product,
        warehouse=warehouse,
        defaults={'quantity_on_hand': Decimal('0'), 'quantity_reserved': Decimal('0')},
    )
    return balance


@transaction.atomic
def apply_stock_change(
    *,
    product,
    warehouse,
    quantity_delta,
    movement_type,
    reference='',
    notes='',
    user=None,
    allow_negative=False,
):
    """Apply a signed quantity change and write a movement row."""
    qty = Decimal(quantity_delta)
    if qty == 0:
        raise ValidationError('Quantity cannot be zero.')

    balance = get_or_create_balance(product, warehouse)
    new_qty = balance.quantity_on_hand + qty
    if not allow_negative and new_qty < 0:
        raise ValidationError(
            f'Insufficient stock for {product.sku} at {warehouse.code}. '
            f'On hand: {balance.quantity_on_hand}, requested change: {qty}.'
        )

    balance.quantity_on_hand = new_qty
    balance.save(update_fields=['quantity_on_hand', 'updated_at'])

    return StockMovement.objects.create(
        movement_type=movement_type,
        product=product,
        warehouse=warehouse,
        quantity=qty,
        balance_after=new_qty,
        reference=reference,
        notes=notes,
        created_by=user,
    )


@transaction.atomic
def complete_transfer(transfer, user=None):
    if transfer.status != StockTransfer.Status.DRAFT:
        raise ValidationError('Only draft transfers can be completed.')
    if transfer.source_id == transfer.destination_id:
        raise ValidationError('Source and destination must differ.')
    if not transfer.lines.exists():
        raise ValidationError('Transfer has no lines.')

    for line in transfer.lines.select_related('product'):
        apply_stock_change(
            product=line.product,
            warehouse=transfer.source,
            quantity_delta=-line.quantity,
            movement_type=MovementType.TRANSFER_OUT,
            reference=transfer.number,
            user=user,
        )
        apply_stock_change(
            product=line.product,
            warehouse=transfer.destination,
            quantity_delta=line.quantity,
            movement_type=MovementType.TRANSFER_IN,
            reference=transfer.number,
            user=user,
        )

    transfer.status = StockTransfer.Status.COMPLETED
    transfer.completed_at = timezone.now()
    transfer.save(update_fields=['status', 'completed_at'])
    return transfer
