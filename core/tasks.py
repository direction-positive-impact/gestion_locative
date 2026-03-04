from celery import shared_task
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings
from datetime import datetime, timedelta
from decimal import Decimal
import logging

from .models import Bail, Paiement, Client, Document

logger = logging.getLogger(__name__)


@shared_task
def generer_loyers_mensuels():
    """Génère automatiquement les loyers pour le mois en cours"""
    mois_actuel = timezone.now().date().replace(day=1)
    
    # Récupérer tous les baux actifs
    baux_actifs = Bail.objects.filter(
        statut='actif',
        date_debut__lte=mois_actuel,
        date_fin__gte=mois_actuel
    )
    
    loyers_crees = 0
    
    for bail in baux_actifs:
        # Vérifier si le paiement n'existe pas déjà
        paiement_existant = Paiement.objects.filter(
            bail=bail,
            mois_concerne=mois_actuel
        ).exists()
        
        if not paiement_existant:
            # Créer le paiement
            paiement = Paiement.objects.create(
                bail=bail,
                mois_concerne=mois_actuel,
                montant_attendu=bail.loyer_total,
                date_echeance=mois_actuel.replace(day=5),  # Échéance le 5 du mois
                statut='en_attente'
            )
            loyers_crees += 1
            
            logger.info(f"Loyer créé pour {bail.locataire} - {bail.unite_locative}")
    
    logger.info(f"Génération terminée: {loyers_crees} loyers créés")
    return f"{loyers_crees} loyers générés pour {mois_actuel.strftime('%m/%Y')}"


@shared_task
def detecter_impayes():
    """Détecte les impayés et met à jour les statuts"""
    date_limite = timezone.now().date()
    
    # Paiements en retard
    paiements_retard = Paiement.objects.filter(
        statut='en_attente',
        date_echeance__lt=date_limite
    )
    
    impayes_detectes = 0
    
    for paiement in paiements_retard:
        paiement.statut = 'en_retard'
        paiement.save()
        impayes_detectes += 1
        
        logger.warning(f"Impayé détecté: {paiement.bail.locataire} - {paiement.mois_concerne}")
    
    logger.info(f"Détection terminée: {impayes_detectes} impayés détectés")
    return f"{impayes_detectes} impayés détectés"


@shared_task
def envoyer_relances_impayes():
    """Envoie des relances par email pour les impayés"""
    paiements_en_retard = Paiement.objects.filter(
        statut='en_retard'
    ).select_related('bail__locataire', 'bail__unite_locative__bien')
    
    relances_envoyees = 0
    
    for paiement in paiements_en_retard:
        locataire = paiement.bail.locataire
        
        if locataire.email:
            try:
                # Préparer le contenu de l'email
                sujet = f"Relance de paiement - Loyer {paiement.mois_concerne.strftime('%m/%Y')}"
                
                message = f"""
Bonjour {locataire.prenom} {locataire.nom},

Nous vous informons qu'un retard de paiement a été constaté pour votre loyer.

Détails:
- Bien: {paiement.bail.unite_locative.bien.nom}
- Unité: {paiement.bail.unite_locative.nom}
- Mois concerné: {paiement.mois_concerne.strftime('%B %Y')}
- Montant dû: {paiement.montant_attendu}€
- Date d'échéance: {paiement.date_echeance.strftime('%d/%m/%Y')}

Merci de régulariser votre situation dans les plus brefs délais.

Cordialement,
L'équipe de gestion locative
                """
                
                # Envoyer l'email
                send_mail(
                    sujet,
                    message,
                    settings.EMAIL_HOST_USER,
                    [locataire.email],
                    fail_silently=False,
                )
                
                relances_envoyees += 1
                logger.info(f"Relance envoyée à {locataire.email}")
                
            except Exception as e:
                logger.error(f"Erreur envoi relance à {locataire.email}: {str(e)}")
    
    logger.info(f"Relances terminées: {relances_envoyees} emails envoyés")
    return f"{relances_envoyees} relances envoyées"


@shared_task
def verifier_documents_expires():
    """Vérifie les documents expirés et envoie des notifications"""
    date_limite = timezone.now().date() + timedelta(days=30)  # 30 jours d'avance
    
    documents_expirants = Document.objects.filter(
        date_expiration__lte=date_limite,
        date_expiration__gte=timezone.now().date()
    ).select_related('client')
    
    notifications_envoyees = 0
    
    # Grouper par client
    clients_notifies = {}
    
    for document in documents_expirants:
        client = document.client
        
        if client.id not in clients_notifies:
            clients_notifies[client.id] = {
                'client': client,
                'documents': []
            }
        
        clients_notifies[client.id]['documents'].append(document)
    
    # Envoyer une notification par client
    for client_data in clients_notifies.values():
        client = client_data['client']
        documents = client_data['documents']
        
        try:
            # Préparer le contenu de l'email
            sujet = f"Documents expirant prochainement - {client.nom}"
            
            liste_documents = "\n".join([
                f"- {doc.nom} ({doc.get_type_document_display()}) - Expire le {doc.date_expiration.strftime('%d/%m/%Y')}"
                for doc in documents
            ])
            
            message = f"""
Bonjour,

Les documents suivants vont expirer prochainement pour le client {client.nom}:

{liste_documents}

Merci de renouveler ces documents avant leur expiration.

Cordialement,
L'équipe de gestion locative
            """
            
            # Envoyer l'email
            send_mail(
                sujet,
                message,
                settings.EMAIL_HOST_USER,
                [client.email],
                fail_silently=False,
            )
            
            notifications_envoyees += 1
            logger.info(f"Notification documents expirés envoyée à {client.email}")
            
        except Exception as e:
            logger.error(f"Erreur envoi notification à {client.email}: {str(e)}")
    
    logger.info(f"Vérification terminée: {notifications_envoyees} notifications envoyées")
    return f"{notifications_envoyees} notifications de documents expirés envoyées"


@shared_task
def generer_quittances_loyer(paiement_id):
    """Génère une quittance de loyer pour un paiement donné"""
    try:
        paiement = Paiement.objects.get(id=paiement_id)
        
        # Ici on pourrait utiliser ReportLab pour générer un PDF
        # Pour l'instant, on simule la génération
        
        logger.info(f"Quittance générée pour le paiement {paiement_id}")
        return f"Quittance générée pour {paiement.bail.locataire}"
        
    except Paiement.DoesNotExist:
        logger.error(f"Paiement {paiement_id} non trouvé")
        return f"Erreur: Paiement {paiement_id} non trouvé"


@shared_task
def calculer_statistiques_mensuelles():
    """Calcule les statistiques mensuelles pour tous les clients"""
    mois_actuel = timezone.now().date().replace(day=1)
    
    clients = Client.objects.filter(actif=True)
    
    for client in clients:
        # Calculer les revenus du mois
        revenus_mois = Paiement.objects.filter(
            bail__unite_locative__bien__client=client,
            mois_concerne=mois_actuel,
            statut='recu'
        ).aggregate(total=models.Sum('montant_recu'))['total'] or Decimal('0')
        
        # Calculer les impayés
        impayes = Paiement.objects.filter(
            bail__unite_locative__bien__client=client,
            statut__in=['en_retard', 'partiel'],
            date_echeance__lt=timezone.now().date()
        ).aggregate(total=models.Sum('montant_restant'))['total'] or Decimal('0')
        
        # Taux d'occupation
        total_unites = client.bienimmobilier_set.aggregate(
            total=models.Count('unites')
        )['total'] or 0
        
        unites_occupees = client.bienimmobilier_set.aggregate(
            occupees=models.Count('unites', filter=models.Q(unites__disponible=False))
        )['occupees'] or 0
        
        taux_occupation = (unites_occupees / total_unites * 100) if total_unites > 0 else 0
        
        logger.info(f"Statistiques {client.nom}: Revenus {revenus_mois}€, Impayés {impayes}€, Occupation {taux_occupation:.1f}%")
    
    return f"Statistiques calculées pour {clients.count()} clients"


# Tâches périodiques configurées dans settings.py avec django-celery-beat
# CELERY_BEAT_SCHEDULE = {
#     'generer-loyers-mensuels': {
#         'task': 'core.tasks.generer_loyers_mensuels',
#         'schedule': crontab(day_of_month=1, hour=6, minute=0),  # 1er du mois à 6h
#     },
#     'detecter-impayes': {
#         'task': 'core.tasks.detecter_impayes',
#         'schedule': crontab(hour=8, minute=0),  # Tous les jours à 8h
#     },
#     'relances-impayes': {
#         'task': 'core.tasks.envoyer_relances_impayes',
#         'schedule': crontab(day_of_week=1, hour=9, minute=0),  # Lundi à 9h
#     },
#     'verifier-documents-expires': {
#         'task': 'core.tasks.verifier_documents_expires',
#         'schedule': crontab(day_of_week=1, hour=10, minute=0),  # Lundi à 10h
#     },
#     'statistiques-mensuelles': {
#         'task': 'core.tasks.calculer_statistiques_mensuelles',
#         'schedule': crontab(day_of_month=1, hour=7, minute=0),  # 1er du mois à 7h
#     },
# }
