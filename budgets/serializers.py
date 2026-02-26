# budgets/serializers.py
from rest_framework import serializers
from .models import Budget
from categories.serializers import CategorySerializer


class BudgetSerializer(serializers.ModelSerializer):
    category_details = CategorySerializer(source='category', read_only=True)
    spent_amount = serializers.DecimalField(
        max_digits=12, decimal_places=0, read_only=True)
    percentage_used = serializers.FloatField(read_only=True)
    remaining = serializers.DecimalField(
        max_digits=12, decimal_places=0, read_only=True)
    status = serializers.CharField(read_only=True)

    class Meta:
        model = Budget
        fields = ('id', 'name', 'category', 'category_details', 'amount', 'period',
                  'start_date', 'end_date', 'is_active', 'alert_threshold',
                  'spent_amount', 'percentage_used', 'remaining', 'status',
                  'created_at', 'updated_at')
        read_only_fields = ('id', 'created_at', 'updated_at')

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Amount must be greater than 0")
        return value
