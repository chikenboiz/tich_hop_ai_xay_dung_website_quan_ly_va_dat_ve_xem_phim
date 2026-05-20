from django.shortcuts import redirect

class RoleRedirectMiddleware:
    """
    Middleware to redirect users to their respective dashboards immediately after login.
    It uses a session flag '_role_redirected' to ensure they only get redirected once per session.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            # Check if this user has already been redirected in this session
            # 1. Chuyển hướng 1 lần ngay sau khi login
            if not request.session.get('_role_redirected', False):
                request.session['_role_redirected'] = True
                
                if hasattr(request.user, 'profile'):
                    role = request.user.profile.role
                    if role == 'manager':
                        return redirect('/manager/')
                    elif role == 'staff':
                        return redirect('/pos/')
                
                if request.user.is_superuser:
                    return redirect('/admin/')

            # 2. Chặn staff/manager truy cập vào trang Admin (nếu họ lỡ có is_staff=True)
            if request.path.startswith('/admin/') and not request.user.is_superuser:
                if hasattr(request.user, 'profile'):
                    role = request.user.profile.role
                    if role == 'manager':
                        return redirect('/manager/')
                    elif role == 'staff':
                        return redirect('/pos/')
        
        # If user logs out, we should clear the flag (Django clears session on logout anyway)
        response = self.get_response(request)
        return response
