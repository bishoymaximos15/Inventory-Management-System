from django.db import models


class Warehouse(models.Model):
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=120)
    address_line = models.CharField(max_length=200, blank=True)
    city = models.CharField(max_length=80, blank=True)
    phone = models.CharField(max_length=40, blank=True)
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['code']

    def __str__(self):
        return f'{self.code} — {self.name}'


class Zone(models.Model):
    warehouse = models.ForeignKey(
        Warehouse, on_delete=models.CASCADE, related_name='zones'
    )
    code = models.CharField(max_length=20)
    name = models.CharField(max_length=80)

    class Meta:
        unique_together = [('warehouse', 'code')]
        ordering = ['warehouse__code', 'code']

    def __str__(self):
        return f'{self.warehouse.code}/{self.code}'


class BinLocation(models.Model):
    zone = models.ForeignKey(Zone, on_delete=models.CASCADE, related_name='bins')
    code = models.CharField(max_length=30)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = [('zone', 'code')]
        ordering = ['zone__warehouse__code', 'zone__code', 'code']

    def __str__(self):
        return f'{self.zone}/{self.code}'
