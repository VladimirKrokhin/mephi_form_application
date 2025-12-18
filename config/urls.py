from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include
from django.urls import path
from django.views import defaults as default_views
from django.views.generic import TemplateView

urlpatterns = [
    path("", TemplateView.as_view(template_name="pages/home.html"), name="home"),
    path(
        "about/",
        TemplateView.as_view(template_name="pages/about.html"),
        name="about",
    ),
    # Django Admin, используй {% url 'admin:index' %}
    path(settings.ADMIN_URL, admin.site.urls),
    # Управление пользователем
    path("users/", include("mephi_form_application.users.urls", namespace="users")),
    path("accounts/", include("allauth.urls")),
    # Мои представления
    path(
        "form_application/",
        include(
            "mephi_form_application.form_application_app.urls",
            namespace="form_application_app",
        ),
    ),
    # Медиа файлы
    *static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT),
    path("_nested_admin/", include("nested_admin.urls")),
]


if settings.DEBUG:
    # This allows the error pages to be debugged during development, just visit
    # these url in browser to see how these error pages look like.
    urlpatterns += [
        path(
            "400/",
            default_views.bad_request,
            kwargs={"exception": Exception("Bad Request!")},
        ),
        path(
            "403/",
            default_views.permission_denied,
            kwargs={"exception": Exception("Permission Denied")},
        ),
        path(
            "404/",
            default_views.page_not_found,
            kwargs={"exception": Exception("Page not Found")},
        ),
        path("500/", default_views.server_error),
    ]
    if "debug_toolbar" in settings.INSTALLED_APPS:
        import debug_toolbar

        urlpatterns = [
            path("__debug__/", include(debug_toolbar.urls)),
            *urlpatterns,
        ]
