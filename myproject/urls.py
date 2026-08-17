"""
URL configuration for myproject.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from myapp.views import serve_manifest, serve_serviceworker

urlpatterns = [
    path('admin/', admin.site.urls),

    # PWA files at root level
    path('manifest.json', serve_manifest, name='manifest_json'),
    path('serviceworker.js', serve_serviceworker, name='serviceworker_js'),

    # All Application Routes (from myapp)
    path('', include('myapp.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
