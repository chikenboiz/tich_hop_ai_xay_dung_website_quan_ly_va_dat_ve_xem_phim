from django.contrib import admin
from django.urls import path, include # Thêm include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('allauth.urls')),
    path('chatbot/', include('chatbot.urls')), # Thêm dòng này
    path('', include('bookings.urls')), # Kết nối app bookings
    path('manager/', include('bookings.manager_urls')), # Manager Dashboard
]

# Dòng này cực kỳ quan trọng để hiển thị được ảnh Poster
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)