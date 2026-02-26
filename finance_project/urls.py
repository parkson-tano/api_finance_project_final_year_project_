# finance_project/urls.py
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework import permissions
from drf_yasg.views import get_schema_view
from drf_yasg import openapi
from rest_framework.routers import DefaultRouter
from users.views import UserViewSet
from categories.views import CategoryViewSet
from transactions.views import TransactionViewSet
from budgets.views import BudgetViewSet
from analytics.views import AnalyticsViewSet

router = DefaultRouter()
router.register(r'users', UserViewSet, basename='user')
router.register(r'categories', CategoryViewSet, basename='category')
router.register(r'transactions', TransactionViewSet, basename='transaction')
router.register(r'budgets', BudgetViewSet, basename='budget')
router.register(r'analytics', AnalyticsViewSet, basename='analytics')

schema_view = get_schema_view(
    openapi.Info(
        title="FinanceAI API",
        default_version='v1',
        description="API for AI-Driven Personal Finance Management System",
        contact=openapi.Contact(email="support@financeai.com"),
    ),
    public=True,
    permission_classes=[permissions.AllowAny],
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include(router.urls)),
    path('api/auth/', include('users.auth_urls')),  # Custom auth URLs
    path('api/', include('users.urls')),  # Include user URLs
    path('swagger/', schema_view.with_ui('swagger',
         cache_timeout=0), name='schema-swagger-ui'),
    path('redoc/', schema_view.with_ui('redoc',
         cache_timeout=0), name='schema-redoc'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL,
                          document_root=settings.MEDIA_ROOT)
