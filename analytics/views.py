# analytics/views.py
from rest_framework import viewsets, permissions, decorators
from rest_framework.response import Response
from django.db.models import Sum, Q, Count, Avg
from django.utils import timezone
from datetime import timedelta, datetime
from collections import defaultdict
from transactions.models import Transaction
from categories.models import Category
from budgets.models import Budget


class AnalyticsViewSet(viewsets.GenericViewSet):
    permission_classes = [permissions.IsAuthenticated]

    @decorators.action(detail=False, methods=['get'])
    def dashboard(self, request):
        """Main dashboard analytics"""
        user = request.user
        today = timezone.now().date()

        # Current month
        month_start = today.replace(day=1)
        month_transactions = Transaction.objects.filter(
            user=user,
            date__gte=month_start,
            date__lte=today
        )

        month_income = month_transactions.filter(
            type='income').aggregate(Sum('amount'))['amount__sum'] or 0
        month_expenses = month_transactions.filter(
            type='expense').aggregate(Sum('amount'))['amount__sum'] or 0

        # Last month
        last_month_end = month_start - timedelta(days=1)
        last_month_start = last_month_end.replace(day=1)

        last_month_transactions = Transaction.objects.filter(
            user=user,
            date__gte=last_month_start,
            date__lte=last_month_end
        )

        last_month_income = last_month_transactions.filter(
            type='income').aggregate(Sum('amount'))['amount__sum'] or 0
        last_month_expenses = last_month_transactions.filter(
            type='expense').aggregate(Sum('amount'))['amount__sum'] or 0

        # Calculate changes
        income_change = ((month_income - last_month_income) /
                         last_month_income * 100) if last_month_income > 0 else 0
        expense_change = ((month_expenses - last_month_expenses) /
                          last_month_expenses * 100) if last_month_expenses > 0 else 0

        # Top expense categories
        top_expenses = Transaction.objects.filter(
            user=user,
            type='expense',
            date__gte=month_start,
            date__lte=today
        ).values('category').annotate(
            total=Sum('amount')
        ).order_by('-total')[:5]

        categories_data = []
        for item in top_expenses:
            if item['category']:
                category = Category.objects.get(id=item['category'])
                categories_data.append({
                    'id': category.id,
                    'name': category.name,
                    'icon': category.icon,
                    'color': category.color,
                    'total': item['total']
                })

        # Recent transactions
        recent = Transaction.objects.filter(
            user=user
        ).order_by('-date', '-created_at')[:10]

        recent_data = [{
            'id': t.id,
            'description': t.description,
            'amount': t.amount,
            'type': t.type,
            'date': t.date,
            'category': t.category.name if t.category else 'Other',
            'category_icon': t.category.icon if t.category else '📦',
            'category_color': t.category.color if t.category else 'gray'
        } for t in recent]

        # Budget summary
        budgets = Budget.objects.filter(user=user, is_active=True)
        budget_status = {
            'good': 0,
            'warning': 0,
            'exceeded': 0
        }

        for budget in budgets:
            budget_status[budget.status] += 1

        return Response({
            'current_month': {
                'income': month_income,
                'expenses': month_expenses,
                'savings': month_income - month_expenses,
                'transaction_count': month_transactions.count()
            },
            'changes': {
                'income': round(income_change, 1),
                'expenses': round(expense_change, 1)
            },
            'top_categories': categories_data,
            'recent_transactions': recent_data,
            'budget_status': budget_status,
            'total_budgets': budgets.count()
        })

    @decorators.action(detail=False, methods=['get'])
    def spending_trends(self, request):
        """Monthly spending trends"""
        user = request.user
        months = int(request.query_params.get('months', 6))

        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=30 * months)

        transactions = Transaction.objects.filter(
            user=user,
            date__gte=start_date,
            date__lte=end_date
        ).order_by('date')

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
                'income': income,
                'expenses': expenses,
                'savings': income - expenses
            })

            current_date = next_date

        # Calculate trends
        if len(monthly_data) >= 2:
            current = monthly_data[-1]
            previous = monthly_data[-2]

            trends = {
                'income': ((current['income'] - previous['income']) / previous['income'] * 100) if previous['income'] > 0 else 0,
                'expenses': ((current['expenses'] - previous['expenses']) / previous['expenses'] * 100) if previous['expenses'] > 0 else 0,
                'savings': ((current['savings'] - previous['savings']) / previous['savings'] * 100) if previous['savings'] > 0 else 0
            }
        else:
            trends = {'income': 0, 'expenses': 0, 'savings': 0}

        return Response({
            'months': monthly_data,
            'trends': trends
        })

    @decorators.action(detail=False, methods=['get'])
    def category_breakdown(self, request):
        """Spending breakdown by category"""
        user = request.user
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

        # Get expense categories with totals
        expenses = Transaction.objects.filter(
            user=user,
            type='expense',
            date__gte=start_date,
            date__lte=today
        ).values('category').annotate(
            total=Sum('amount'),
            count=Count('id')
        ).order_by('-total')

        total_expenses = sum(item['total']
                             for item in expenses if item['total'])

        categories = []
        for item in expenses:
            if item['category']:
                category = Category.objects.get(id=item['category'])
                categories.append({
                    'id': category.id,
                    'name': category.name,
                    'icon': category.icon,
                    'color': category.color,
                    'total': item['total'],
                    'count': item['count'],
                    'percentage': (item['total'] / total_expenses * 100) if total_expenses > 0 else 0
                })

        # Get income summary
        income = Transaction.objects.filter(
            user=user,
            type='income',
            date__gte=start_date,
            date__lte=today
        ).aggregate(
            total=Sum('amount'),
            count=Count('id')
        )

        return Response({
            'period': period,
            'start_date': start_date,
            'end_date': today,
            'total_expenses': total_expenses,
            'total_income': income['total'] or 0,
            'income_count': income['count'] or 0,
            'categories': categories,
            'top_category': categories[0] if categories else None
        })

    @decorators.action(detail=False, methods=['get'])
    def spending_patterns(self, request):
        """Analyze spending patterns by day/time"""
        user = request.user
        days = int(request.query_params.get('days', 30))

        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=days)

        transactions = Transaction.objects.filter(
            user=user,
            type='expense',
            date__gte=start_date,
            date__lte=end_date
        )

        # Day of week analysis
        day_names = ['Monday', 'Tuesday', 'Wednesday',
                     'Thursday', 'Friday', 'Saturday', 'Sunday']
        day_data = []

        for day in range(7):
            day_tx = [t for t in transactions if t.date.weekday() == day]
            total = sum(t.amount for t in day_tx)
            count = len(day_tx)

            day_data.append({
                'day': day_names[day],
                'total': total,
                'count': count,
                'average': total / count if count > 0 else 0
            })

        # Time of day analysis
        time_slots = {
            'morning': (5, 12),
            'afternoon': (12, 17),
            'evening': (17, 21),
            'night': (21, 5)
        }

        time_data = []
        for slot_name, (start, end) in time_slots.items():
            if start < end:
                slot_tx = [t for t in transactions if start <=
                           t.created_at.hour < end]
            else:
                slot_tx = [t for t in transactions if t.created_at.hour >=
                           start or t.created_at.hour < end]

            total = sum(t.amount for t in slot_tx)
            count = len(slot_tx)

            time_data.append({
                'slot': slot_name.capitalize(),
                'total': total,
                'count': count,
                'average': total / count if count > 0 else 0
            })

        return Response({
            'by_day': day_data,
            'by_time': time_data,
            'most_active_day': max(day_data, key=lambda x: x['total']),
            'most_active_time': max(time_data, key=lambda x: x['total'])
        })

    @decorators.action(detail=False, methods=['get'])
    def budget_performance(self, request):
        """Analyze budget performance"""
        user = request.user
        budgets = Budget.objects.filter(user=user, is_active=True)

        performance_data = []
        total_budgeted = 0
        total_spent = 0

        for budget in budgets:
            spent = budget.spent_amount
            total_budgeted += budget.amount
            total_spent += spent

            performance_data.append({
                'id': budget.id,
                'name': budget.name,
                'budgeted': budget.amount,
                'spent': spent,
                'remaining': budget.remaining,
                'percentage': budget.percentage_used,
                'status': budget.status,
                'category': budget.category.name if budget.category else 'Overall'
            })

        # Calculate overall metrics
        overall_percentage = (total_spent / total_budgeted *
                              100) if total_budgeted > 0 else 0

        # Budgets by status
        by_status = {
            'good': len([b for b in performance_data if b['status'] == 'good']),
            'warning': len([b for b in performance_data if b['status'] == 'warning']),
            'exceeded': len([b for b in performance_data if b['status'] == 'exceeded'])
        }

        return Response({
            'summary': {
                'total_budgeted': total_budgeted,
                'total_spent': total_spent,
                'total_remaining': total_budgeted - total_spent,
                'overall_percentage': overall_percentage,
                'total_budgets': len(budgets),
                'by_status': by_status
            },
            'budgets': sorted(performance_data, key=lambda x: x['percentage'], reverse=True)
        })

    @decorators.action(detail=False, methods=['get'])
    def insights(self, request):
        """Generate financial insights"""
        user = request.user
        today = timezone.now().date()
        month_start = today.replace(day=1)

        # Get current month data
        month_transactions = Transaction.objects.filter(
            user=user,
            date__gte=month_start,
            date__lte=today
        )

        month_income = month_transactions.filter(
            type='income').aggregate(Sum('amount'))['amount__sum'] or 0
        month_expenses = month_transactions.filter(
            type='expense').aggregate(Sum('amount'))['amount__sum'] or 0

        # Get last month data
        last_month_end = month_start - timedelta(days=1)
        last_month_start = last_month_end.replace(day=1)

        last_month_transactions = Transaction.objects.filter(
            user=user,
            date__gte=last_month_start,
            date__lte=last_month_end
        )

        last_month_expenses = last_month_transactions.filter(
            type='expense').aggregate(Sum('amount'))['amount__sum'] or 0

        insights = []

        # Savings rate insight
        if month_income > 0:
            savings_rate = (month_income - month_expenses) / month_income * 100
            if savings_rate < 20:
                insights.append({
                    'type': 'warning',
                    'title': 'Low Savings Rate',
                    'message': f'Your savings rate is {savings_rate:.1f}%. Try to save at least 20% of your income.',
                    'icon': '⚠️'
                })
            elif savings_rate > 30:
                insights.append({
                    'type': 'success',
                    'title': 'Great Savings!',
                    'message': f"You're saving {savings_rate:.1f}% of your income. Keep it up!",
                    'icon': '🎯'
                })

        # Expense comparison
        if last_month_expenses > 0:
            expense_change = (
                (month_expenses - last_month_expenses) / last_month_expenses) * 100
            if expense_change > 20:
                insights.append({
                    'type': 'warning',
                    'title': 'Spending Increase',
                    'message': f'Your expenses increased by {expense_change:.1f}% compared to last month.',
                    'icon': '📈'
                })
            elif expense_change < -10:
                insights.append({
                    'type': 'success',
                    'title': 'Spending Decrease',
                    'message': f'Great job! Your expenses decreased by {abs(expense_change):.1f}%.',
                    'icon': '📉'
                })

        # Top category insight
        top_category = Transaction.objects.filter(
            user=user,
            type='expense',
            date__gte=month_start,
            date__lte=today
        ).values('category').annotate(
            total=Sum('amount')
        ).order_by('-total').first()

        if top_category and top_category['category']:
            category = Category.objects.get(id=top_category['category'])
            if top_category['total'] > month_income * 0.3:
                insights.append({
                    'type': 'info',
                    'title': 'Large Expense Category',
                    'message': f"Your {category.name} spending is {top_category['total']:,.0f} FCFA this month.",
                    'icon': '💡'
                })

        # Budget insights
        budgets = Budget.objects.filter(user=user, is_active=True)
        for budget in budgets:
            if budget.percentage_used >= 90:
                insights.append({
                    'type': 'warning',
                    'title': f'{budget.name} Budget Alert',
                    'message': f"You've used {budget.percentage_used:.1f}% of your {budget.name} budget.",
                    'icon': '🔔'
                })

        return Response(insights[:5])  # Return top 5 insights
