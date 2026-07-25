from django.contrib import admin

from .models import BinLocation, Warehouse, Zone


class ZoneInline(admin.TabularInline):
    model = Zone
    extra = 0


@admin.register(Warehouse)
class WarehouseAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'city', 'is_active')
    search_fields = ('code', 'name', 'city')
    inlines = [ZoneInline]


class BinInline(admin.TabularInline):
    model = BinLocation
    extra = 0


@admin.register(Zone)
class ZoneAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'warehouse')
    list_filter = ('warehouse',)
    inlines = [BinInline]


admin.site.register(BinLocation)
