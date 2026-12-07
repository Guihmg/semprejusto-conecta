from django.urls import path
from . import views

urlpatterns = [
    path('healthz/', views.health, name='health'),
    path('', views.home, name='home'),
    path('entrar/', views.signin, name='login'),
    path('cadastro/', views.signup, name='signup'),
    path('sair/', views.signout, name='logout'),
    path('disponibilidade/', views.availability, name='availability'),
    path('disponibilidade/<int:pk>/editar/', views.availability, name='availability_edit'),
    path('disponibilidade/<int:pk>/excluir/', views.availability_delete, name='availability_delete'),
    path('minhas-escalas/', views.my_schedule, name='my_schedule'),
    path('coordenacao/', views.coordination, name='coordination'),
    path('atividades/nova/', views.activity_create, name='activity_create'),
    path('atividades/<int:pk>/', views.activity_detail, name='activity_detail'),
]
