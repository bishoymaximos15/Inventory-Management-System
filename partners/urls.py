from django.urls import path

from . import views

app_name = 'partners'

urlpatterns = [
    path('suppliers/', views.supplier_list, name='supplier_list'),
    path('suppliers/new/', views.supplier_form, name='supplier_create'),
    path('suppliers/<int:pk>/edit/', views.supplier_form, name='supplier_edit'),
    path('customers/', views.customer_list, name='customer_list'),
    path('customers/new/', views.customer_form, name='customer_create'),
    path('customers/<int:pk>/edit/', views.customer_form, name='customer_edit'),
]
