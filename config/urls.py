from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import RedirectView  # <--- 1. THÊM DÒNG NÀY (Để xử lý chuyển hướng)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/store/', include('store.urls')),

    # <--- 2. THÊM DÒNG NÀY (Nếu đường dẫn trống thì nhảy sang /admin/)
    path('', RedirectView.as_view(url='/admin/', permanent=False)),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)