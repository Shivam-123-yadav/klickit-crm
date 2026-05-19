from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404
from ..models import *
import json

class JobSheetComponentChargesAPIView(APIView):
    """
    API to get all component charges for a specific job sheet
    """
    
    def get(self, request, jobsheet_id):
        job_sheet = get_object_or_404(JobSheet, id=jobsheet_id)
        

        if not hasattr(job_sheet, 'quotation'):
            return Response(
                {"error": "No quotation found for this job sheet"},
                status=status.HTTP_404_NOT_FOUND
            )
        

        component_charges = QuotationComponentCharge.objects.filter(
            quotation=job_sheet.quotation
        )
        
        component_charges_data = []
        for charge in component_charges:
            component_charges_data.append({
                "id": charge.id,
                "quotation_id": charge.quotation_id,
                "rate_including_tax": charge.rate_including_tax,
                "name": charge.name,
                "batch": charge.batch,
                "warranty": charge.warranty,
                "hsn_code": charge.hsn_code,
                "unit_quantity": charge.unit_quantity,
                "rate": str(charge.rate),  
                "discount_per_unit": str(charge.discount_per_unit),
                "sub_total": str(charge.sub_total),
                "tax_name": charge.tax_name,
                "tax_percentage": str(charge.tax_percentage),
                "tax_amount": str(charge.tax_amount),
                "total": str(charge.total),
                "created_at": charge.created_at.isoformat() if charge.created_at else None,
                "updated_at": charge.updated_at.isoformat() if charge.updated_at else None
            })
        
        return Response({
            "status": "success",
            "message": "Component charges retrieved successfully",
            "data": {
                "jobsheet": {
                    "id": job_sheet.id,
                    "jobsheet_number": job_sheet.job_sheet_number,
                    "service_type": job_sheet.service_type,
                    "current_status": job_sheet.current_status,
                    "customer_id": job_sheet.customer_id,
                    "branch_id": job_sheet.branch_id
                },
                "quotation": {
                    "id": job_sheet.quotation.id,
                    "quotation_number": job_sheet.quotation.quotation_number,
                    "status": job_sheet.quotation.status,
                    "grand_total": str(job_sheet.quotation.grand_total),
                    "valid_until": job_sheet.quotation.valid_until.isoformat() if job_sheet.quotation.valid_until else None
                },
                "component_charges": component_charges_data,
                "total_charges": len(component_charges_data)
            }
        }, status=status.HTTP_200_OK)