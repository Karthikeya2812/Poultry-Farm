from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('predict/', views.predict_risk, name='predict_risk'),
    path('analyze-image/', views.analyze_poultry_image, name='analyze_poultry_image'),
]