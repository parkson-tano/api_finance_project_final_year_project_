# categories/views.py
from rest_framework import viewsets, permissions, status, decorators
from rest_framework.response import Response
from django.db.models import Q
from .models import Category
from .serializers import CategorySerializer


class CategoryViewSet(viewsets.ModelViewSet):
    serializer_class = CategorySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        queryset = Category.objects.filter(Q(user=user) | Q(is_default=True))

        # Filter by type
        category_type = self.request.query_params.get('type')
        if category_type:
            queryset = queryset.filter(type=category_type)

        return queryset.distinct().order_by('type', 'name')

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def perform_destroy(self, instance):
        if instance.is_default:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Cannot delete default category")
        instance.delete()

    @decorators.action(detail=False, methods=['get'])
    def types(self, request):
        """Get all category types"""
        return Response([
            {'id': 'income', 'name': 'Income'},
            {'id': 'expense', 'name': 'Expense'}
        ])

    @decorators.action(detail=False, methods=['get'])
    def colors(self, request):
        """Get all available colors"""
        return Response(Category.COLOR_CHOICES)

    @decorators.action(detail=False, methods=['get'])
    def stats(self, request):
        """Get category statistics"""
        user = request.user
        from transactions.models import Transaction
        from django.db.models import Sum
        from django.utils import timezone

        # Get current month
        today = timezone.now().date()
        month_start = today.replace(day=1)

        # Get expense categories with totals
        categories = self.get_queryset().filter(type='expense')
        data = []

        for category in categories:
            total = Transaction.objects.filter(
                user=user,
                category=category,
                date__gte=month_start,
                date__lte=today
            ).aggregate(total=Sum('amount'))['total'] or 0

            if total > 0:
                data.append({
                    'id': category.id,
                    'name': category.name,
                    'icon': category.icon,
                    'color': category.color,
                    'total': total
                })

        return Response(sorted(data, key=lambda x: x['total'], reverse=True))
