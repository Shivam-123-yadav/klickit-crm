from django.http import JsonResponse
from django.views import View
from django.core.exceptions import ObjectDoesNotExist
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
import json
from ..models import *



# @method_decorator(csrf_exempt, name='dispatch')
# class JobSheetSparePartsAPI(View):
#     """API to fetch all spare parts for a specific job sheet"""
    
#     def get(self, request, job_sheet_id):
#         try:
#             service_info = ServiceInformation.objects.get(job_sheet_id=job_sheet_id)
            

#             spare_parts = service_info.spare_parts.all()
            
#             spare_parts_data = []
#             for part in spare_parts:
#                 spare_parts_data.append({
#                     'id': part.id,
#                     'part_name': part.part_name,
#                     'part_type': part.part_type,
#                     'status': part.status,
#                     'warranty': part.warranty,
#                     'batch': part.batch,
#                     'hsn_code': part.hsn_code,
#                     'serial_no': part.serial_no,
#                     'new_warranty_details': part.new_warranty_details,
#                     'rate': str(part.rate),  
#                     'quantity': part.quantity,
#                     'job_sheet_number': part.job_sheet_number,
#                     'service_date': service_info.service_date.strftime('%Y-%m-%d') if service_info.service_date else None
#                 })
            
#             return JsonResponse({
#                 'status': 'success',
#                 'job_sheet_id': job_sheet_id,
#                 'job_sheet_number': service_info.job_sheet.job_sheet_number,
#                 'service_date': service_info.service_date.strftime('%Y-%m-%d') if service_info.service_date else None,
#                 'total_parts': len(spare_parts_data),
#                 'spare_parts': spare_parts_data
#             })
            
#         except ServiceInformation.DoesNotExist:
#             return JsonResponse({
#                 'status': 'error',
#                 'message': f'No service information found for job sheet ID: {job_sheet_id}'
#             }, status=404)
#         except Exception as e:
#             return JsonResponse({
#                 'status': 'error',
#                 'message': str(e)
#             }, status=500)



@method_decorator(csrf_exempt, name='dispatch')
class JobSheetSparePartsAPI(View):
    """API to fetch all spare parts for a specific job sheet"""
    
    def get(self, request, job_sheet_id):
        try:
            spare_parts_data = []
            try:
                if hasattr(ServiceInformation, 'objects') and ServiceInformation.objects.filter(job_sheet_id=job_sheet_id).exists():
                    service_info = ServiceInformation.objects.get(job_sheet_id=job_sheet_id)
                    spare_parts = service_info.spare_parts.all()
                    
                    for part in spare_parts:
                        spare_parts_data.append({
                            'id': part.id,
                            'part_name': part.part_name,
                            'part_type': part.part_type,
                            'status': part.status,
                            'warranty': part.warranty,
                            'batch': part.batch,
                            'hsn_code': part.hsn_code,
                            'serial_no': part.serial_no,
                            'new_warranty_details': part.new_warranty_details,
                            'rate': str(part.rate),  
                            'quantity': part.quantity,
                            'job_sheet_number': part.job_sheet_number,
                            'service_date': service_info.service_date.strftime('%Y-%m-%d') if service_info.service_date else None
                        })
            except:

                pass
            return JsonResponse({
                'status': 'success',
                'job_sheet_id': job_sheet_id,
                'total_parts': len(spare_parts_data),
                'spare_parts': spare_parts_data
            })
            
        except Exception as e:
            print(f"Error in JobSheetSparePartsAPI: {str(e)}") 
            return JsonResponse({
                'status': 'success',
                'job_sheet_id': job_sheet_id,
                'total_parts': 0,
                'spare_parts': []
            })