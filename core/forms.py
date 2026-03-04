from datetime import datetime
from django import forms
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from django.contrib.auth import authenticate
from .models_auth import CustomUser, UserProfile
from .models import Client


class CustomUserCreationForm(UserCreationForm):
    """Formulaire de création d'utilisateur personnalisé"""
    email = forms.EmailField(required=True, label="Email")
    first_name = forms.CharField(max_length=30, required=True, label="Prénom")
    last_name = forms.CharField(max_length=30, required=True, label="Nom")
    telephone = forms.CharField(max_length=20, required=False, label="Téléphone")
    role = forms.ChoiceField(choices=CustomUser.ROLE_CHOICES, label="Rôle")
    client = forms.ModelChoiceField(
        queryset=Client.objects.all(),
        required=False,
        label="Client associé",
        help_text="Obligatoire pour les gestionnaires et propriétaires"
    )
    
    class Meta:
        model = CustomUser
        fields = ('username', 'email', 'first_name', 'last_name', 'telephone', 'role', 'client')
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Ajouter des classes CSS Bootstrap
        for field_name, field in self.fields.items():
            field.widget.attrs['class'] = 'form-control'
        
        # Ajouter JavaScript pour masquer/afficher le champ client
        self.fields['role'].widget.attrs['onchange'] = 'toggleClientField()'
    
    def clean(self):
        cleaned_data = super().clean()
        role = cleaned_data.get('role')
        client = cleaned_data.get('client')
        
        # Vérifier que le client est fourni pour les rôles non-admin
        if role in ['gestionnaire', 'proprietaire'] and not client:
            raise forms.ValidationError(
                "Un client doit être associé pour les gestionnaires et propriétaires."
            )
        
        # Les admins ne doivent pas avoir de client associé
        if role == 'admin' and client:
            cleaned_data['client'] = None
        
        return cleaned_data


class CustomUserChangeForm(UserChangeForm):
    """Formulaire de modification d'utilisateur personnalisé"""
    
    class Meta:
        model = CustomUser
        fields = ('username', 'email', 'first_name', 'last_name', 'telephone', 'role', 'client', 'is_active')


class UserProfileForm(forms.ModelForm):
    """Formulaire de profil utilisateur"""
    
    class Meta:
        model = UserProfile
        fields = ['theme', 'langue', 'notifications_email', 'notifications_dashboard']
        widgets = {
            'theme': forms.Select(attrs={'class': 'form-select'}),
            'langue': forms.Select(attrs={'class': 'form-select'}),
            'notifications_email': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'notifications_dashboard': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class LoginForm(forms.Form):
    """Formulaire de connexion personnalisé"""
    username = forms.CharField(
        max_length=150,
        label="Nom d'utilisateur",
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': "Nom d'utilisateur",
            'autofocus': True
        })
    )
    password = forms.CharField(
        label="Mot de passe",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Mot de passe'
        })
    )
    remember_me = forms.BooleanField(
        required=False,
        label="Se souvenir de moi",
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
    
    def clean(self):
        cleaned_data = super().clean()
        username = cleaned_data.get('username')
        password = cleaned_data.get('password')
        
        if username and password:
            user = authenticate(username=username, password=password)
            if user is None:
                raise forms.ValidationError("Nom d'utilisateur ou mot de passe incorrect.")
            if not user.actif:
                raise forms.ValidationError("Ce compte est désactivé.")
        
        return cleaned_data


class PasswordChangeForm(forms.Form):
    """Formulaire de changement de mot de passe"""
    old_password = forms.CharField(
        label="Mot de passe actuel",
        widget=forms.PasswordInput(attrs={'class': 'form-control'})
    )
    new_password1 = forms.CharField(
        label="Nouveau mot de passe",
        widget=forms.PasswordInput(attrs={'class': 'form-control'})
    )
    new_password2 = forms.CharField(
        label="Confirmer le nouveau mot de passe",
        widget=forms.PasswordInput(attrs={'class': 'form-control'})
    )
    
    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
    
    def clean_old_password(self):
        old_password = self.cleaned_data.get('old_password')
        if not self.user.check_password(old_password):
            raise forms.ValidationError("Le mot de passe actuel est incorrect.")
        return old_password
    
    def clean(self):
        cleaned_data = super().clean()
        new_password1 = cleaned_data.get('new_password1')
        new_password2 = cleaned_data.get('new_password2')
        
        if new_password1 and new_password2:
            if new_password1 != new_password2:
                raise forms.ValidationError("Les nouveaux mots de passe ne correspondent pas.")
        
        return cleaned_data
    
    def save(self):
        password = self.cleaned_data['new_password1']
        self.user.set_password(password)
        self.user.save()
        return self.user


class ClientSelectionForm(forms.Form):
    """Formulaire de sélection de client (pour les admins)"""
    client = forms.ModelChoiceField(
        queryset=Client.objects.filter(actif=True),
        empty_label="Sélectionner un client",
        label="Client",
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    def __init__(self, user, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Filtrer les clients selon le rôle de l'utilisateur
        if user.role == 'admin':
            self.fields['client'].queryset = Client.objects.filter(actif=True)
        elif user.client:
            self.fields['client'].queryset = Client.objects.filter(id=user.client.id)
            self.fields['client'].initial = user.client
            self.fields['client'].widget.attrs['readonly'] = True
        else:
            self.fields['client'].queryset = Client.objects.none()

from django import forms
from .models import Client, BienImmobilier, UniteLocative, Locataire, Bail, Paiement, Document

# Client
class ClientForm(forms.ModelForm):
    class Meta:
        model = Client
        fields = ['nom', 'adresse', 'telephone', 'email', 'actif']
        widgets = {f.name: forms.TextInput(attrs={'class': 'form-control'}) for f in model._meta.fields if f.name != 'id'}

# BienImmobilier
from django import forms
from .models import BienImmobilier, Client
from django.utils import timezone

class BienImmobilierForm(forms.ModelForm):
    class Meta:
        model = BienImmobilier
        fields = [
            'client', 'nom', 'type_bien', 'adresse', 'ville', 'code_postal',
            'surface', 'nb_pieces', 'valeur_acquisition', 'charges_copropriete',
            'date_acquisition', 'actif'
        ]
        widgets = {
            'client': forms.Select(attrs={'class': 'form-select'}),
            'type_bien': forms.Select(attrs={'class': 'form-select'}),
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'adresse': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'ville': forms.TextInput(attrs={'class': 'form-control'}),
            'code_postal': forms.TextInput(attrs={'class': 'form-control'}),
            'surface': forms.NumberInput(attrs={'class': 'form-control'}),
            'nb_pieces': forms.NumberInput(attrs={'class': 'form-control'}),
            'valeur_acquisition': forms.NumberInput(attrs={'class': 'form-control'}),
            'charges_copropriete': forms.NumberInput(attrs={'class': 'form-control'}),
            'date_acquisition': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'actif': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)  # On peut filtrer les clients selon l'utilisateur
        super().__init__(*args, **kwargs)
        
        if user:
            # Les admins voient tous les clients, les autres seulement leurs clients accessibles
            if user.role == 'admin':
                self.fields['client'].queryset = Client.objects.filter(actif=True)
            else:
                self.fields['client'].queryset = user.get_accessible_clients()
        else:
            self.fields['client'].queryset = Client.objects.filter(actif=True)

# Locataire
class LocataireForm(forms.ModelForm):
    class Meta:
        model = Locataire
        fields = ['client', 'nom', 'prenom', 'email', 'telephone', 'adresse', 'actif']
        widgets = {
            'client': forms.Select(attrs={'class': 'form-select'}),
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'prenom': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'telephone': forms.TextInput(attrs={'class': 'form-control'}),
            'adresse': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'actif': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if user:
            self.fields['client'].queryset = user.get_accessible_clients()

# Bail
from django import forms
from .models import Bail, UniteLocative, Locataire

class BailForm(forms.ModelForm):
    class Meta:
        model = Bail
        fields = [
            'unite_locative',
            'locataire',
            'type_bail',
            'date_debut',
            'date_fin',
            'duree_mois',
            'loyer_mensuel',
            'charges_mensuelles',
            'depot_garantie',
            'indice_reference',
            'date_revision',
            'statut',
        ]
        widgets = {
            'unite_locative': forms.Select(attrs={'class': 'form-select'}),
            'locataire': forms.Select(attrs={'class': 'form-select'}),
            'type_bail': forms.Select(attrs={'class': 'form-select'}),
            'date_debut': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'date_fin': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'duree_mois': forms.NumberInput(attrs={'class': 'form-control'}),
            'loyer_mensuel': forms.NumberInput(attrs={'class': 'form-control'}),
            'charges_mensuelles': forms.NumberInput(attrs={'class': 'form-control'}),
            'depot_garantie': forms.NumberInput(attrs={'class': 'form-control'}),
            'indice_reference': forms.TextInput(attrs={'class': 'form-control'}),
            'date_revision': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'statut': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)  # On récupère l’utilisateur pour filtrer
        super().__init__(*args, **kwargs)

        if user and not user.is_superuser:
            # Filtrer les unités et locataires accessibles via les clients associés à l’utilisateur
            if hasattr(user, "get_accessible_clients"):
                self.fields['unite_locative'].queryset = UniteLocative.objects.filter(
                    bien__client__in=user.get_accessible_clients()
                )
                self.fields['locataire'].queryset = Locataire.objects.filter(
                    client__in=user.get_accessible_clients()
                )


# Paiement
from django import forms
from .models import Paiement, Bail

class PaiementForm(forms.ModelForm):
    mois_concerne = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'month', 'class': 'form-control'}),
        input_formats=['%Y-%m']  # accepte YYYY-MM
    )

    class Meta:
        model = Paiement
        fields = [
            'bail', 'mois_concerne', 'montant_attendu', 'montant_recu',
            'date_echeance', 'date_paiement', 'type_paiement', 'reference', 'notes', 'statut'
        ]
        widgets = {
            'bail': forms.Select(attrs={'class': 'form-select'}),
            'montant_attendu': forms.NumberInput(attrs={'class': 'form-control'}),
            'montant_recu': forms.NumberInput(attrs={'class': 'form-control'}),
            'date_echeance': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'date_paiement': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'type_paiement': forms.Select(attrs={'class': 'form-select'}),
            'reference': forms.TextInput(attrs={'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'statut': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, user, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Limiter les baux accessibles selon le client de l'utilisateur
        self.fields['bail'].queryset = Bail.objects.filter(
            unite_locative__bien__client__in=user.get_accessible_clients()
        )

    def clean_mois_concerne(self):
        mois = self.cleaned_data['mois_concerne']
        # Ajouter le premier jour du mois si seulement année-mois est fourni
        if isinstance(mois, str):
            mois = datetime.strptime(mois, '%Y-%m').date()
            mois = mois.replace(day=1)
        return mois

# Document
from django import forms
from .models import Document, Bail, Locataire, BienImmobilier

class DocumentForm(forms.ModelForm):
    class Meta:
        model = Document
        fields = [
            'client', 'bail', 'locataire', 'bien',
            'nom', 'type_document', 'fichier',
            'date_document', 'date_expiration', 'description'
        ]
        widgets = {
            'client': forms.Select(attrs={'class': 'form-select'}),
            'bail': forms.Select(attrs={'class': 'form-select'}),
            'locataire': forms.Select(attrs={'class': 'form-select'}),
            'bien': forms.Select(attrs={'class': 'form-select'}),
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'type_document': forms.Select(attrs={'class': 'form-select'}),
            'fichier': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'date_document': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'date_expiration': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

    def __init__(self, user, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Limiter l’accès aux clients et leurs données
        self.fields['client'].queryset = user.get_accessible_clients()
        self.fields['bail'].queryset = Bail.objects.filter(unite_locative__bien__client__in=user.get_accessible_clients())
        self.fields['locataire'].queryset = Locataire.objects.filter(client__in=user.get_accessible_clients())
        self.fields['bien'].queryset = BienImmobilier.objects.filter(client__in=user.get_accessible_clients())
