from django.urls import path

from . import views

app_name = 'purchasing'

urlpatterns = [
    path('', views.po_list, name='po_list'),
    path('new/', views.po_create, name='po_create'),
    path('<int:pk>/', views.po_detail, name='po_detail'),
    path('<int:pk>/confirm/', views.po_confirm, name='po_confirm'),
    path('<int:pk>/receive/', views.po_receive, name='po_receive'),
]
