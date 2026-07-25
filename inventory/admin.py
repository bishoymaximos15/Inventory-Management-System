from django.contrib import admin

from .models import StockBalance, StockMovement, StockTransfer, StockTransferLine


class TransferLineInline(admin.TabularInline):
    model = StockTransferLine
    extra = 0


@admin.register(StockBalance)
class StockBalanceAdmin(admin.ModelAdmin):
    list_display = (
        'product', 'warehouse', 'quantity_on_hand', 'updated_at',
    )
    list_filter = ('warehouse',)
    search_fields = ('product__sku', 'product__name')


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = (
        'created_at', 'movement_type', 'product', 'warehouse',
        'quantity', 'balance_after', 'reference',
    )
    list_filter = ('movement_type', 'warehouse')
    search_fields = ('product__sku', 'reference')
    readonly_fields = [f.name for f in StockMovement._meta.fields]


@admin.register(StockTransfer)
class StockTransferAdmin(admin.ModelAdmin):
    list_display = ('number', 'source', 'destination', 'status', 'created_at')
    list_filter = ('status',)
    inlines = [TransferLineInline]
