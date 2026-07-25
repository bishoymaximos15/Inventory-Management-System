from django.urls import path

from . import views

app_name = 'warehouses'

urlpatterns = [
    path('', views.warehouse_list, name='list'),
    path('new/', views.warehouse_create, name='create'),
    path('<int:pk>/', views.warehouse_detail, name='detail'),
    path('<int:pk>/edit/', views.warehouse_edit, name='edit'),
]
