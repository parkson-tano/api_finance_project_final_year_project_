# budgets/views.py
from rest_framework import viewsets, permissions, status, decorators
from rest_framework.response import Response
from django.db.models import Sum, Q
from django.utils import timezone
from .models import Budget
from .serializers import BudgetSerializer


class BudgetViewSet(viewsets.ModelViewSet):
    serializer_class = BudgetSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['period', 'is_active', 'category']
    search_fields = ['name']

    def get_queryset(self):
        return Budget.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @decorators.action(detail=False, methods=['get'])
    def summary(self, request):
        """Get budget summary"""
        budgets = self.get_queryset().filter(is_active=True)

        total_budgeted = budgets.aggregate(total=Sum('amount'))['total'] or 0
        total_spent = sum(budget.spent_amount for budget in budgets)

        # Budgets by status
        by_status = {
            'good': 0,
            'warning': 0,
            'exceeded': 0
        }

        budget_list = []
        for budget in budgets:
            status = budget.status
            by_status[status] += 1

            budget_list.append({
                'id': budget.id,
                'name': budget.name,
                'budgeted': budget.amount,
                'spent': budget.spent_amount,
                'remaining': budget.remaining,
                'percentage': budget.percentage_used,
                'status': status,
                'category': budget.category.name if budget.category else None
            })

        return Response({
            'total_budgeted': total_budgeted,
            'total_spent': total_spent,
            'total_remaining': total_budgeted - total_spent,
            'budget_count': budgets.count(),
            'by_status': by_status,
            'budgets': budget_list
        })

    @decorators.action(detail=False, methods=['get'])
    def alerts(self, request):
        """Get budgets nearing or exceeding limit"""
        budgets = self.get_queryset().filter(is_active=True)

        alerts = []
        for budget in budgets:
            percentage = budget.percentage_used
            if percentage >= budget.alert_threshold:
                alerts.append({
                    'id': budget.id,
                    'name': budget.name,
                    'budgeted': budget.amount,
                    'spent': budget.spent_amount,
                    'percentage': percentage,
                    'status': 'exceeded' if percentage >= 100 else 'warning',
                    'message': f"You've used {percentage:.1f}% of your {budget.name} budget"
                })

        return Response(sorted(alerts, key=lambda x: x['percentage'], reverse=True))
