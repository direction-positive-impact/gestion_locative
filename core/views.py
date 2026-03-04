from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Count, Sum, Q
from django.utils import timezone
from datetime import datetime, timedelta
from decimal import Decimal

from .models import (
    Client, BienImmobilier, UniteLocative, 
    Locataire, Bail, Paiement, Document
)
from .views_auth import role_required, client_access_required


from django.db.models import Sum, F, ExpressionWrapper, DecimalField

@login_required
def dashboard_view(request):
    """Vue du dashboard principal"""
    accessible_clients = request.user.get_accessible_clients()

    # Statistiques globales
    stats = {
        'total_biens': BienImmobilier.objects.filter(client__in=accessible_clients, actif=True).count(),
        'total_unites': UniteLocative.objects.filter(bien__client__in=accessible_clients).count(),
        'total_locataires': Locataire.objects.filter(client__in=accessible_clients, actif=True).count(),
        'baux_actifs': Bail.objects.filter(
            unite_locative__bien__client__in=accessible_clients,
            statut='actif'
        ).count(),
    }

    # Unités disponibles
    unites_disponibles = UniteLocative.objects.filter(
        bien__client__in=accessible_clients,
        disponible=True
    ).count()

    total_unites = stats['total_unites']
    stats['unites_disponibles'] = unites_disponibles
    stats['taux_occupation'] = round(((total_unites - unites_disponibles) / total_unites) * 100, 1) if total_unites > 0 else 0

    # Revenus du mois
    mois_actuel = timezone.now().date().replace(day=1)
    revenus_mois = Paiement.objects.filter(
        bail__unite_locative__bien__client__in=accessible_clients,
        mois_concerne=mois_actuel,
        statut='recu'
    ).aggregate(total=Sum('montant_recu'))['total'] or Decimal('0')
    stats['revenus_mois'] = revenus_mois

    # Impayés (on ajoute l’annotation ici)
    paiements_annotes = Paiement.objects.with_montant_restant().filter(
        bail__unite_locative__bien__client__in=accessible_clients,
        statut__in=['en_attente', 'en_retard', 'partiel'],
        date_echeance__lt=timezone.now().date()
    )
    impayes = paiements_annotes.aggregate(total=Sum('montant_restant'))['total'] or Decimal('0')
    stats['impayes'] = impayes

    # Baux expirant dans 30 jours
    date_limite = timezone.now().date() + timedelta(days=30)
    baux_expirants = Bail.objects.filter(
        unite_locative__bien__client__in=accessible_clients,
        statut='actif',
        date_fin__lte=date_limite
    ).count()
    stats['baux_expirants'] = baux_expirants

    # Documents expirés
    documents_expires = Document.objects.filter(
        client__in=accessible_clients,
        date_expiration__lt=timezone.now().date()
    ).count()
    stats['documents_expires'] = documents_expires

    # Derniers paiements
    derniers_paiements = Paiement.objects.filter(
        bail__unite_locative__bien__client__in=accessible_clients
    ).select_related('bail__locataire', 'bail__unite_locative__bien').order_by('-date_creation')[:5]

    # Prochaines échéances
    prochaines_echeances = Paiement.objects.filter(
        bail__unite_locative__bien__client__in=accessible_clients,
        statut='en_attente',
        date_echeance__gte=timezone.now().date()
    ).select_related('bail__locataire', 'bail__unite_locative__bien').order_by('date_echeance')[:5]

    context = {
        'stats': stats,
        'derniers_paiements': derniers_paiements,
        'prochaines_echeances': prochaines_echeances,
        'accessible_clients': accessible_clients,
    }
    return render(request, 'dashboard/dashboard.html', context)



@login_required
def client_list_view(request):
    """Liste des clients"""
    if request.user.role == 'proprietaire':
        messages.error(request, 'Accès non autorisé.')
        return redirect('dashboard')
    
    clients = request.user.get_accessible_clients()
    
    context = {
        'clients': clients,
    }
    
    return render(request, 'clients/list.html', context)


@login_required
@client_access_required
def bien_list_view(request):
    """Liste des biens immobiliers"""
    accessible_clients = request.user.get_accessible_clients()
    
    # Filtrage par client si spécifié
    client_id = request.GET.get('client_id')
    if client_id:
        biens = BienImmobilier.objects.filter(
            client_id=client_id,
            client__in=accessible_clients
        )
    else:
        biens = BienImmobilier.objects.filter(client__in=accessible_clients)
    
    biens = biens.select_related('client').prefetch_related('unites').order_by('nom')
    
    context = {
        'biens': biens,
        'accessible_clients': accessible_clients,
        'selected_client_id': client_id,
    }
    
    return render(request, 'biens/list.html', context)


@login_required
@client_access_required
def locataire_list_view(request):
    """Liste des locataires"""
    accessible_clients = request.user.get_accessible_clients()
    
    # Filtrage par client si spécifié
    client_id = request.GET.get('client_id')
    if client_id:
        locataires = Locataire.objects.filter(
            client_id=client_id,
            client__in=accessible_clients
        )
    else:
        locataires = Locataire.objects.filter(client__in=accessible_clients)
    
    locataires = locataires.select_related('client').order_by('nom', 'prenom')
    
    context = {
        'locataires': locataires,
        'accessible_clients': accessible_clients,
        'selected_client_id': client_id,
    }
    
    return render(request, 'locataires/list.html', context)


@login_required
@client_access_required
def bail_list_view(request):
    """Liste des baux"""
    accessible_clients = request.user.get_accessible_clients()
    
    # Filtrage par client si spécifié
    client_id = request.GET.get('client_id')
    if client_id:
        baux = Bail.objects.filter(
            unite_locative__bien__client_id=client_id,
            unite_locative__bien__client__in=accessible_clients
        )
    else:
        baux = Bail.objects.filter(
            unite_locative__bien__client__in=accessible_clients
        )
    
    baux = baux.select_related(
        'locataire', 'unite_locative__bien__client'
    ).order_by('-date_debut')
    
    context = {
        'baux': baux,
        'accessible_clients': accessible_clients,
        'selected_client_id': client_id,
    }
    
    return render(request, 'baux/list.html', context)


@login_required
@client_access_required
def paiement_list_view(request):
    """Liste des paiements"""
    accessible_clients = request.user.get_accessible_clients()
    
    # Filtrage par client si spécifié
    client_id = request.GET.get('client_id')
    if client_id:
        paiements = Paiement.objects.filter(
            bail__unite_locative__bien__client_id=client_id,
            bail__unite_locative__bien__client__in=accessible_clients
        )
    else:
        paiements = Paiement.objects.filter(
            bail__unite_locative__bien__client__in=accessible_clients
        )
    
    paiements = paiements.select_related(
        'bail__locataire', 'bail__unite_locative__bien__client'
    ).order_by('-mois_concerne')
    
    context = {
        'paiements': paiements,
        'accessible_clients': accessible_clients,
        'selected_client_id': client_id,
    }
    
    return render(request, 'paiements/list.html', context)


@login_required
@client_access_required
def document_list_view(request):
    """Liste des documents"""
    accessible_clients = request.user.get_accessible_clients()
    
    # Filtrage par client si spécifié
    client_id = request.GET.get('client_id')
    if client_id:
        documents = Document.objects.filter(
            client_id=client_id,
            client__in=accessible_clients
        )
    else:
        documents = Document.objects.filter(client__in=accessible_clients)
    
    documents = documents.select_related('client').order_by('-date_upload')
    
    context = {
        'documents': documents,
        'accessible_clients': accessible_clients,
        'selected_client_id': client_id,
    }
    
    return render(request, 'documents/list.html', context)


@login_required
def dashboard_stats_api(request):
    """API pour les statistiques du dashboard (AJAX)"""
    accessible_clients = request.user.get_accessible_clients()
    
    # Données pour les graphiques
    
    # Évolution des revenus sur 12 mois
    revenus_par_mois = []
    for i in range(12):
        date = timezone.now().date().replace(day=1) - timedelta(days=30*i)
        revenus = Paiement.objects.filter(
            bail__unite_locative__bien__client__in=accessible_clients,
            mois_concerne=date,
            statut='recu'
        ).aggregate(total=Sum('montant_recu'))['total'] or 0
        
        revenus_par_mois.append({
            'mois': date.strftime('%m/%Y'),
            'revenus': float(revenus)
        })
    
    revenus_par_mois.reverse()
    
    # Répartition des biens par type
    biens_par_type = BienImmobilier.objects.filter(
        client__in=accessible_clients,
        actif=True
    ).values('type_bien').annotate(count=Count('id'))
    
    # Statut des paiements
    statut_paiements = Paiement.objects.filter(
        bail__unite_locative__bien__client__in=accessible_clients,
        mois_concerne__gte=timezone.now().date().replace(day=1) - timedelta(days=90)
    ).values('statut').annotate(count=Count('id'))
    
    data = {
        'revenus_par_mois': list(revenus_par_mois),
        'biens_par_type': list(biens_par_type),
        'statut_paiements': list(statut_paiements),
    }
    
    return JsonResponse(data)

#exemple ajouté  
#Bien CRUD 
from .forms import BienImmobilierForm, ClientForm  # Assure-toi de créer ce form

@login_required
@client_access_required
def bien_create_view(request):
    """Création d’un bien immobilier"""
    if request.method == 'POST':
        form = BienImmobilierForm(request.POST, user=request.user)
        if form.is_valid():
            bien = form.save(commit=False)
            # On rattache le bien au client sélectionné (déjà filtré dans le form)
            bien.save()
            messages.success(request, "Le bien immobilier a été créé avec succès.")
            return redirect('bien_list')
        else:
            messages.error(request, "Veuillez corriger les erreurs dans le formulaire.")
    else:
        form = BienImmobilierForm(user=request.user)

    context = {
        'form': form,
        'title': "Créer un bien immobilier",
    }
    return render(request, 'biens/form.html', context)


@login_required
@client_access_required
def bien_update_view(request, pk):
    bien = get_object_or_404(BienImmobilier, pk=pk)
    accessible_clients = request.user.get_accessible_clients()

    if request.user.role not in ['admin', 'gestionnaire'] or bien.client not in accessible_clients:
        messages.error(request, "Vous n'avez pas la permission de modifier ce bien.")
        return redirect('bien_list')
    
    if request.method == 'POST':
        form = BienImmobilierForm(request.POST, instance=bien)
        if request.user.role != 'admin':
            form.fields['client'].queryset = Client.objects.filter(id=request.user.client.id)
        if form.is_valid():
            form.save()
            messages.success(request, "Bien mis à jour avec succès.")
            return redirect('bien_list')
    else:
        form = BienImmobilierForm(instance=bien)
        if request.user.role != 'admin':
            form.fields['client'].queryset = Client.objects.filter(id=request.user.client.id)
    
    return render(request, 'biens/form.html', {'form': form, 'action': 'Modifier'})


@login_required
@client_access_required
def bien_detail_view(request, pk):
    bien = get_object_or_404(BienImmobilier, pk=pk)
    accessible_clients = request.user.get_accessible_clients()
    
    if bien.client not in accessible_clients:
        messages.error(request, "Vous n'avez pas accès à ce bien.")
        return redirect('bien_list')
    
    return render(request, 'biens/detail.html', {'bien': bien})
@login_required
@client_access_required
def bien_delete_view(request, pk):
    bien = get_object_or_404(BienImmobilier, pk=pk)
    accessible_clients = request.user.get_accessible_clients()

    if request.user.role not in ['admin', 'gestionnaire'] or bien.client not in accessible_clients:
        messages.error(request, "Vous n'avez pas la permission de supprimer ce bien.")
        return redirect('bien_list')

    if request.method == 'POST':
        bien.delete()
        messages.success(request, "Bien supprimé avec succès.")
        return redirect('bien_list')

    return render(request, 'biens/confirm_delete.html', {'bien': bien})

# clients/views.py

@login_required
@role_required(['admin', 'gestionnaire'])
def client_create_view(request):
    if request.method == 'POST':
        form = ClientForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Client créé avec succès.")
            return redirect('client_list')
    else:
        form = ClientForm()
    return render(request, 'clients/form.html', {'form': form, 'title': 'Créer un client'})

@login_required
@client_access_required
def client_update_view(request, pk):
    client = get_object_or_404(Client, pk=pk)
    if request.method == 'POST':
        form = ClientForm(request.POST, instance=client)
        if form.is_valid():
            form.save()
            messages.success(request, "Client modifié avec succès.")
            return redirect('client_list')
    else:
        form = ClientForm(instance=client)
    return render(request, 'clients/form.html', {'form': form, 'title': 'Modifier le client'})

@login_required
@client_access_required
def client_detail_view(request, pk):
    client = get_object_or_404(Client, pk=pk)
    return render(request, 'clients/detail.html', {'client': client})

@login_required
@role_required(['admin', 'gestionnaire'])
def client_delete_view(request, pk):
    client = get_object_or_404(Client, pk=pk)
    if request.method == 'POST':
        client.delete()
        messages.success(request, "Client supprimé avec succès.")
        return redirect('client_list')
    return render(request, 'clients/confirm_delete.html', {'client': client})

# biens/views.py
@login_required
@role_required(['admin', 'gestionnaire'])
def bien_create_view(request):
    accessible_clients = request.user.get_accessible_clients()
    if request.method == 'POST':
        form = BienImmobilierForm(request.POST)
        if form.is_valid():
            bien = form.save(commit=False)
            # Vérifier que le client choisi est accessible
            if bien.client not in accessible_clients:
                messages.error(request, "Client non autorisé.")
                return redirect('bien_list')
            bien.save()
            messages.success(request, "Bien créé avec succès.")
            return redirect('bien_list')
    else:
        form = BienImmobilierForm()
        form.fields['client'].queryset = accessible_clients
    return render(request, 'biens/form.html', {'form': form, 'title': 'Créer un bien'})

@login_required
@client_access_required
def bien_update_view(request, pk):
    accessible_clients = request.user.get_accessible_clients()
    bien = get_object_or_404(BienImmobilier, pk=pk)
    if request.method == 'POST':
        form = BienImmobilierForm(request.POST, instance=bien)
        if form.is_valid():
            bien = form.save(commit=False)
            if bien.client not in accessible_clients:
                messages.error(request, "Client non autorisé.")
                return redirect('bien_list')
            bien.save()
            messages.success(request, "Bien modifié avec succès.")
            return redirect('bien_list')
    else:
        form = BienImmobilierForm(instance=bien)
        form.fields['client'].queryset = accessible_clients
    return render(request, 'biens/form.html', {'form': form, 'title': 'Modifier le bien'})

@login_required
@client_access_required
def bien_detail_view(request, pk):
    bien = get_object_or_404(BienImmobilier, pk=pk)
    return render(request, 'biens/detail.html', {'bien': bien})

@login_required
@role_required(['admin', 'gestionnaire'])
def bien_delete_view(request, pk):
    bien = get_object_or_404(BienImmobilier, pk=pk)
    if request.method == 'POST':
        bien.delete()
        messages.success(request, "Bien supprimé avec succès.")
        return redirect('bien_list')
    return render(request, 'biens/confirm_delete.html', {'bien': bien})

# locataires/views.py
from .forms import LocataireForm

@login_required
@client_access_required
def locataire_create_view(request):
    """Créer un locataire"""
    if request.method == "POST":
        form = LocataireForm(request.POST, user=request.user)
        if form.is_valid():
            locataire = form.save(commit=False)
            locataire.save()
            messages.success(request, "Le locataire a été ajouté avec succès.")
            return redirect('locataire_list')
        else:
            messages.error(request, "Veuillez corriger les erreurs du formulaire.")
    else:
        form = LocataireForm(user=request.user)

    context = {
        'form': form,
        'title': "Créer un locataire",
    }
    return render(request, "locataires/form.html", context)


@login_required
@client_access_required
def locataire_update_view(request, pk):
    accessible_clients = request.user.get_accessible_clients()
    locataire = get_object_or_404(Locataire, pk=pk)
    if request.method == 'POST':
        form = LocataireForm(request.POST, instance=locataire)
        if form.is_valid():
            locataire = form.save(commit=False)
            if locataire.client not in accessible_clients:
                messages.error(request, "Client non autorisé.")
                return redirect('locataire_list')
            locataire.save()
            messages.success(request, "Locataire modifié avec succès.")
            return redirect('locataire_list')
    else:
        form = LocataireForm(instance=locataire)
        form.fields['client'].queryset = accessible_clients
    return render(request, 'locataires/form.html', {'form': form, 'title': 'Modifier le locataire'})

@login_required
@client_access_required
def locataire_detail_view(request, pk):
    locataire = get_object_or_404(Locataire, pk=pk)
    return render(request, 'locataires/detail.html', {'locataire': locataire})

@login_required
@role_required(['admin', 'gestionnaire'])
def locataire_delete_view(request, pk):
    locataire = get_object_or_404(Locataire, pk=pk)
    if request.method == 'POST':
        locataire.delete()
        messages.success(request, "Locataire supprimé avec succès.")
        return redirect('locataire_list')
    return render(request, 'locataires/confirm_delete.html', {'locataire': locataire})

# baux/views.py
from .forms import BailForm

@login_required
@client_access_required
def bail_create_view(request):
    """Créer un nouveau bail (contrat de location)"""
    if request.method == "POST":
        form = BailForm(request.POST, user=request.user)
        if form.is_valid():
            bail = form.save(commit=False)
            # sécurité: vérifier que le client du locataire et de l’unité font partie des clients accessibles
            accessible_clients = request.user.get_accessible_clients()
            if (bail.unite_locative.bien.client in accessible_clients and
                bail.locataire.client in accessible_clients):
                bail.save()
                messages.success(request, "Le bail a été créé avec succès.")
                return redirect("bail_list")
            else:
                messages.error(request, "Vous n’avez pas l’autorisation pour ce client.")
    else:
        form = BailForm(user=request.user)

    return render(request, "baux/form.html", {"form": form})



@login_required
@client_access_required
def bail_update_view(request, pk):
    accessible_clients = request.user.get_accessible_clients()
    bail = get_object_or_404(Bail, pk=pk)
    if request.method == 'POST':
        form = BailForm(request.POST, instance=bail)
        if form.is_valid():
            bail = form.save(commit=False)
            if bail.unite_locative.bien.client not in accessible_clients:
                messages.error(request, "Client non autorisé pour ce bail.")
                return redirect('bail_list')
            bail.save()
            messages.success(request, "Bail modifié avec succès.")
            return redirect('bail_list')
    else:
        form = BailForm(instance=bail)
        form.fields['unite_locative'].queryset = UniteLocative.objects.filter(
            bien__client__in=accessible_clients
        )
        form.fields['locataire'].queryset = Locataire.objects.filter(
            client__in=accessible_clients
        )
    return render(request, 'baux/form.html', {'form': form, 'title': 'Modifier le bail'})


@login_required
@client_access_required
def bail_detail_view(request, pk):
    bail = get_object_or_404(Bail, pk=pk)
    return render(request, 'baux/detail.html', {'bail': bail})


@login_required
@role_required(['admin', 'gestionnaire'])
def bail_delete_view(request, pk):
    bail = get_object_or_404(Bail, pk=pk)
    if request.method == 'POST':
        bail.delete()
        messages.success(request, "Bail supprimé avec succès.")
        return redirect('bail_list')
    return render(request, 'baux/confirm_delete.html', {'bail': bail})

# paiements/views.py
from .forms import PaiementForm

@login_required
@client_access_required
def paiement_create_view(request):
    """Créer un nouveau paiement"""
    if request.method == "POST":
        form = PaiementForm(request.user, request.POST)
        if form.is_valid():
            paiement = form.save(commit=False)
            # Mettre à jour le locataire automatiquement via le bail
            paiement_locataire = paiement.bail.locataire
            paiement.save()
            messages.success(request, f"Paiement pour {paiement_locataire} enregistré avec succès.")
            return redirect('paiement_list')
    else:
        form = PaiementForm(request.user)

    context = {
        'form': form,
    }
    return render(request, 'paiements/paiement_form.html', context)


@login_required
@client_access_required
@login_required
def paiement_update_view(request, pk):
    paiement = get_object_or_404(Paiement, pk=pk)
    
    if request.method == 'POST':
        form = PaiementForm(request.user, request.POST, instance=paiement)  # <== passer user
        if form.is_valid():
            form.save()
            return redirect('paiement_list')  # redirige vers la liste ou detail
    else:
        form = PaiementForm(request.user, instance=paiement)  # <== passer user aussi

    return render(request, 'paiements/paiement_form.html', {'form': form, 'paiement': paiement})

@login_required
@client_access_required
def paiement_detail_view(request, pk):
    paiement = get_object_or_404(Paiement, pk=pk)
    return render(request, 'paiements/detail.html', {'paiement': paiement})


@login_required
@role_required(['admin', 'gestionnaire'])
def paiement_delete_view(request, pk):
    paiement = get_object_or_404(Paiement, pk=pk)
    if request.method == 'POST':
        paiement.delete()
        messages.success(request, "Paiement supprimé avec succès.")
        return redirect('paiement_list')
    return render(request, 'paiements/confirm_delete.html', {'paiement': paiement})

# documents/views.py
from .forms import DocumentForm

@login_required
@role_required(['admin', 'gestionnaire'])
def document_create_view(request):
    accessible_clients = request.user.get_accessible_clients()
    if request.method == 'POST':
        form = DocumentForm(request.user, request.POST, request.FILES)
        if form.is_valid():
            document = form.save(commit=False)
            if document.client not in accessible_clients:
                messages.error(request, "Client non autorisé pour ce document.")
                return redirect('document_list')
            document.save()
            messages.success(request, "Document créé avec succès.")
            return redirect('document_list')
    else:
        form = DocumentForm(request.user)
    return render(request, 'documents/form.html', {'form': form, 'title': 'Créer un document'})



@login_required
@client_access_required
def document_update_view(request, pk):
    accessible_clients = request.user.get_accessible_clients()
    document = get_object_or_404(Document, pk=pk)
    if request.method == 'POST':
        form = DocumentForm(request.user, request.POST, request.FILES, instance=document)
        if form.is_valid():
            document = form.save(commit=False)
            if document.client not in accessible_clients:
                messages.error(request, "Client non autorisé pour ce document.")
                return redirect('document_list')
            document.save()
            messages.success(request, "Document modifié avec succès.")
            return redirect('document_list')
    else:
        form = DocumentForm(request.user, instance=document)
    return render(request, 'documents/form.html', {'form': form, 'title': 'Modifier le document'})

@login_required
def document_list_view(request):
    accessible_clients = request.user.get_accessible_clients()
    documents = Document.objects.filter(client__in=accessible_clients)
    return render(request, 'documents/list.html', {'documents': documents})


@login_required
@client_access_required
def document_detail_view(request, pk):
    document = get_object_or_404(Document, pk=pk)
    return render(request, 'documents/detail.html', {'document': document})


@login_required
@role_required(['admin', 'gestionnaire'])
def document_delete_view(request, pk):
    document = get_object_or_404(Document, pk=pk)
    if request.method == 'POST':
        document.delete()
        messages.success(request, "Document supprimé avec succès.")
        return redirect('document_list')
    return render(request, 'documents/confirm_delete.html', {'document': document})

from django.http import FileResponse, Http404
import os
from django.conf import settings

@login_required
def document_download_view(request, pk):
    document = get_object_or_404(Document, pk=pk)
    file_path = document.fichier.path
    if os.path.exists(file_path):
        return FileResponse(open(file_path, 'rb'), as_attachment=True, filename=document.nom)
    else:
        raise Http404("Fichier introuvable")

# from django.shortcuts import render, redirect, get_object_or_404
# from django.contrib import messages
# from django.contrib.auth.decorators import login_required

# from .models import Locataire, Bail, Paiement, Document


# # ---------------- LOCATAIRES ----------------

# @login_required
# @client_access_required
# def locataire_list_view(request):
#     accessible_clients = request.user.get_accessible_clients()
#     client_id = request.GET.get('client_id')
#     if client_id:
#         locataires = Locataire.objects.filter(client_id=client_id, client__in=accessible_clients)
#     else:
#         locataires = Locataire.objects.filter(client__in=accessible_clients)
#     locataires = locataires.select_related('client').order_by('nom', 'prenom')
#     context = {
#         'locataires': locataires,
#         'accessible_clients': accessible_clients,
#         'selected_client_id': client_id,
#     }
#     return render(request, 'locataires/list.html', context)

# @login_required
# @client_access_required
# def locataire_add_view(request):
#     form = LocataireForm(request.POST or None)
#     if form.is_valid():
#         form.save()
#         messages.success(request, "Locataire ajouté avec succès")
#         return redirect('locataire_list')
#     return render(request, 'locataires/form.html', {'form': form, 'title': 'Ajouter un locataire'})

# @login_required
# @client_access_required
# def locataire_edit_view(request, pk):
#     locataire = get_object_or_404(Locataire, pk=pk)
#     form = LocataireForm(request.POST or None, instance=locataire)
#     if form.is_valid():
#         form.save()
#         messages.success(request, "Locataire modifié avec succès")
#         return redirect('locataire_list')
#     return render(request, 'locataires/form.html', {'form': form, 'title': 'Modifier le locataire'})

# @login_required
# @client_access_required
# def locataire_delete_view(request, pk):
#     locataire = get_object_or_404(Locataire, pk=pk)
#     if request.method == 'POST':
#         locataire.delete()
#         messages.success(request, "Locataire supprimé")
#         return redirect('locataire_list')
#     return render(request, 'locataires/confirm_delete.html', {'object': locataire, 'title': 'Supprimer le locataire'})

# @login_required
# @client_access_required
# def locataire_detail_view(request, pk):
#     locataire = get_object_or_404(Locataire, pk=pk)
#     return render(request, 'locataires/detail.html', {'object': locataire, 'title': 'Détails du locataire'})

# # ---------------- BAUX ----------------

# @login_required
# @client_access_required
# def bail_list_view(request):
#     accessible_clients = request.user.get_accessible_clients()
#     client_id = request.GET.get('client_id')
#     if client_id:
#         baux = Bail.objects.filter(unite_locative__bien__client_id=client_id,
#                                    unite_locative__bien__client__in=accessible_clients)
#     else:
#         baux = Bail.objects.filter(unite_locative__bien__client__in=accessible_clients)
#     baux = baux.select_related('locataire', 'unite_locative__bien__client').order_by('-date_debut')
#     return render(request, 'baux/list.html', {'baux': baux, 'accessible_clients': accessible_clients, 'selected_client_id': client_id})

# @login_required
# @client_access_required
# def bail_add_view(request):
#     form = BailForm(request.POST or None)
#     if form.is_valid():
#         form.save()
#         messages.success(request, "Bail ajouté avec succès")
#         return redirect('bail_list')
#     return render(request, 'baux/form.html', {'form': form, 'title': 'Ajouter un bail'})

# @login_required
# @client_access_required
# def bail_edit_view(request, pk):
#     bail = get_object_or_404(Bail, pk=pk)
#     form = BailForm(request.POST or None, instance=bail)
#     if form.is_valid():
#         form.save()
#         messages.success(request, "Bail modifié avec succès")
#         return redirect('bail_list')
#     return render(request, 'baux/form.html', {'form': form, 'title': 'Modifier le bail'})

# @login_required
# @client_access_required
# def bail_delete_view(request, pk):
#     bail = get_object_or_404(Bail, pk=pk)
#     if request.method == 'POST':
#         bail.delete()
#         messages.success(request, "Bail supprimé")
#         return redirect('bail_list')
#     return render(request, 'baux/confirm_delete.html', {'object': bail, 'title': 'Supprimer le bail'})

# @login_required
# @client_access_required
# def bail_detail_view(request, pk):
#     bail = get_object_or_404(Bail, pk=pk)
#     return render(request, 'baux/detail.html', {'object': bail, 'title': 'Détails du bail'})

# # ---------------- PAIEMENTS ----------------

# @login_required
# @client_access_required
# def paiement_list_view(request):
#     accessible_clients = request.user.get_accessible_clients()
#     client_id = request.GET.get('client_id')
#     if client_id:
#         paiements = Paiement.objects.filter(bail__unite_locative__bien__client_id=client_id,
#                                             bail__unite_locative__bien__client__in=accessible_clients)
#     else:
#         paiements = Paiement.objects.filter(bail__unite_locative__bien__client__in=accessible_clients)
#     paiements = paiements.select_related('bail__locataire', 'bail__unite_locative__bien__client').order_by('-mois_concerne')
#     return render(request, 'paiements/list.html', {'paiements': paiements, 'accessible_clients': accessible_clients, 'selected_client_id': client_id})

# @login_required
# @client_access_required
# def paiement_add_view(request):
#     form = PaiementForm(request.POST or None)
#     if form.is_valid():
#         form.save()
#         messages.success(request, "Paiement ajouté avec succès")
#         return redirect('paiement_list')
#     return render(request, 'paiements/form.html', {'form': form, 'title': 'Ajouter un paiement'})

# @login_required
# @client_access_required
# def paiement_edit_view(request, pk):
#     paiement = get_object_or_404(Paiement, pk=pk)
#     form = PaiementForm(request.POST or None, instance=paiement)
#     if form.is_valid():
#         form.save()
#         messages.success(request, "Paiement modifié avec succès")
#         return redirect('paiement_list')
#     return render(request, 'paiements/form.html', {'form': form, 'title': 'Modifier le paiement'})

# @login_required
# @client_access_required
# def paiement_delete_view(request, pk):
#     paiement = get_object_or_404(Paiement, pk=pk)
#     if request.method == 'POST':
#         paiement.delete()
#         messages.success(request, "Paiement supprimé")
#         return redirect('paiement_list')
#     return render(request, 'paiements/confirm_delete.html', {'object': paiement, 'title': 'Supprimer le paiement'})

# @login_required
# @client_access_required
# def paiement_detail_view(request, pk):
#     paiement = get_object_or_404(Paiement, pk=pk)
#     return render(request, 'paiements/detail.html', {'object': paiement, 'title': 'Détails du paiement'})

# # ---------------- DOCUMENTS ----------------

# @login_required
# @client_access_required
# def document_list_view(request):
#     accessible_clients = request.user.get_accessible_clients()
#     client_id = request.GET.get('client_id')
#     if client_id:
#         documents = Document.objects.filter(client_id=client_id, client__in=accessible_clients)
#     else:
#         documents = Document.objects.filter(client__in=accessible_clients)
#     documents = documents.select_related('client').order_by('-date_upload')
#     return render(request, 'documents/list.html', {'documents': documents, 'accessible_clients': accessible_clients, 'selected_client_id': client_id})

# @login_required
# @client_access_required
# def document_add_view(request):
#     form = DocumentForm(request.POST or None, request.FILES or None)
#     if form.is_valid():
#         form.save()
#         messages.success(request, "Document ajouté avec succès")
#         return redirect('document_list')
#     return render(request, 'documents/form.html', {'form': form, 'title': 'Ajouter un document'})

# @login_required
# @client_access_required
# def document_edit_view(request, pk):
#     document = get_object_or_404(Document, pk=pk)
#     form = DocumentForm(request.POST or None, request.FILES or None, instance=document)
#     if form.is_valid():
#         form.save()
#         messages.success(request, "Document modifié avec succès")
#         return redirect('document_list')
#     return render(request, 'documents/form.html', {'form': form, 'title': 'Modifier le document'})

# @login_required
# @client_access_required
# def document_delete_view(request, pk):
#     document = get_object_or_404(Document, pk=pk)
#     if request.method == 'POST':
#         document.delete()
#         messages.success(request, "Document supprimé")
#         return redirect('document_list')
#     return render(request, 'documents/confirm_delete.html', {'object': document, 'title': 'Supprimer le document'})

# @login_required
# @client_access_required
# def document_detail_view(request, pk):
#     document = get_object_or_404(Document, pk=pk)
#     return render(request, 'documents/detail.html', {'object': document, 'title': 'Détails du document'})

