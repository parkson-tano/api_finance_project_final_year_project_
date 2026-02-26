# transactions/views.py
from rest_framework import viewsets, permissions, status, decorators
from rest_framework.response import Response
from django.db.models import Sum, Q, Count, Avg
from django.utils import timezone
from datetime import timedelta
from .models import Transaction
from .serializers import TransactionSerializer
from categories.models import Category


class TransactionViewSet(viewsets.ModelViewSet):
    serializer_class = TransactionSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['type', 'category', 'date']
    search_fields = ['description', 'merchant', 'notes']
    ordering_fields = ['date', 'amount', 'created_at']

    def get_queryset(self):
        return Transaction.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @decorators.action(detail=False, methods=['get'])
    def summary(self, request):
        """Get transaction summary for current period"""
        transactions = self.get_queryset()

        # Date filter
        days = int(request.query_params.get('days', 30))
        if days:
            start_date = timezone.now().date() - timedelta(days=days)
            transactions = transactions.filter(date__gte=start_date)

        # Calculate totals
        totals = transactions.aggregate(
            total_income=Sum('amount', filter=Q(type='income')),
            total_expenses=Sum('amount', filter=Q(type='expense')),
            count=Count('id'),
            avg_amount=Avg('amount')
        )

        total_income = totals['total_income'] or 0
        total_expenses = totals['total_expenses'] or 0

        return Response({
            'period_days': days,
            'total_income': total_income,
            'total_expenses': total_expenses,
            'balance': total_income - total_expenses,
            'transaction_count': totals['count'],
            'average_transaction': totals['avg_amount'] or 0,
            'savings_rate': (total_income - total_expenses) / total_income * 100 if total_income > 0 else 0
        })

    @decorators.action(detail=False, methods=['get'])
    def monthly(self, request):
        """Get monthly breakdown"""
        months = int(request.query_params.get('months', 6))
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=30 * months)

        transactions = self.get_queryset().filter(
            date__gte=start_date,
            date__lte=end_date
        )

        monthly_data = []
        current_date = start_date.replace(day=1)

        while current_date <= end_date:
            next_date = (current_date + timedelta(days=32)).replace(day=1)

            month_tx = transactions.filter(
                date__gte=current_date,
                date__lt=next_date
            )

            income = month_tx.filter(type='income').aggregate(
                Sum('amount'))['amount__sum'] or 0
            expenses = month_tx.filter(type='expense').aggregate(
                Sum('amount'))['amount__sum'] or 0

            monthly_data.append({
                'month': current_date.strftime('%b'),
                'year': current_date.year,
                'full_month': current_date.strftime('%B %Y'),
                'income': income,
                'expenses': expenses,
                'savings': income - expenses,
                'count': month_tx.count()
            })

            current_date = next_date

        return Response(monthly_data)

    @decorators.action(detail=False, methods=['get'])
    def by_category(self, request):
        """Get transactions grouped by category"""
        period = request.query_params.get('period', 'month')

        today = timezone.now().date()
        if period == 'month':
            start_date = today.replace(day=1)
        elif period == 'quarter':
            start_date = today - timedelta(days=90)
        elif period == 'year':
            start_date = today.replace(month=1, day=1)
        else:
            start_date = today - timedelta(days=30)

        transactions = self.get_queryset().filter(
            date__gte=start_date,
            date__lte=today
        )

        # Group by category
        category_data = []
        categories = Category.objects.filter(
            Q(user=request.user) | Q(is_default=True)
        ).distinct()

        for category in categories:
            cat_transactions = transactions.filter(category=category)
            total = cat_transactions.aggregate(
                total=Sum('amount'))['total'] or 0
            count = cat_transactions.count()

            if total > 0:
                category_data.append({
                    'category_id': category.id,
                    'category_name': category.name,
                    'category_icon': category.icon,
                    'category_color': category.color,
                    'total': total,
                    'count': count,
                    'type': category.type
                })

        return Response({
            'period': period,
            'start_date': start_date,
            'end_date': today,
            'categories': sorted(category_data, key=lambda x: x['total'], reverse=True)
        })
