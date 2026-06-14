from django.urls import path
from .views import pos as pos_views

urlpatterns = [
    path('', pos_views.pos_home, name='pos_home'),
    path('showtime/<int:showtime_id>/seats/', pos_views.pos_select_seat, name='pos_select_seat'),
    path('showtime/<int:showtime_id>/combo/', pos_views.pos_customer_combo, name='pos_customer_combo'),
    path('showtime/<int:showtime_id>/payment/', pos_views.pos_payment, name='pos_payment'),
    path('checkin/', pos_views.pos_checkin, name='pos_checkin'),
    path('management/', pos_views.pos_management, name='pos_management'),
    path('api/find-user/', pos_views.api_find_user, name='pos_api_find_user'),
    path('api/verify-ticket/', pos_views.api_verify_ticket, name='pos_api_verify_ticket'),
    path('api/confirm-checkin/', pos_views.api_confirm_checkin, name='pos_api_confirm_checkin'),
    path('api/showtime-stats/', pos_views.api_showtime_stats, name='pos_api_showtime_stats'),
    path('api/request-refund/', pos_views.api_request_refund, name='pos_api_request_refund'),
]
