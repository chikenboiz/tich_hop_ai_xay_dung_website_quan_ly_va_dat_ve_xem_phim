from allauth.account.adapter import DefaultAccountAdapter
from django.shortcuts import resolve_url
from django.conf import settings

class RoleRedirectAdapter(DefaultAccountAdapter):
    def get_login_redirect_url(self, request):
        if hasattr(request.user, 'profile'):
            role = request.user.profile.role
            if role == 'manager':
                return '/manager/'
            elif role == 'staff':
                return '/pos/'
        
        if request.user.is_superuser:
            return '/admin/'
            
        return resolve_url(settings.LOGIN_REDIRECT_URL)
