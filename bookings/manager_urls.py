from django.urls import path
from .views import manager as manager_views

app_name = 'manager'

urlpatterns = [
    path('', manager_views.manager_dashboard, name='dashboard'),
    path('refunds/', manager_views.manager_refunds, name='refunds'),
    path('reports/', manager_views.manager_reports, name='reports'),
    path('staff/', manager_views.manager_staff, name='staff'),
    path('notifications/', manager_views.manager_notifications, name='notifications'),
    path('reviews/', manager_views.manager_reviews, name='reviews'),
]
