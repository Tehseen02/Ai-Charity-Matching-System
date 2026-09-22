from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('login/', views.login_page, name='login'),
    path('register/', views.register_page, name='register'),
    path('logout/', views.logout_view, name='logout'),

    # Charity pages
    path('charity/<int:pk>/', views.charity_detail, name='charity_detail'),
    path('charity/<int:charity_id>/donate/', views.donate, name='donate'),

    # Save donation (AJAX)
    path('donation/save/', views.save_donation, name='save_donation'),

    # Payment success/failure
    path('charity/payment/success/<int:donation_id>/', views.payment_success, name='payment_success'),
    path('charity/payment/failure/', views.payment_failure, name='payment_failure'),

    # Receipt
    path('donation/<int:donation_id>/receipt/', views.download_receipt, name='download_receipt'),

    # Other pages
    path('find_charities/', views.find_charities, name='find_charities'),
    path('about/', views.about, name='about'),
    path('setup_profile/', views.profile_setup, name='profile_setup'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('search/', views.search_charities, name='search_charities'),
    path("ai-chat/", views.ai_chat, name="ai_chat"),
    path('', views.home, name='home'),
]
