import json
from rest_framework import serializers
from .models import JobSheet, JobSheetHistory, Quotation


class CustomerSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    surname = serializers.CharField(allow_blank=True)
    first_name = serializers.CharField(allow_blank=True)
    last_name = serializers.CharField(allow_blank=True)
    full_name = serializers.CharField()
    mobile_number = serializers.CharField(allow_blank=True)
    alternate_mobile_number = serializers.CharField(allow_blank=True)
    email_id = serializers.CharField(allow_blank=True)
    address1 = serializers.CharField(allow_blank=True)
    address2 = serializers.CharField(allow_blank=True)
    gstin = serializers.CharField(allow_blank=True)
    created_at = serializers.DateTimeField(format="%d-%b-%Y")


class ProductSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    product_type = serializers.CharField()
    product_type_display = serializers.SerializerMethodField()
    brand = serializers.CharField()
    model_name = serializers.CharField(allow_blank=True)
    model_number = serializers.CharField(allow_blank=True)
    color = serializers.CharField(allow_blank=True)
    configuration = serializers.CharField(allow_blank=True)
    password_info = serializers.CharField(allow_blank=True)
    serial_number_1 = serializers.CharField(allow_blank=True)
    serial_number_2 = serializers.CharField(allow_blank=True)
    status = serializers.CharField(allow_blank=True)
    warranty_reference = serializers.CharField(allow_blank=True)
    reported_problems = serializers.SerializerMethodField()
    problem_description = serializers.CharField(allow_blank=True)
    product_condition = serializers.CharField(allow_blank=True)
    estimated_cost = serializers.DecimalField(max_digits=12, decimal_places=2)
    advance_paid = serializers.DecimalField(max_digits=12, decimal_places=2)

    def get_product_type_display(self, obj):
        return obj.get_product_type_display()

    def get_reported_problems(self, obj):
        value = obj.reported_problems

        if isinstance(value, list):
            return value

        if isinstance(value, str):
            try:
                parsed = json.loads(value)
                return parsed if isinstance(parsed, list) else []
            except json.JSONDecodeError:
                return []

        return []


class UserInfoSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    username = serializers.CharField()
    first_name = serializers.CharField(allow_blank=True)
    last_name = serializers.CharField(allow_blank=True)
    full_name = serializers.SerializerMethodField()
    email = serializers.EmailField(allow_blank=True)

    def get_full_name(self, obj):
        return obj.get_full_name() or obj.username


class JobSheetHistorySerializer(serializers.ModelSerializer):
    action_by = UserInfoSerializer(read_only=True)
    assignee = UserInfoSerializer(read_only=True)
    sms_sent_at = serializers.DateTimeField(format="%d-%b-%Y %I:%M %p", allow_null=True)
    created_at = serializers.DateTimeField(format="%d-%b-%Y %I:%M %p")

    class Meta:
        model = JobSheetHistory
        fields = [
            "id",
            "action_by",
            "status",
            "assignee",
            "remarks",
            "sms_sent_to_assignee",
            "sms_sent_to_customer",
            "sms_sent_at",
            "created_at",
        ]


class QuotationSerializer(serializers.ModelSerializer):
    created_at = serializers.DateTimeField(format="%d-%b-%Y")
    grand_total = serializers.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        model = Quotation
        fields = [
            "id",
            "quotation_number",
            "status",
            "grand_total",
            "created_at",
        ]


class JobSheetSerializer(serializers.ModelSerializer):
    customer = CustomerSerializer(read_only=True)
    product = ProductSerializer(read_only=True)
    assignee = UserInfoSerializer(source="current_assignee", read_only=True)

    job_sheet_date = serializers.DateField(format="%d-%b-%Y")
    expected_completion_date = serializers.DateField(format="%d-%b-%Y", allow_null=True)
    created_at = serializers.DateTimeField(format="%d-%b-%Y %I:%M %p")
    updated_at = serializers.DateTimeField(format="%d-%b-%Y %I:%M %p")

    tat_days = serializers.SerializerMethodField()
    tat_display = serializers.SerializerMethodField()
    quotations = serializers.SerializerMethodField()
    quotation_count = serializers.SerializerMethodField()
    latest_quotation = serializers.SerializerMethodField()
    quotation_id = serializers.SerializerMethodField()
    history = serializers.SerializerMethodField()
    history_count = serializers.SerializerMethodField()

    created_by_id = serializers.IntegerField(source="created_by.id", allow_null=True)
    created_by_name = serializers.SerializerMethodField()
    updated_by_id = serializers.IntegerField(source="updated_by.id", allow_null=True)
    updated_by_name = serializers.SerializerMethodField()

    class Meta:
        model = JobSheet
        fields = [
            "id",
            "job_sheet_number",
            "job_sheet_date",
            "service_type",
            "current_status",
            "quotation_status",
            "quotations",
            "quotation_count",
            "latest_quotation",
            "quotation_id",
            "tat_days",
            "tat_display",
            "expected_completion_date",
            "send_notifications",
            "created_at",
            "updated_at",
            "customer",
            "product",
            "assignee",
            "created_by_id",
            "created_by_name",
            "updated_by_id",
            "updated_by_name",
            "history",
            "history_count",
        ]

    def get_tat_days(self, obj):
        today = self.context["today"]
        return (today - obj.job_sheet_date).days if obj.job_sheet_date else 0

    def get_tat_display(self, obj):
        days = self.get_tat_days(obj)
        return f"{days} day{'s' if days != 1 else ''}"

    def _get_quotations_list(self, obj):
        """Helper method to safely get quotations list"""
        quotations = getattr(obj, "limited_quotations", None)
        

        if quotations is None:
            return []
        
        if not isinstance(quotations, list):
            return [quotations] if quotations else []
        
        return quotations

    def _get_history_list(self, obj):
        """Helper method to safely get history list"""
        histories = getattr(obj, "limited_history", None)
        

        if histories is None:
            return []

        if not isinstance(histories, list):
            return [histories] if histories else []
        
        return histories

    def get_quotations(self, obj):
        quotations = self._get_quotations_list(obj)
        return QuotationSerializer(quotations, many=True).data

    def get_quotation_count(self, obj):
        """Safely get quotation count - FIXED for NoneType error"""
        quotations = self._get_quotations_list(obj)
        return len(quotations)

    def get_latest_quotation(self, obj):
        """Safely get latest quotation - FIXED for NoneType error"""
        quotations = self._get_quotations_list(obj)
        if quotations:
            return QuotationSerializer(quotations[0]).data
        return None

    def get_quotation_id(self, obj):
        """Safely get quotation ID - FIXED for NoneType error"""
        quotations = self._get_quotations_list(obj)
        if quotations and hasattr(quotations[0], 'id'):
            return quotations[0].id
        return None

    def get_history(self, obj):
        histories = self._get_history_list(obj)
        return JobSheetHistorySerializer(histories[:10], many=True).data

    def get_history_count(self, obj):
        """Safely get history count - FIXED for NoneType error"""
        histories = self._get_history_list(obj)
        return len(histories)

    def get_created_by_name(self, obj):
        return obj.created_by.get_full_name() if obj.created_by else ""

    def get_updated_by_name(self, obj):
        return obj.updated_by.get_full_name() if obj.updated_by else ""