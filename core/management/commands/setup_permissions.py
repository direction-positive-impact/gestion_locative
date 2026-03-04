from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from core.models import Client, BienImmobilier, UniteLocative, Locataire, Bail, Paiement, Document
from core.models_auth import CustomUser


class Command(BaseCommand):
    help = 'Initialise les groupes, permissions et utilisateurs par défaut'
    
    def handle(self, *args, **options):
        self.stdout.write('Initialisation des groupes, permissions et utilisateurs...')
        
        # Créer les groupes
        self.create_groups()
        
        # Créer les utilisateurs
        self.create_users()
        
        self.stdout.write(
            self.style.SUCCESS('Groupes, permissions et utilisateurs créés avec succès!')
        )
    
    def create_groups(self):
        """Crée les groupes avec leurs permissions"""
        
        # Supprimer les groupes existants pour recommencer
        Group.objects.filter(name__in=['Administrateurs', 'Gestionnaires', 'Propriétaires']).delete()
        
        # Groupe Administrateurs
        self.admin_group = Group.objects.create(name='Administrateurs')
        
        # Groupe Gestionnaires
        self.gestionnaire_group = Group.objects.create(name='Gestionnaires')
        gestionnaire_permissions = []
        
        models_list = [Client, BienImmobilier, UniteLocative, Locataire, Bail, Paiement, Document]
        
        for model in models_list:
            content_type = ContentType.objects.get_for_model(model)
            perms = Permission.objects.filter(content_type=content_type)
            gestionnaire_permissions.extend(perms)
        
        self.gestionnaire_group.permissions.set(gestionnaire_permissions)
        
        # Groupe Propriétaires
        self.proprietaire_group = Group.objects.create(name='Propriétaires')
        proprietaire_permissions = []
        
        models_list_proprietaire = [BienImmobilier, UniteLocative, Locataire, Bail, Paiement, Document]
        
        for model in models_list_proprietaire:
            content_type = ContentType.objects.get_for_model(model)
            view_perms = Permission.objects.filter(
                content_type=content_type,
                codename__startswith='view_'
            )
            proprietaire_permissions.extend(view_perms)
        
        self.proprietaire_group.permissions.set(proprietaire_permissions)
    
    def create_users(self):
        """Crée les utilisateurs par défaut et les rattache aux groupes"""
        
        # Admin
        if not CustomUser.objects.filter(username='admin').exists():
            admin_user = CustomUser.objects.create_superuser(
                username='admin',
                password='admin123',
                email='admin@example.com'
            )
            admin_user.groups.add(self.admin_group)
            self.stdout.write('Utilisateur admin créé')
        
        # Gestionnaire
        if not CustomUser.objects.filter(username='gestionnaire1').exists():
            gestionnaire_user = CustomUser.objects.create_user(
                username='gestionnaire1',
                password='gestionnaire123',
                email='gestionnaire@example.com'
            )
            gestionnaire_user.groups.add(self.gestionnaire_group)
            self.stdout.write('Utilisateur gestionnaire1 créé')
        
        # Propriétaire
        if not CustomUser.objects.filter(username='proprietaire1').exists():
            proprietaire_user = CustomUser.objects.create_user(
                username='proprietaire1',
                password='proprietaire123',
                email='proprietaire@example.com'
            )
            proprietaire_user.groups.add(self.proprietaire_group)
            self.stdout.write('Utilisateur proprietaire1 créé')
