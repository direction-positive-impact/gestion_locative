from django.core.mail import send_mail, EmailMultiAlternatives
from django.template.loader import render_to_string
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
import logging

logger = logging.getLogger(__name__)


class NotificationManager:
    """Gestionnaire centralisé des notifications"""
    
    @staticmethod
    def envoyer_notification_email(destinataire, sujet, template_text, template_html=None, context=None):
        """Envoie une notification par email"""
        try:
            if context is None:
                context = {}
            
            # Rendu du template texte
            message_text = render_to_string(template_text, context)
            
            if template_html:
                # Email avec version HTML
                message_html = render_to_string(template_html, context)
                
                email = EmailMultiAlternatives(
                    sujet,
                    message_text,
                    settings.EMAIL_HOST_USER,
                    [destinataire]
                )
                email.attach_alternative(message_html, "text/html")
                email.send()
            else:
                # Email texte simple
                send_mail(
                    sujet,
                    message_text,
                    settings.EMAIL_HOST_USER,
                    [destinataire],
                    fail_silently=False,
                )
            
            logger.info(f"Email envoyé à {destinataire}: {sujet}")
            return True
            
        except Exception as e:
            logger.error(f"Erreur envoi email à {destinataire}: {str(e)}")
            return False
    
    @staticmethod
    def notifier_nouveau_locataire(locataire, bail):
        """Notification pour un nouveau locataire"""
        context = {
            'locataire': locataire,
            'bail': bail,
            'bien': bail.unite_locative.bien,
            'unite': bail.unite_locative,
        }
        
        return NotificationManager.envoyer_notification_email(
            locataire.email,
            f"Bienvenue - Votre nouveau logement",
            'emails/nouveau_locataire.txt',
            'emails/nouveau_locataire.html',
            context
        )
    
    @staticmethod
    def notifier_echeance_loyer(paiement):
        """Notification d'échéance de loyer"""
        context = {
            'paiement': paiement,
            'locataire': paiement.bail.locataire,
            'bail': paiement.bail,
            'bien': paiement.bail.unite_locative.bien,
        }
        
        return NotificationManager.envoyer_notification_email(
            paiement.bail.locataire.email,
            f"Échéance de loyer - {paiement.mois_concerne.strftime('%B %Y')}",
            'emails/echeance_loyer.txt',
            'emails/echeance_loyer.html',
            context
        )
    
    @staticmethod
    def notifier_impaye(paiement):
        """Notification d'impayé"""
        context = {
            'paiement': paiement,
            'locataire': paiement.bail.locataire,
            'bail': paiement.bail,
            'jours_retard': (timezone.now().date() - paiement.date_echeance).days,
        }
        
        return NotificationManager.envoyer_notification_email(
            paiement.bail.locataire.email,
            f"Relance de paiement - Loyer en retard",
            'emails/relance_impaye.txt',
            'emails/relance_impaye.html',
            context
        )
    
    @staticmethod
    def notifier_document_expire(document):
        """Notification de document expiré"""
        context = {
            'document': document,
            'client': document.client,
            'jours_avant_expiration': (document.date_expiration - timezone.now().date()).days,
        }
        
        return NotificationManager.envoyer_notification_email(
            document.client.email,
            f"Document expirant - {document.nom}",
            'emails/document_expire.txt',
            'emails/document_expire.html',
            context
        )
    
    @staticmethod
    def notifier_fin_bail(bail):
        """Notification de fin de bail"""
        context = {
            'bail': bail,
            'locataire': bail.locataire,
            'bien': bail.unite_locative.bien,
            'jours_avant_fin': (bail.date_fin - timezone.now().date()).days,
        }
        
        # Notification au locataire
        NotificationManager.envoyer_notification_email(
            bail.locataire.email,
            f"Fin de bail prochaine - {bail.unite_locative.bien.nom}",
            'emails/fin_bail_locataire.txt',
            'emails/fin_bail_locataire.html',
            context
        )
        
        # Notification au gestionnaire
        return NotificationManager.envoyer_notification_email(
            bail.unite_locative.bien.client.email,
            f"Fin de bail prochaine - {bail.locataire}",
            'emails/fin_bail_gestionnaire.txt',
            'emails/fin_bail_gestionnaire.html',
            context
        )


class DocumentManager:
    """Gestionnaire des documents"""
    
    @staticmethod
    def verifier_documents_expires():
        """Vérifie et notifie les documents expirés"""
        from .models import Document
        
        # Documents expirant dans les 30 jours
        date_limite = timezone.now().date() + timedelta(days=30)
        
        documents_expirants = Document.objects.filter(
            date_expiration__lte=date_limite,
            date_expiration__gte=timezone.now().date()
        )
        
        notifications_envoyees = 0
        
        for document in documents_expirants:
            if NotificationManager.notifier_document_expire(document):
                notifications_envoyees += 1
        
        return notifications_envoyees
    
    @staticmethod
    def archiver_document(document):
        """Archive un document (déplacement vers dossier archive)"""
        # Ici on pourrait implémenter l'archivage physique
        logger.info(f"Document archivé: {document.nom}")
        return True
    
    @staticmethod
    def generer_rapport_documents(client):
        """Génère un rapport des documents pour un client"""
        from .models import Document
        
        documents = Document.objects.filter(client=client).order_by('type_document', 'date_document')
        
        rapport = {
            'client': client,
            'total_documents': documents.count(),
            'par_type': {},
            'expires': documents.filter(date_expiration__lt=timezone.now().date()).count(),
            'expirant_bientot': documents.filter(
                date_expiration__lte=timezone.now().date() + timedelta(days=30),
                date_expiration__gte=timezone.now().date()
            ).count(),
        }
        
        # Grouper par type
        for doc in documents:
            type_doc = doc.get_type_document_display()
            if type_doc not in rapport['par_type']:
                rapport['par_type'][type_doc] = 0
            rapport['par_type'][type_doc] += 1
        
        return rapport


class AlerteManager:
    """Gestionnaire des alertes système"""
    
    @staticmethod
    def verifier_alertes_systeme():
        """Vérifie toutes les alertes système"""
        from .models import Bail, Paiement, Document
        
        alertes = []
        
        # Baux expirant dans les 60 jours
        date_limite_bail = timezone.now().date() + timedelta(days=60)
        baux_expirants = Bail.objects.filter(
            statut='actif',
            date_fin__lte=date_limite_bail
        ).count()
        
        if baux_expirants > 0:
            alertes.append({
                'type': 'warning',
                'message': f"{baux_expirants} bail(x) expire(nt) dans les 60 jours",
                'count': baux_expirants
            })
        
        # Impayés
        impayes = Paiement.objects.filter(
            statut__in=['en_retard', 'partiel'],
            date_echeance__lt=timezone.now().date()
        ).count()
        
        if impayes > 0:
            alertes.append({
                'type': 'danger',
                'message': f"{impayes} paiement(s) en retard",
                'count': impayes
            })
        
        # Documents expirés
        documents_expires = Document.objects.filter(
            date_expiration__lt=timezone.now().date()
        ).count()
        
        if documents_expires > 0:
            alertes.append({
                'type': 'warning',
                'message': f"{documents_expires} document(s) expiré(s)",
                'count': documents_expires
            })
        
        return alertes
    
    @staticmethod
    def generer_rapport_alertes():
        """Génère un rapport complet des alertes"""
        alertes = AlerteManager.verifier_alertes_systeme()
        
        rapport = {
            'date_generation': timezone.now(),
            'total_alertes': len(alertes),
            'alertes_critiques': len([a for a in alertes if a['type'] == 'danger']),
            'alertes_warning': len([a for a in alertes if a['type'] == 'warning']),
            'alertes': alertes
        }
        
        return rapport



