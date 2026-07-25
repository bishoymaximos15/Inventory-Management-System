from django.urls import path

from . import views

app_name = 'sales'

urlpatterns = [
    path('', views.so_list, name='so_list'),
    path('new/', views.so_create, name='so_create'),
    path('<int:pk>/', views.so_detail, name='so_detail'),
    path('<int:pk>/confirm/', views.so_confirm, name='so_confirm'),
    path('<int:pk>/ship/', views.so_ship, name='so_ship'),
]
