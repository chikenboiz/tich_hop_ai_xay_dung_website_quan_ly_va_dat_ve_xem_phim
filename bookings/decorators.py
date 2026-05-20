from django.http import HttpResponseForbidden
from django.shortcuts import redirect
from functools import wraps

def manager_required(view_func):
    """
    Decorator for views that checks that the user is logged in and is a manager or superuser.
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        
        if request.user.is_superuser:
            return view_func(request, *args, **kwargs)
            
        if hasattr(request.user, 'profile') and request.user.profile.role in ['manager', 'admin']:
            return view_func(request, *args, **kwargs)
            
        return HttpResponseForbidden("Bạn không có quyền truy cập trang Quản lý (Manager).")
    return _wrapped_view

def staff_required(view_func):
    """
    Decorator for views that checks that the user is logged in and is a staff, manager, or superuser.
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
            
        if request.user.is_superuser or request.user.is_staff:
            return view_func(request, *args, **kwargs)
            
        if hasattr(request.user, 'profile') and request.user.profile.role in ['staff', 'manager', 'admin']:
            return view_func(request, *args, **kwargs)
            
        return HttpResponseForbidden("Bạn không có quyền truy cập trang Nhân viên (Staff/POS).")
    return _wrapped_view

def customer_only(view_func):
    """
    Decorator for views that checks that the user is a normal customer.
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
            
        if request.user.is_superuser:
            return redirect('admin:index')
            
        if hasattr(request.user, 'profile'):
            if request.user.profile.role in ['staff', 'manager', 'admin']:
                # Tự động chuyển hướng staff/manager về đúng trang của họ thay vì block
                if request.user.profile.role == 'manager':
                    return redirect('/manager/')
                return redirect('/pos/')
                
        return view_func(request, *args, **kwargs)
    return _wrapped_view
