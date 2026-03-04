from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from decimal import Decimal
import uuid


class Client(models.Model):
    """Modèle Client - Entité principale pour le multi-tenant"""
    nom = models.CharField(max_length=200, verbose_name="Nom du client")
    email = models.EmailField(verbose_name="Email de contact")
    telephone = models.CharField(max_length=20, blank=True, verbose_name="Téléphone")
    adresse = models.TextField(blank=True, verbose_name="Adresse")
    siret = models.CharField(max_length=14, blank=True, verbose_name="SIRET")
    actif = models.BooleanField(default=True, verbose_name="Client actif")
    date_creation = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")
    # Paramètres spécifiques au client
    taux_commission = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal('0.00'),
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name="Taux de commission (%)"
    )
    devise = models.CharField(max_length=3, default='EUR', verbose_name="Devise")
    
    class Meta:
        verbose_name = "Client"
        verbose_name_plural = "Clients"
        ordering = ['nom']
    
    def __str__(self):
        return self.nom


class BienImmobilier(models.Model):
    """Modèle Bien Immobilier"""
    TYPE_BIEN_CHOICES = [
        ('appartement', 'Appartement'),
        ('maison', 'Maison'),
        ('studio', 'Studio'),
        ('bureau', 'Bureau'),
        ('commerce', 'Commerce'),
        ('garage', 'Garage'),
        ('autre', 'Autre'),
    ]
    
    client = models.ForeignKey(Client, on_delete=models.CASCADE, verbose_name="Client")
    nom = models.CharField(max_length=200, verbose_name="Nom du bien")
    type_bien = models.CharField(max_length=20, choices=TYPE_BIEN_CHOICES, verbose_name="Type de bien")
    adresse = models.TextField(verbose_name="Adresse complète")
    ville = models.CharField(max_length=100, verbose_name="Ville")
    code_postal = models.CharField(max_length=10, verbose_name="Code postal")
    surface = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True, verbose_name="Surface (m²)")
    nb_pieces = models.PositiveIntegerField(null=True, blank=True, verbose_name="Nombre de pièces")
    
    # Informations financières
    valeur_acquisition = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True,
        verbose_name="Valeur d'acquisition"
    )
    charges_copropriete = models.DecimalField(
        max_digits=8, decimal_places=2, default=Decimal('0.00'),
        verbose_name="Charges de copropriété"
    )
    
    # Métadonnées
    date_acquisition = models.DateField(null=True, blank=True, verbose_name="Date d'acquisition")
    date_creation = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")
    actif = models.BooleanField(default=True, verbose_name="Bien actif")
    
    class Meta:
        verbose_name = "Bien immobilier"
        verbose_name_plural = "Biens immobiliers"
        ordering = ['client', 'nom']
    
    def __str__(self):
        return f"{self.nom} - {self.ville}"


class UniteLocative(models.Model):
    """Modèle Unité Locative - Subdivision d'un bien"""
    bien = models.ForeignKey(BienImmobilier, on_delete=models.CASCADE, related_name='unites', verbose_name="Bien")
    nom = models.CharField(max_length=100, verbose_name="Nom de l'unité")
    surface = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True, verbose_name="Surface (m²)")
    nb_pieces = models.PositiveIntegerField(null=True, blank=True, verbose_name="Nombre de pièces")
    
    # Loyer
    loyer_base = models.DecimalField(max_digits=8, decimal_places=2, verbose_name="Loyer de base")
    charges = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal('0.00'), verbose_name="Charges")
    depot_garantie = models.DecimalField(max_digits=8, decimal_places=2, verbose_name="Dépôt de garantie")
    
    # État
    disponible = models.BooleanField(default=True, verbose_name="Disponible à la location")
    date_creation = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")
    
    class Meta:
        verbose_name = "Unité locative"
        verbose_name_plural = "Unités locatives"
        ordering = ['bien', 'nom']
    
    def __str__(self):
        return f"{self.bien.nom} - {self.nom}"
    
    @property
    def loyer_total(self):
        """Calcul du loyer total (base + charges)"""
        return self.loyer_base + self.charges


class Locataire(models.Model):
    """Modèle Locataire"""
    client = models.ForeignKey(Client, on_delete=models.CASCADE, verbose_name="Client")
    nom = models.CharField(max_length=100, verbose_name="Nom")
    prenom = models.CharField(max_length=100, verbose_name="Prénom")
    email = models.EmailField(blank=True, verbose_name="Email")
    telephone = models.CharField(max_length=20, blank=True, verbose_name="Téléphone")
    
    # Adresse
    adresse = models.TextField(blank=True, verbose_name="Adresse")
    ville = models.CharField(max_length=100, blank=True, verbose_name="Ville")
    code_postal = models.CharField(max_length=10, blank=True, verbose_name="Code postal")
    
    # Informations administratives
    date_naissance = models.DateField(null=True, blank=True, verbose_name="Date de naissance")
    profession = models.CharField(max_length=200, blank=True, verbose_name="Profession")
    revenus_mensuels = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True,
        verbose_name="Revenus mensuels"
    )
    
    # Métadonnées
    date_creation = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")
    actif = models.BooleanField(default=True, verbose_name="Locataire actif")
    
    class Meta:
        verbose_name = "Locataire"
        verbose_name_plural = "Locataires"
        ordering = ['nom', 'prenom']
    
    def __str__(self):
        return f"{self.nom} {self.prenom}"


class Bail(models.Model):
    """Modèle Bail - Contrat de location"""
    TYPE_BAIL_CHOICES = [
        ('habitation', 'Habitation'),
        ('commercial', 'Commercial'),
        ('professionnel', 'Professionnel'),
        ('meuble', 'Meublé'),
    ]
    
    STATUT_CHOICES = [
        ('actif', 'Actif'),
        ('expire', 'Expiré'),
        ('resilie', 'Résilié'),
        ('suspendu', 'Suspendu'),
    ]
    
    # Relations
    unite_locative = models.ForeignKey(UniteLocative, on_delete=models.CASCADE, verbose_name="Unité locative")
    locataire = models.ForeignKey(Locataire, on_delete=models.CASCADE, verbose_name="Locataire")
    
    # Informations du bail
    type_bail = models.CharField(max_length=20, choices=TYPE_BAIL_CHOICES, verbose_name="Type de bail")
    date_debut = models.DateField(verbose_name="Date de début")
    date_fin = models.DateField(verbose_name="Date de fin")
    duree_mois = models.PositiveIntegerField(verbose_name="Durée en mois")
    
    # Conditions financières
    loyer_mensuel = models.DecimalField(max_digits=8, decimal_places=2, verbose_name="Loyer mensuel")
    charges_mensuelles = models.DecimalField(
        max_digits=8, decimal_places=2, default=Decimal('0.00'),
        verbose_name="Charges mensuelles"
    )
    depot_garantie = models.DecimalField(max_digits=8, decimal_places=2, verbose_name="Dépôt de garantie")
    
    # Révision du loyer
    indice_reference = models.CharField(max_length=10, default='IRL', verbose_name="Indice de référence")
    date_revision = models.DateField(null=True, blank=True, verbose_name="Date de révision")
    
    # État
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='actif', verbose_name="Statut")
    date_creation = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")
    
    class Meta:
        verbose_name = "Bail"
        verbose_name_plural = "Baux"
        ordering = ['-date_debut']
    
    def __str__(self):
        return f"Bail {self.locataire} - {self.unite_locative}"
    
    @property
    def loyer_total(self):
        """Calcul du loyer total (loyer + charges)"""
        return self.loyer_mensuel + self.charges_mensuelles
    
    @property
    def est_actif(self):
        """Vérifie si le bail est encore actif"""
        return self.statut == 'actif' and self.date_fin >= timezone.now().date()


from django.db.models import F, ExpressionWrapper, DecimalField

class PaiementManager(models.Manager):
    def with_montant_restant(self):
        """Ajoute le champ calculé 'montant_restant' utilisable en requêtes"""
        return self.get_queryset().annotate(
            montant_restant=ExpressionWrapper(
                F('montant_attendu') - F('montant_recu'),
                output_field=DecimalField(max_digits=8, decimal_places=2)
            )
        )

class Paiement(models.Model):
    """Modèle Paiement - Enregistrement des paiements de loyer"""
    TYPE_PAIEMENT_CHOICES = [
        ('virement', 'Virement bancaire'),
        ('cheque', 'Chèque'),
        ('especes', 'Espèces'),
        ('prelevement', 'Prélèvement automatique'),
        ('autre', 'Autre'),
    ]
    
    STATUT_CHOICES = [
        ('en_attente', 'En attente'),
        ('recu', 'Reçu'),
        ('en_retard', 'En retard'),
        ('partiel', 'Partiel'),
        ('annule', 'Annulé'),
    ]
    
    bail = models.ForeignKey(Bail, on_delete=models.CASCADE, verbose_name="Bail")
    mois_concerne = models.DateField(verbose_name="Mois concerné")
    montant_attendu = models.DecimalField(max_digits=15, decimal_places=2, verbose_name="Montant attendu")
    montant_recu = models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal('0.00'),
        verbose_name="Montant reçu"
    )
    
    date_echeance = models.DateField(verbose_name="Date d'échéance")
    date_paiement = models.DateField(null=True, blank=True, verbose_name="Date de paiement")
    type_paiement = models.CharField(
        max_length=20, choices=TYPE_PAIEMENT_CHOICES, blank=True,
        verbose_name="Type de paiement"
    )
    reference = models.CharField(max_length=100, blank=True, verbose_name="Référence")
    
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='en_attente', verbose_name="Statut")
    notes = models.TextField(blank=True, verbose_name="Notes")
    
    date_creation = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")
    date_modification = models.DateTimeField(auto_now=True, verbose_name="Date de modification")
    
    objects = PaiementManager()  # Manager personnalisé
    
    class Meta:
        verbose_name = "Paiement"
        verbose_name_plural = "Paiements"
        ordering = ['-mois_concerne', '-date_echeance']
        unique_together = ['bail', 'mois_concerne']
    
    def __str__(self):
        return f"Paiement {self.bail.locataire} - {self.mois_concerne.strftime('%m/%Y')}"
    
    @property
    def est_en_retard(self):
        return (self.statut in ['en_attente', 'partiel'] and 
                self.date_echeance < timezone.now().date())
    
    @property
    def montant_restant_python(self):
        """Version Python (utilisable dans le code, pas en DB)"""
        return self.montant_attendu - self.montant_recu



class Document(models.Model):
    """Modèle Document - Gestion électronique des documents"""
    TYPE_DOCUMENT_CHOICES = [
        ('bail', 'Contrat de bail'),
        ('assurance', 'Assurance habitation'),
        ('etat_lieux', 'État des lieux'),
        ('quittance', 'Quittance de loyer'),
        ('facture', 'Facture'),
        ('courrier', 'Courrier'),
        ('autre', 'Autre'),
    ]
    
    # Relations (polymorphe - peut être lié à différents objets)
    client = models.ForeignKey(Client, on_delete=models.CASCADE, verbose_name="Client")
    bail = models.ForeignKey(Bail, on_delete=models.CASCADE, null=True, blank=True, verbose_name="Bail")
    locataire = models.ForeignKey(Locataire, on_delete=models.CASCADE, null=True, blank=True, verbose_name="Locataire")
    bien = models.ForeignKey(BienImmobilier, on_delete=models.CASCADE, null=True, blank=True, verbose_name="Bien")
    
    # Informations du document
    nom = models.CharField(max_length=200, verbose_name="Nom du document")
    type_document = models.CharField(max_length=20, choices=TYPE_DOCUMENT_CHOICES, verbose_name="Type de document")
    fichier = models.FileField(upload_to='documents/%Y/%m/', verbose_name="Fichier")
    
    # Dates importantes
    date_document = models.DateField(verbose_name="Date du document")
    date_expiration = models.DateField(null=True, blank=True, verbose_name="Date d'expiration")
    
    # Métadonnées
    description = models.TextField(blank=True, verbose_name="Description")
    taille_fichier = models.PositiveIntegerField(null=True, blank=True, verbose_name="Taille du fichier (bytes)")
    date_upload = models.DateTimeField(auto_now_add=True, verbose_name="Date d'upload")
    
    class Meta:
        verbose_name = "Document"
        verbose_name_plural = "Documents"
        ordering = ['-date_upload']
    
    def __str__(self):
        return f"{self.nom} ({self.type_document})"
    
    @property
    def est_expire(self):
        """Vérifie si le document est expiré"""
        return (self.date_expiration and 
                self.date_expiration < timezone.now().date())
    
    def save(self, *args, **kwargs):
        """Override save pour calculer la taille du fichier"""
        if self.fichier:
            self.taille_fichier = self.fichier.size
        super().save(*args, **kwargs)


# Import des modèles d'authentification
from .models_auth import CustomUser, UserProfile, create_default_groups
