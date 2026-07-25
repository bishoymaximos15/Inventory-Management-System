from django.urls import path

from . import views

app_name = 'inventory'

urlpatterns = [
    path('stock/', views.stock_list, name='stock_list'),
    path('movements/', views.movement_list, name='movement_list'),
    path('adjustments/new/', views.adjustment_create, name='adjustment_create'),
    path('transfers/', views.transfer_list, name='transfer_list'),
    path('transfers/new/', views.transfer_create, name='transfer_create'),
    path('transfers/<int:pk>/', views.transfer_detail, name='transfer_detail'),
    path('transfers/<int:pk>/complete/', views.transfer_complete, name='transfer_complete'),
]
