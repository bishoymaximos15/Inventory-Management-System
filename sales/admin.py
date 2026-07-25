from django.contrib import admin

from .models import SalesOrder, SalesOrderLine, Shipment, ShipmentLine


class SOLineInline(admin.TabularInline):
    model = SalesOrderLine
    extra = 0


@admin.register(SalesOrder)
class SalesOrderAdmin(admin.ModelAdmin):
    list_display = ('number', 'customer', 'warehouse', 'status', 'order_date')
    list_filter = ('status', 'warehouse')
    search_fields = ('number', 'customer__name')
    inlines = [SOLineInline]


class ShipLineInline(admin.TabularInline):
    model = ShipmentLine
    extra = 0


@admin.register(Shipment)
class ShipmentAdmin(admin.ModelAdmin):
    list_display = ('number', 'sales_order', 'shipped_at', 'tracking_ref')
    inlines = [ShipLineInline]
