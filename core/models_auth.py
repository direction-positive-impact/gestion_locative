from django.contrib.auth.models import AbstractUser, Group, Permission
from django.db import models
from django.contrib.contenttypes.models import ContentType


class CustomUser(AbstractUser):
    """Modèle User personnalisé avec rôles et client associé"""
    ROLE_CHOICES = [
        ('admin', 'Administrateur'),
        ('gestionnaire', 'Gestionnaire'),
        ('proprietaire', 'Propriétaire'),
    ]
    
    # Informations supplémentaires
    telephone = models.CharField(max_length=20, blank=True, verbose_name="Téléphone")
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='proprietaire', verbose_name="Rôle")
    
    # Relation avec le client (pour les gestionnaires et propriétaires)
    client = models.ForeignKey(
        'Client', on_delete=models.CASCADE, null=True, blank=True,
        verbose_name="Client associé"
    )
    
    # Métadonnées
    date_derniere_connexion = models.DateTimeField(null=True, blank=True, verbose_name="Dernière connexion")
    actif = models.BooleanField(default=True, verbose_name="Utilisateur actif")
    
    class Meta:
        verbose_name = "Utilisateur"
        verbose_name_plural = "Utilisateurs"
        ordering = ['username']
    
    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"
    
    def save(self, *args, **kwargs):
        """Override save pour assigner automatiquement les groupes selon le rôle"""
        # Éviter la récursion en vérifiant si on est déjà en train de sauvegarder
        if not hasattr(self, '_saving'):
            self._saving = True
            super().save(*args, **kwargs)
            self.assign_role_permissions()
            delattr(self, '_saving')
        else:
            super().save(*args, **kwargs)
    
    def assign_role_permissions(self):
        """Assigne les permissions selon le rôle"""
        # Supprimer tous les groupes existants
        self.groups.clear()
        
        # Assigner le groupe selon le rôle
        if self.role == 'admin':
            group, created = Group.objects.get_or_create(name='Administrateurs')
            self.groups.add(group)
            self.is_staff = True
            self.is_superuser = True
        elif self.role == 'gestionnaire':
            group, created = Group.objects.get_or_create(name='Gestionnaires')
            self.groups.add(group)
            self.is_staff = True
            self.is_superuser = False
        elif self.role == 'proprietaire':
            group, created = Group.objects.get_or_create(name='Propriétaires')
            self.groups.add(group)
            self.is_staff = False
            self.is_superuser = False
        
        # Utiliser update pour éviter la récursion
        CustomUser.objects.filter(pk=self.pk).update(
            is_staff=self.is_staff,
            is_superuser=self.is_superuser
        )
    
    def has_client_access(self, client):
        """Vérifie si l'utilisateur a accès aux données d'un client"""
        if self.role == 'admin':
            return True
        return self.client == client
    
    def get_accessible_clients(self):
        """Retourne les clients accessibles selon le rôle"""
        from .models import Client
        
        if self.role == 'admin':
            return Client.objects.all()
        elif self.client:
            return Client.objects.filter(id=self.client.id)
        else:
            return Client.objects.none()


def create_default_groups():
    """Crée les groupes par défaut avec leurs permissions"""
    from django.contrib.contenttypes.models import ContentType
    from .models import Client, BienImmobilier, UniteLocative, Locataire, Bail, Paiement, Document
    
    # Permissions pour les Administrateurs (accès complet)
    admin_group, created = Group.objects.get_or_create(name='Administrateurs')
    if created:
        # Les admins ont toutes les permissions via is_superuser
        pass
    
    # Permissions pour les Gestionnaires
    gestionnaire_group, created = Group.objects.get_or_create(name='Gestionnaires')
    if created:
        models_list = [Client, BienImmobilier, UniteLocative, Locataire, Bail, Paiement, Document]
        permissions = []
        
        for model in models_list:
            content_type = ContentType.objects.get_for_model(model)
            # Permissions CRUD pour tous les modèles
            perms = Permission.objects.filter(content_type=content_type)
            permissions.extend(perms)
        
        gestionnaire_group.permissions.set(permissions)
    
    # Permissions pour les Propriétaires (lecture seule principalement)
    proprietaire_group, created = Group.objects.get_or_create(name='Propriétaires')
    if created:
        models_list = [BienImmobilier, UniteLocative, Locataire, Bail, Paiement, Document]
        permissions = []
        
        for model in models_list:
            content_type = ContentType.objects.get_for_model(model)
            # Seulement les permissions de lecture
            view_perm = Permission.objects.filter(
                content_type=content_type,
                codename__startswith='view_'
            )
            permissions.extend(view_perm)
        
        proprietaire_group.permissions.set(permissions)


class UserProfile(models.Model):
    """Profil utilisateur étendu"""
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='profile')
    
    # Préférences
    theme = models.CharField(
        max_length=20, 
        choices=[('light', 'Clair'), ('dark', 'Sombre')], 
        default='light',
        verbose_name="Thème"
    )
    langue = models.CharField(
        max_length=5, 
        choices=[('fr', 'Français'), ('en', 'English')], 
        default='fr',
        verbose_name="Langue"
    )
    
    # Notifications
    notifications_email = models.BooleanField(default=True, verbose_name="Notifications par email")
    notifications_dashboard = models.BooleanField(default=True, verbose_name="Notifications dashboard")
    
    # Dashboard
    dashboard_widgets = models.JSONField(
        default=list, 
        blank=True,
        verbose_name="Configuration des widgets du dashboard"
    )
    
    class Meta:
        verbose_name = "Profil utilisateur"
        verbose_name_plural = "Profils utilisateurs"
    
    def __str__(self):
        return f"Profil de {self.user.username}"


# Signal pour créer automatiquement le profil
from django.db.models.signals import post_save
from django.dispatch import receiver

@receiver(post_save, sender=CustomUser)
def create_user_profile(sender, instance, created, **kwargs):
    """Crée automatiquement un profil lors de la création d'un utilisateur"""
    if created:
        UserProfile.objects.create(user=instance)

