from django.contrib import admin
from .models import (
    Client, BienImmobilier, UniteLocative, 
    Locataire, Bail, Paiement, Document
)


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ['nom', 'email', 'telephone', 'actif', 'date_creation']
    list_filter = ['actif', 'date_creation']
    search_fields = ['nom', 'email', 'siret']
    ordering = ['nom']


@admin.register(BienImmobilier)
class BienImmobilierAdmin(admin.ModelAdmin):
    list_display = ['nom', 'client', 'type_bien', 'ville', 'surface', 'actif']
    list_filter = ['client', 'type_bien', 'ville', 'actif']
    search_fields = ['nom', 'adresse', 'ville']
    ordering = ['client', 'nom']


class UniteLocativeInline(admin.TabularInline):
    model = UniteLocative
    extra = 1


@admin.register(UniteLocative)
class UniteLocativeAdmin(admin.ModelAdmin):
    list_display = ['nom', 'bien', 'loyer_base', 'charges', 'disponible']
    list_filter = ['bien__client', 'disponible']
    search_fields = ['nom', 'bien__nom']
    ordering = ['bien', 'nom']


@admin.register(Locataire)
class LocataireAdmin(admin.ModelAdmin):
    list_display = ['nom', 'prenom', 'client', 'email', 'telephone', 'actif']
    list_filter = ['client', 'actif', 'date_creation']
    search_fields = ['nom', 'prenom', 'email']
    ordering = ['nom', 'prenom']


@admin.register(Bail)
class BailAdmin(admin.ModelAdmin):
    list_display = [
        'locataire', 'unite_locative', 'type_bail', 
        'date_debut', 'date_fin', 'loyer_mensuel', 'statut'
    ]
    list_filter = ['type_bail', 'statut', 'date_debut', 'unite_locative__bien__client']
    search_fields = ['locataire__nom', 'locataire__prenom', 'unite_locative__nom']
    ordering = ['-date_debut']
    date_hierarchy = 'date_debut'


@admin.register(Paiement)
class PaiementAdmin(admin.ModelAdmin):
    list_display = [
        'bail', 'mois_concerne', 'montant_attendu', 
        'montant_recu', 'statut', 'date_echeance'
    ]
    list_filter = ['statut', 'type_paiement', 'date_echeance', 'bail__unite_locative__bien__client']
    search_fields = ['bail__locataire__nom', 'bail__locataire__prenom', 'reference']
    ordering = ['-mois_concerne']
    date_hierarchy = 'mois_concerne'


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = [
        'nom', 'type_document', 'client', 'date_document', 
        'date_expiration', 'taille_fichier'
    ]
    list_filter = ['type_document', 'client', 'date_document']
    search_fields = ['nom', 'description']
    ordering = ['-date_upload']
    date_hierarchy = 'date_document'


# Personnalisation de l'admin
admin.site.site_header = "Gestion Locative - Administration"
admin.site.site_title = "Gestion Locative"
admin.site.index_title = "Tableau de bord administrateur"

# Import des modèles d'authentification
from .models_auth import CustomUser, UserProfile
from .forms import CustomUserCreationForm, CustomUserChangeForm


@admin.register(CustomUser)
class CustomUserAdmin(admin.ModelAdmin):
    add_form = CustomUserCreationForm
    form = CustomUserChangeForm
    model = CustomUser
    
    list_display = ['username', 'email', 'first_name', 'last_name', 'role', 'client', 'actif', 'date_joined']
    list_filter = ['role', 'actif', 'is_staff', 'client', 'date_joined']
    search_fields = ['username', 'email', 'first_name', 'last_name']
    ordering = ['username']
    
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('Informations personnelles', {'fields': ('first_name', 'last_name', 'email', 'telephone')}),
        ('Permissions', {'fields': ('role', 'client', 'actif', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Dates importantes', {'fields': ('last_login', 'date_joined', 'date_derniere_connexion')}),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'email', 'first_name', 'last_name', 'telephone', 'role', 'client', 'password1', 'password2'),
        }),
    )


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'theme', 'langue', 'notifications_email', 'notifications_dashboard']
    list_filter = ['theme', 'langue', 'notifications_email', 'notifications_dashboard']
    search_fields = ['user__username', 'user__email']
    ordering = ['user__username']
