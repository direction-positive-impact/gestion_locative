from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.contrib.auth.forms import AuthenticationForm
from django.urls import reverse_lazy
from django.views.generic import CreateView, UpdateView
from django.contrib.auth.mixins import LoginRequiredMixin
from .models_auth import CustomUser, UserProfile
from .forms import CustomUserCreationForm, UserProfileForm


def login_view(request):
    """Vue de connexion personnalisée"""
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            
            if user is not None and user.actif:
                login(request, user)
                # Mettre à jour la dernière connexion
                from django.utils import timezone
                user.date_derniere_connexion = timezone.now()
                user.save(update_fields=['date_derniere_connexion'])
                
                messages.success(request, f'Bienvenue {user.get_full_name() or user.username}!')
                
                # Redirection selon le rôle
                next_url = request.GET.get('next')
                if next_url:
                    return redirect(next_url)
                elif user.role == 'admin':
                    return redirect('admin:index')
                else:
                    return redirect('dashboard')
            else:
                messages.error(request, 'Compte inactif ou identifiants incorrects.')
        else:
            messages.error(request, 'Identifiants incorrects.')
    else:
        form = AuthenticationForm()
    
    return render(request, 'auth/login.html', {'form': form})


@login_required
def logout_view(request):
    """Vue de déconnexion"""
    username = request.user.username
    logout(request)
    messages.success(request, f'Au revoir {username}!')
    return redirect('login')


@login_required
def profile_view(request):
    """Vue du profil utilisateur"""
    profile, created = UserProfile.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        form = UserProfileForm(request.POST, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profil mis à jour avec succès!')
            return redirect('profile')
    else:
        form = UserProfileForm(instance=profile)
    
    return render(request, 'auth/profile.html', {
        'form': form,
        'profile': profile
    })


class UserCreateView(LoginRequiredMixin, CreateView):
    """Vue de création d'utilisateur (pour les admins)"""
    model = CustomUser
    form_class = CustomUserCreationForm
    template_name = 'auth/user_create.html'
    success_url = reverse_lazy('user_list')
    
    def dispatch(self, request, *args, **kwargs):
        if not request.user.role == 'admin':
            messages.error(request, 'Accès non autorisé.')
            return redirect('dashboard')
        return super().dispatch(request, *args, **kwargs)
    
    def form_valid(self, form):
        messages.success(self.request, 'Utilisateur créé avec succès!')
        return super().form_valid(form)


@login_required
def user_list_view(request):
    """Liste des utilisateurs (pour les admins)"""
    if request.user.role != 'admin':
        messages.error(request, 'Accès non autorisé.')
        return redirect('dashboard')
    
    users = CustomUser.objects.all().order_by('username')
    return render(request, 'auth/user_list.html', {'users': users})


@login_required
@require_http_methods(["POST"])
def toggle_user_status(request, user_id):
    """Active/désactive un utilisateur (AJAX)"""
    if request.user.role != 'admin':
        return JsonResponse({'error': 'Accès non autorisé'}, status=403)
    
    try:
        user = CustomUser.objects.get(id=user_id)
        user.actif = not user.actif
        user.save()
        
        return JsonResponse({
            'success': True,
            'actif': user.actif,
            'message': f'Utilisateur {"activé" if user.actif else "désactivé"}'
        })
    except CustomUser.DoesNotExist:
        return JsonResponse({'error': 'Utilisateur non trouvé'}, status=404)


# Décorateurs personnalisés pour les permissions
from functools import wraps
from django.core.exceptions import PermissionDenied

def role_required(roles):
    """Décorateur pour vérifier le rôle de l'utilisateur"""
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('login')
            
            if isinstance(roles, str):
                allowed_roles = [roles]
            else:
                allowed_roles = roles
            
            if request.user.role not in allowed_roles:
                raise PermissionDenied("Vous n'avez pas les permissions nécessaires.")
            
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator


def client_access_required(view_func):
    """Décorateur pour vérifier l'accès aux données d'un client"""
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        
        # Récupérer l'ID du client depuis les paramètres
        client_id = kwargs.get('client_id') or request.GET.get('client_id')
        
        if client_id:
            from .models import Client
            try:
                client = Client.objects.get(id=client_id)
                if not request.user.has_client_access(client):
                    raise PermissionDenied("Accès non autorisé à ce client.")
            except Client.DoesNotExist:
                raise PermissionDenied("Client non trouvé.")
        
        return view_func(request, *args, **kwargs)
    return _wrapped_view


# Mixin pour les vues basées sur les classes
class RoleRequiredMixin:
    """Mixin pour vérifier le rôle dans les vues basées sur les classes"""
    required_roles = []
    
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        
        if self.required_roles and request.user.role not in self.required_roles:
            raise PermissionDenied("Vous n'avez pas les permissions nécessaires.")
        
        return super().dispatch(request, *args, **kwargs)


class ClientAccessMixin:
    """Mixin pour vérifier l'accès aux données d'un client"""
    
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        
        client_id = kwargs.get('client_id') or request.GET.get('client_id')
        
        if client_id:
            from .models import Client
            try:
                client = Client.objects.get(id=client_id)
                if not request.user.has_client_access(client):
                    raise PermissionDenied("Accès non autorisé à ce client.")
                # Stocker le client dans la vue pour utilisation ultérieure
                self.client = client
            except Client.DoesNotExist:
                raise PermissionDenied("Client non trouvé.")
        
        return super().dispatch(request, *args, **kwargs)

