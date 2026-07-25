from django.db.models import F
from django.utils import timezone

from inventory.models import StockBalance


def nav_context(request):
    if not request.user.is_authenticated:
        return {}
    low_stock = (
        StockBalance.objects.filter(
            product__is_active=True,
            quantity_on_hand__lte=F('product__reorder_level'),
        )
        .exclude(product__reorder_level=0)
        .count()
    )
    return {
        'nav_low_stock_count': low_stock,
        'today': timezone.localdate(),
    }
