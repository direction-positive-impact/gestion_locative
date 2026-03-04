from django.test import TestCase
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from decimal import Decimal
from datetime import date, timedelta

from core.models import (
    Client, BienImmobilier, UniteLocative, 
    Locataire, Bail, Paiement, Document
)

User = get_user_model()


class ClientModelTest(TestCase):
    """Tests pour le modèle Client"""
    
    def setUp(self):
        self.client = Client.objects.create(
            nom="Test Client",
            email="test@client.com",
            taux_commission=Decimal('8.5')
        )
    
    def test_client_creation(self):
        """Test création d'un client"""
        self.assertEqual(self.client.nom, "Test Client")
        self.assertEqual(self.client.email, "test@client.com")
        self.assertEqual(self.client.taux_commission, Decimal('8.5'))
        self.assertTrue(self.client.actif)
    
    def test_client_str(self):
        """Test représentation string du client"""
        self.assertEqual(str(self.client), "Test Client")
    
    def test_taux_commission_validation(self):
        """Test validation du taux de commission"""
        with self.assertRaises(ValidationError):
            client = Client(
                nom="Test",
                email="test@test.com",
                taux_commission=Decimal('150')  # > 100%
            )
            client.full_clean()


class BienImmobilierModelTest(TestCase):
    """Tests pour le modèle BienImmobilier"""
    
    def setUp(self):
        self.client = Client.objects.create(
            nom="Test Client",
            email="test@client.com"
        )
        self.bien = BienImmobilier.objects.create(
            client=self.client,
            nom="Test Bien",
            type_bien="appartement",
            adresse="123 Test Street",
            ville="Test City",
            code_postal="12345"
        )
    
    def test_bien_creation(self):
        """Test création d'un bien"""
        self.assertEqual(self.bien.nom, "Test Bien")
        self.assertEqual(self.bien.type_bien, "appartement")
        self.assertEqual(self.bien.client, self.client)
        self.assertTrue(self.bien.actif)
    
    def test_bien_str(self):
        """Test représentation string du bien"""
        self.assertEqual(str(self.bien), "Test Bien")


class UniteLocativeModelTest(TestCase):
    """Tests pour le modèle UniteLocative"""
    
    def setUp(self):
        self.client = Client.objects.create(
            nom="Test Client",
            email="test@client.com"
        )
        self.bien = BienImmobilier.objects.create(
            client=self.client,
            nom="Test Bien",
            type_bien="appartement",
            adresse="123 Test Street",
            ville="Test City",
            code_postal="12345"
        )
        self.unite = UniteLocative.objects.create(
            bien=self.bien,
            nom="Appartement 1A",
            surface=Decimal('65.5'),
            nombre_pieces=3,
            loyer_base=Decimal('1200'),
            charges=Decimal('150')
        )
    
    def test_unite_creation(self):
        """Test création d'une unité locative"""
        self.assertEqual(self.unite.nom, "Appartement 1A")
        self.assertEqual(self.unite.surface, Decimal('65.5'))
        self.assertEqual(self.unite.loyer_base, Decimal('1200'))
        self.assertTrue(self.unite.disponible)
    
    def test_loyer_total_property(self):
        """Test propriété loyer_total"""
        self.assertEqual(self.unite.loyer_total, Decimal('1350'))  # 1200 + 150


class LocataireModelTest(TestCase):
    """Tests pour le modèle Locataire"""
    
    def setUp(self):
        self.client = Client.objects.create(
            nom="Test Client",
            email="test@client.com"
        )
        self.locataire = Locataire.objects.create(
            client=self.client,
            nom="Dupont",
            prenom="Jean",
            email="jean.dupont@email.com",
            date_naissance=date(1985, 5, 15)
        )
    
    def test_locataire_creation(self):
        """Test création d'un locataire"""
        self.assertEqual(self.locataire.nom, "Dupont")
        self.assertEqual(self.locataire.prenom, "Jean")
        self.assertEqual(self.locataire.email, "jean.dupont@email.com")
        self.assertTrue(self.locataire.actif)
    
    def test_locataire_str(self):
        """Test représentation string du locataire"""
        self.assertEqual(str(self.locataire), "Jean Dupont")


class BailModelTest(TestCase):
    """Tests pour le modèle Bail"""
    
    def setUp(self):
        self.client = Client.objects.create(
            nom="Test Client",
            email="test@client.com"
        )
        self.bien = BienImmobilier.objects.create(
            client=self.client,
            nom="Test Bien",
            type_bien="appartement",
            adresse="123 Test Street",
            ville="Test City",
            code_postal="12345"
        )
        self.unite = UniteLocative.objects.create(
            bien=self.bien,
            nom="Appartement 1A",
            loyer_base=Decimal('1200'),
            charges=Decimal('150')
        )
        self.locataire = Locataire.objects.create(
            client=self.client,
            nom="Dupont",
            prenom="Jean",
            email="jean.dupont@email.com"
        )
        self.bail = Bail.objects.create(
            locataire=self.locataire,
            unite_locative=self.unite,
            date_debut=date.today(),
            date_fin=date.today() + timedelta(days=365),
            loyer_mensuel=Decimal('1200'),
            charges_mensuelles=Decimal('150')
        )
    
    def test_bail_creation(self):
        """Test création d'un bail"""
        self.assertEqual(self.bail.locataire, self.locataire)
        self.assertEqual(self.bail.unite_locative, self.unite)
        self.assertEqual(self.bail.statut, "actif")
    
    def test_loyer_total_property(self):
        """Test propriété loyer_total"""
        self.assertEqual(self.bail.loyer_total, Decimal('1350'))
    
    def test_est_actif_property(self):
        """Test propriété est_actif"""
        self.assertTrue(self.bail.est_actif)
        
        # Bail expiré
        bail_expire = Bail.objects.create(
            locataire=self.locataire,
            unite_locative=self.unite,
            date_debut=date.today() - timedelta(days=400),
            date_fin=date.today() - timedelta(days=35),
            loyer_mensuel=Decimal('1000')
        )
        self.assertFalse(bail_expire.est_actif)


class PaiementModelTest(TestCase):
    """Tests pour le modèle Paiement"""
    
    def setUp(self):
        self.client = Client.objects.create(
            nom="Test Client",
            email="test@client.com"
        )
        self.bien = BienImmobilier.objects.create(
            client=self.client,
            nom="Test Bien",
            type_bien="appartement",
            adresse="123 Test Street",
            ville="Test City",
            code_postal="12345"
        )
        self.unite = UniteLocative.objects.create(
            bien=self.bien,
            nom="Appartement 1A",
            loyer_base=Decimal('1200'),
            charges=Decimal('150')
        )
        self.locataire = Locataire.objects.create(
            client=self.client,
            nom="Dupont",
            prenom="Jean",
            email="jean.dupont@email.com"
        )
        self.bail = Bail.objects.create(
            locataire=self.locataire,
            unite_locative=self.unite,
            date_debut=date.today(),
            date_fin=date.today() + timedelta(days=365),
            loyer_mensuel=Decimal('1200'),
            charges_mensuelles=Decimal('150')
        )
        self.paiement = Paiement.objects.create(
            bail=self.bail,
            mois_concerne=date.today().replace(day=1),
            montant_attendu=Decimal('1350'),
            date_echeance=date.today() + timedelta(days=5)
        )
    
    def test_paiement_creation(self):
        """Test création d'un paiement"""
        self.assertEqual(self.paiement.bail, self.bail)
        self.assertEqual(self.paiement.montant_attendu, Decimal('1350'))
        self.assertEqual(self.paiement.statut, "en_attente")
    
    def test_montant_restant_property(self):
        """Test propriété montant_restant"""
        self.assertEqual(self.paiement.montant_restant, Decimal('1350'))
        
        # Paiement partiel
        self.paiement.montant_recu = Decimal('1000')
        self.assertEqual(self.paiement.montant_restant, Decimal('350'))
    
    def test_est_en_retard_property(self):
        """Test propriété est_en_retard"""
        # Paiement futur
        self.assertFalse(self.paiement.est_en_retard)
        
        # Paiement en retard
        paiement_retard = Paiement.objects.create(
            bail=self.bail,
            mois_concerne=date.today().replace(day=1) - timedelta(days=30),
            montant_attendu=Decimal('1350'),
            date_echeance=date.today() - timedelta(days=10)
        )
        self.assertTrue(paiement_retard.est_en_retard)


class CustomUserModelTest(TestCase):
    """Tests pour le modèle CustomUser"""
    
    def setUp(self):
        self.client = Client.objects.create(
            nom="Test Client",
            email="test@client.com"
        )
        self.user = User.objects.create_user(
            username="testuser",
            email="test@user.com",
            password="testpass123",
            role="gestionnaire",
            client=self.client
        )
    
    def test_user_creation(self):
        """Test création d'un utilisateur"""
        self.assertEqual(self.user.username, "testuser")
        self.assertEqual(self.user.role, "gestionnaire")
        self.assertEqual(self.user.client, self.client)
        self.assertTrue(self.user.actif)
    
    def test_get_accessible_clients(self):
        """Test méthode get_accessible_clients"""
        # Gestionnaire - accès à son client uniquement
        accessible_clients = self.user.get_accessible_clients()
        self.assertEqual(list(accessible_clients), [self.client])
        
        # Admin - accès à tous les clients
        admin_user = User.objects.create_user(
            username="admin",
            email="admin@test.com",
            password="adminpass123",
            role="admin"
        )
        admin_accessible = admin_user.get_accessible_clients()
        self.assertIn(self.client, admin_accessible)
