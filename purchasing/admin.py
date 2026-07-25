from django.contrib import admin

from .models import GoodsReceipt, GoodsReceiptLine, PurchaseOrder, PurchaseOrderLine


class POLineInline(admin.TabularInline):
    model = PurchaseOrderLine
    extra = 0


@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = ('number', 'supplier', 'warehouse', 'status', 'order_date')
    list_filter = ('status', 'warehouse')
    search_fields = ('number', 'supplier__name')
    inlines = [POLineInline]


class GRLineInline(admin.TabularInline):
    model = GoodsReceiptLine
    extra = 0


@admin.register(GoodsReceipt)
class GoodsReceiptAdmin(admin.ModelAdmin):
    list_display = ('number', 'purchase_order', 'received_at', 'received_by')
    inlines = [GRLineInline]
