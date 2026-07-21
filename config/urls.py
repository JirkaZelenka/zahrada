from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('apps.dashboard.urls')),
    path('rostliny/', include('apps.plants.urls')),
    path('lokace/', include('apps.garden.urls')),
    path('kalendar/', include('apps.calendar_app.urls')),
    path(
        'prihlaseni/',
        auth_views.LoginView.as_view(template_name='registration/login.html'),
        name='login',
    ),
    path('odhlaseni/', auth_views.LogoutView.as_view(), name='logout'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
