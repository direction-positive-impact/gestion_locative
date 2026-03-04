from django.urls import path
from . import views
from . import views_auth

urlpatterns = [
    # Dashboard
    path('', views.dashboard_view, name='dashboard'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('api/dashboard-stats/', views.dashboard_stats_api, name='dashboard_stats_api'),
    
    # Authentification
    path('auth/login/', views_auth.login_view, name='login'),
    path('auth/logout/', views_auth.logout_view, name='logout'),
    path('auth/profile/', views_auth.profile_view, name='profile'),
    path('auth/users/', views_auth.user_list_view, name='user_list'),
    path('auth/users/create/', views_auth.UserCreateView.as_view(), name='user_create'),
    path('auth/users/<int:user_id>/toggle/', views_auth.toggle_user_status, name='toggle_user_status'),
     # Clients
    path('clients/', views.client_list_view, name='client_list'),
    path('clients/create/', views.client_create_view, name='client_create'),
    path('clients/<int:pk>/', views.client_detail_view, name='client_detail'),
    path('clients/<int:pk>/update/', views.client_update_view, name='client_update'),
    path('clients/<int:pk>/delete/', views.client_delete_view, name='client_delete'),

    # Biens immobiliers
    path('biens/', views.bien_list_view, name='bien_list'),
    path('biens/create/', views.bien_create_view, name='bien_create'),
    path('biens/<int:pk>/', views.bien_detail_view, name='bien_detail'),
    path('biens/<int:pk>/update/', views.bien_update_view, name='bien_update'),
    path('biens/<int:pk>/delete/', views.bien_delete_view, name='bien_delete'),

    # Locataires
    path('locataires/', views.locataire_list_view, name='locataire_list'),
    path('locataires/create/', views.locataire_create_view, name='locataire_create'),
    path('locataires/<int:pk>/', views.locataire_detail_view, name='locataire_detail'),
    path('locataires/<int:pk>/update/', views.locataire_update_view, name='locataire_update'),
    path('locataires/<int:pk>/delete/', views.locataire_delete_view, name='locataire_delete'),

    # Baux
    path('baux/', views.bail_list_view, name='bail_list'),
    path('baux/create/', views.bail_create_view, name='bail_create'),
    path('baux/<int:pk>/', views.bail_detail_view, name='bail_detail'),
    path('baux/<int:pk>/update/', views.bail_update_view, name='bail_update'),
    path('baux/<int:pk>/delete/', views.bail_delete_view, name='bail_delete'),

    # Paiements
    path('paiements/', views.paiement_list_view, name='paiement_list'),
    path('paiements/create/', views.paiement_create_view, name='paiement_create'),
    path('paiements/<int:pk>/', views.paiement_detail_view, name='paiement_detail'),
    path('paiements/<int:pk>/update/', views.paiement_update_view, name='paiement_update'),
    path('paiements/<int:pk>/delete/', views.paiement_delete_view, name='paiement_delete'),

    # Documents
    path('documents/', views.document_list_view, name='document_list'),
    path('documents/create/', views.document_create_view, name='document_create'),
    path('documents/<int:pk>/', views.document_detail_view, name='document_detail'),
    path('documents/<int:pk>/update/', views.document_update_view, name='document_update'),
    path('documents/<int:pk>/delete/', views.document_delete_view, name='document_delete'),
    # # Clients
    # path('clients/', views.client_list_view, name='client_list'),
    
    # # Biens immobiliers
    # path('biens/', views.bien_list_view, name='bien_list'),
    
    # # Locataires
    # path('locataires/', views.locataire_list_view, name='locataire_list'),
    # path('locataires/ajouter/', views.locataire_add_view, name='locataire_add'),
    # path('locataires/<int:pk>/modifier/', views.locataire_edit_view, name='locataire_edit'),
    # path('locataires/<int:pk>/supprimer/', views.locataire_delete_view, name='locataire_delete'),
    # path('locataires/<int:pk>/', views.locataire_detail_view, name='locataire_detail'),
    # #biens 
    # path('biens/', views.biens_list, name='biens_list'),
    # path('biens/nouveau/', views.bien_create, name='bien_create'),
    # path('biens/<int:pk>/', views.bien_detail, name='bien_detail'),
    # path('biens/<int:pk>/modifier/', views.bien_update, name='bien_update'),
    # # Baux
    # path('baux/ajouter/', views.bail_add_view, name='bail_add'),
    # path('baux/<int:pk>/modifier/', views.bail_edit_view, name='bail_edit'),
    # path('baux/<int:pk>/supprimer/', views.bail_delete_view, name='bail_delete'),
    # path('baux/<int:pk>/', views.bail_detail_view, name='bail_detail'),

    # # Paiements
    # path('paiements/ajouter/', views.paiement_add_view, name='paiement_add'),
    # path('paiements/<int:pk>/modifier/', views.paiement_edit_view, name='paiement_edit'),
    # path('paiements/<int:pk>/supprimer/', views.paiement_delete_view, name='paiement_delete'),
    # path('paiements/<int:pk>/', views.paiement_detail_view, name='paiement_detail'),

    # # Documents
    # path('documents/ajouter/', views.document_add_view, name='document_add'),
    # path('documents/<int:pk>/modifier/', views.document_edit_view, name='document_edit'),
    # path('documents/<int:pk>/supprimer/', views.document_delete_view, name='document_delete'),
    # path('documents/<int:pk>/', views.document_detail_view, name='document_detail'),

    # # # Baux
    # path('baux/', views.bail_list_view, name='bail_list'),
    
    # # # Paiements
    # path('paiements/', views.paiement_list_view, name='paiement_list'),
    
    # # # Documents
    # path('documents/', views.document_list_view, name='document_list'),
]
