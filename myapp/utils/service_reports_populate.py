from django.db.models import Q
import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.db import transaction, IntegrityError
from django.utils import timezone
from datetime import datetime
from ..models import *
from django.utils import timezone
import pytz




# @csrf_exempt
# @login_required
# def service_reports_populates(request):
#     if request.method == 'GET':
#         try:
#             branch_id = request.GET.get('branch_id')
#             job_sheet_id = request.GET.get('job_sheet_id')
            
#             if not branch_id or not job_sheet_id:
#                 return JsonResponse({
#                     'status': 'error',
#                     'message': 'branch_id and job_sheet_id are required'
#                 }, status=400)

#             try:
#                 branch = Branch.objects.get(id=branch_id)
#             except Branch.DoesNotExist:
#                 return JsonResponse({
#                     'status': 'error',
#                     'message': 'Branch not found'
#                 }, status=404)
            

#             try:
#                 job_sheet = JobSheet.objects.get(
#                     id=job_sheet_id,
#                     branch=branch
#                 )
#             except JobSheet.DoesNotExist:
#                 return JsonResponse({
#                     'status': 'error',
#                     'message': 'Job sheet not found'
#                 }, status=404)
            
#             with transaction.atomic():
#                 customer = job_sheet.customer
#                 customer_data = {
#                     'name': f"{customer.first_name or ''} {customer.last_name or ''}".strip(),
#                     'mobile': customer.mobile_number,
#                     'alternate_mobile_no':customer.alternate_mobile_number,
#                     'email': customer.email_id,
#                     'address': f"{customer.address1 or '-'}".strip(', '),
#                     'address2': f"{customer.address2 or '-'}".strip(', '),
#                 }
                
#                 product = job_sheet.product
#                 product_data = {
#                     'type': product.product_type,
#                     'brand': product.brand,
#                     'color': product.color,
#                     'status':product.status,
#                     'product_condition': product.product_condition,
#                     "password_lock_pattern":product.password_info,
#                     'configuration': product.configuration,
#                     'model': product.model_name,
#                     'model_number':product.model_number,
#                     'serial': product.serial_number_1,
#                     'serial_2': product.serial_number_2,
#                     'problems': product.reported_problems if product.reported_problems else [],
#                     'estimated_cost': float(product.estimated_cost) if product.estimated_cost else 0.0,
#                     'advance_paid': float(product.advance_paid) if product.advance_paid else 0.0,
#                     'created_by_id': product.created_by_id if hasattr(product, 'created_by_id') else None,
#                     'created_by_name': f"{product.created_by.first_name} {product.created_by.last_name}".strip() if hasattr(product, 'created_by') and product.created_by else None,
#                     'created_by_role': product.created_by.profile.role if hasattr(product, 'created_by') and product.created_by and hasattr(product.created_by, 'profile') else None,
#                 }
                
#                 received_items = job_sheet.received_items.all()
#                 received_items_data = [
#                     {
#                         'item_name': item.item_name,
#                         'reference_number': item.reference_number
#                     }
#                     for item in received_items
#                 ]
                
#                 items_string = ", ".join([item['item_name'] for item in received_items_data if item['item_name']])

#                 product_data['items'] = items_string
                
#                 branch_data = {
#                     'name': branch.name,
#                     'address': getattr(branch, 'address', ''),
#                     'contact_no': getattr(branch, 'contact_no', getattr(branch, 'contact_no', '')),
#                     'email': getattr(branch, 'email', ''),
#                 }
                

#                 job_sheet_data = {
#                     'number': job_sheet.job_sheet_number,
#                     'service_type': job_sheet.service_type,
#                     'status': job_sheet.current_status,
#                     'assigned_to': job_sheet.current_assignee.get_full_name() if job_sheet.current_assignee else '',
#                     'expected_date': job_sheet.expected_completion_date.strftime('%Y-%m-%d') if job_sheet.expected_completion_date else '',
#                     'created_date': job_sheet.created_at.astimezone(pytz.timezone('Asia/Kolkata')).strftime('%Y-%m-%d %I:%M:%S.%f %p'),
#                 }
                
#                 response_data = {
#                     'status': 'success',
#                     'message': 'Details fetched successfully',
#                     'branch': branch_data,
#                     'customer': customer_data,
#                     'product': product_data,
#                     'job_sheet': job_sheet_data,
#                     'received_items': received_items_data, 
#                 }
                
#                 return JsonResponse(response_data, status=200)
                
#         except Exception as e:
#             return JsonResponse({
#                 'status': 'error',
#                 'message': f'Failed to fetch details: {str(e)}'
#             }, status=500)
    
#     return JsonResponse({
#         'status': 'error',
#         'message': 'Only GET method is allowed'
#     }, status=405)

@csrf_exempt
@login_required
def service_reports_populates(request):
    if request.method == 'GET':
        try:
            branch_id = request.GET.get('branch_id')
            job_sheet_id = request.GET.get('job_sheet_id')
            
            if not branch_id or not job_sheet_id:
                return JsonResponse({
                    'status': 'error',
                    'message': 'branch_id and job_sheet_id are required'
                }, status=400)

            try:
                branch = Branch.objects.get(id=branch_id)
            except Branch.DoesNotExist:
                return JsonResponse({
                    'status': 'error',
                    'message': 'Branch not found'
                }, status=404)
            

            try:
                job_sheet = JobSheet.objects.get(
                    id=job_sheet_id,
                    branch=branch
                )
            except JobSheet.DoesNotExist:
                return JsonResponse({
                    'status': 'error',
                    'message': 'Job sheet not found'
                }, status=404)
            
            with transaction.atomic():
                customer = job_sheet.customer
                customer_data = {
                    'name': f"{customer.first_name or ''} {customer.last_name or ''}".strip(),
                    'mobile': customer.mobile_number,
                    'alternate_mobile_no': customer.alternate_mobile_number,
                    'email': customer.email_id,
                    'address': f"{customer.address1 or '-'}".strip(', '),
                    'address2': f"{customer.address2 or '-'}".strip(', '),
                }
                
                product = job_sheet.product
                product_data = {
                    'type': product.product_type,
                    'brand': product.brand,
                    'color': product.color,
                    'status': product.status,
                    'product_condition': product.product_condition,
                    "password_lock_pattern": product.password_info,
                    'configuration': product.configuration,
                    'model': product.model_name,
                    'model_number': product.model_number,
                    'serial': product.serial_number_1,
                    'serial_2': product.serial_number_2,
                    'problems': product.reported_problems if product.reported_problems else [],
                    'estimated_cost': float(product.estimated_cost) if product.estimated_cost else 0.0,
                    'advance_paid': float(product.advance_paid) if product.advance_paid else 0.0,
                    'created_by_id': product.created_by_id if hasattr(product, 'created_by_id') else None,
                    'created_by_name': f"{product.created_by.first_name} {product.created_by.last_name}".strip() if hasattr(product, 'created_by') and product.created_by else None,
                    'created_by_role': product.created_by.profile.role if hasattr(product, 'created_by') and product.created_by and hasattr(product.created_by, 'profile') else None,
                }
                
                received_items = job_sheet.received_items.all()
                received_items_data = [
                    {
                        'item_name': item.item_name,
                        'reference_number': item.reference_number
                    }
                    for item in received_items
                ]
                
                items_string = ", ".join([item['item_name'] for item in received_items_data if item['item_name']])
                product_data['items'] = items_string
                
                branch_data = {
                    'name': branch.name,
                    'address': getattr(branch, 'address', ''),
                    'contact_no': getattr(branch, 'contact_no', getattr(branch, 'contact_no', '')),
                    'email': getattr(branch, 'email', ''),
                }
                

                job_sheet_data = {
                    'number': job_sheet.job_sheet_number,
                    'service_type': job_sheet.service_type,
                    'status': job_sheet.current_status,
                    'assigned_to': job_sheet.current_assignee.get_full_name() if job_sheet.current_assignee else '',
                    'expected_date': job_sheet.expected_completion_date.strftime('%Y-%m-%d') if job_sheet.expected_completion_date else '',
                    'created_date': job_sheet.created_at.astimezone(pytz.timezone('Asia/Kolkata')).strftime('%Y-%m-%d %I:%M:%S.%f %p'),
                }
                
                # Get Initial Check Information
                initial_check_data = None
                try:
                    initial_check = InitialCheckInformation.objects.get(job_sheet=job_sheet)
                    initial_check_data = {
                        'initial_check_date': initial_check.initial_check_date.strftime('%Y-%m-%d') if initial_check.initial_check_date else None,
                        'revised_estimate': float(initial_check.revised_estimate) if initial_check.revised_estimate else None,
                        'problem_diagnosed': initial_check.problem_diagnosed,
                        'move_to': initial_check.move_to,
                        'move_to_display': initial_check.get_move_to_display() if initial_check.move_to else None,
                        'send_notification': initial_check.send_notification,
                        'created_by': f"{initial_check.created_by.first_name} {initial_check.created_by.last_name}".strip() if initial_check.created_by else None,
                        'updated_by': f"{initial_check.updated_by.first_name} {initial_check.updated_by.last_name}".strip() if initial_check.updated_by else None,
                        'created_at': initial_check.created_at.astimezone(pytz.timezone('Asia/Kolkata')).strftime('%Y-%m-%d %I:%M:%S %p') if initial_check.created_at else None,
                        'updated_at': initial_check.updated_at.astimezone(pytz.timezone('Asia/Kolkata')).strftime('%Y-%m-%d %I:%M:%S %p') if initial_check.updated_at else None,
                    }
                except InitialCheckInformation.DoesNotExist:
                    initial_check_data = None
                
                # Get Service Information
                service_info_data = None
                try:
                    service_info = ServiceInformation.objects.get(job_sheet=job_sheet)
                    service_info_data = {
                        'service_date': service_info.service_date.strftime('%Y-%m-%d') if service_info.service_date else None,
                        'internal_remarks': service_info.internal_remarks,
                        'customer_remarks': service_info.customer_remarks,
                        'send_notifications': service_info.send_notifications,
                        'created_at': service_info.created_at.astimezone(pytz.timezone('Asia/Kolkata')).strftime('%Y-%m-%d %I:%M:%S %p') if service_info.created_at else None,
                        'updated_at': service_info.updated_at.astimezone(pytz.timezone('Asia/Kolkata')).strftime('%Y-%m-%d %I:%M:%S %p') if service_info.updated_at else None,
                    }
                    
                    # Get Spare Parts for this Service Information
                    spare_parts_data = []
                    spare_parts = ServiceSparePart.objects.filter(service_info=service_info)
                    for part in spare_parts:
                        spare_parts_data.append({
                            'part_name': part.part_name,
                            'part_type': part.part_type,
                            'status': part.status,
                            'warranty': part.warranty,
                            'warranty_display': part.get_warranty_display() if hasattr(part, 'get_warranty_display') else part.warranty,
                            'batch': part.batch,
                            'hsn_code': part.hsn_code,
                            'serial_no': part.serial_no,
                            'new_warranty_details': part.new_warranty_details,
                            'rate': float(part.rate) if part.rate else 0.0,
                            'quantity': part.quantity,
                            'total_amount': float(part.rate * part.quantity) if part.rate and part.quantity else 0.0,
                        })
                    
                    service_info_data['spare_parts'] = spare_parts_data
                    
                except ServiceInformation.DoesNotExist:
                    service_info_data = None
                
                response_data = {
                    'status': 'success',
                    'message': 'Details fetched successfully',
                    'branch': branch_data,
                    'customer': customer_data,
                    'product': product_data,
                    'job_sheet': job_sheet_data,
                    'received_items': received_items_data,
                    'initial_check': initial_check_data,
                    'service_info': service_info_data,
                }
                
                return JsonResponse(response_data, status=200)
                
        except Exception as e:
            return JsonResponse({
                'status': 'error',
                'message': f'Failed to fetch details: {str(e)}'
            }, status=500)
    
    return JsonResponse({
        'status': 'error',
        'message': 'Only GET method is allowed'
    }, status=405)