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
import json
import ast

# https://crm.klickitsolutions.in/populate_details_pdf?branch_id=1&job_sheet_id=6



def clean_problems_list(problems_value):
    if not problems_value:
        return []
    if isinstance(problems_value, list):
        return problems_value
    if isinstance(problems_value, str):
        try:
            parsed = json.loads(problems_value)
            if isinstance(parsed, list):
                return parsed
        except json.JSONDecodeError:
            pass
        try:
            parsed = ast.literal_eval(problems_value)
            if isinstance(parsed, list):
                return parsed
        except (ValueError, SyntaxError):
            pass
    if isinstance(problems_value, str):
        return [problems_value] if problems_value.strip() else []
    
    return []




@csrf_exempt
@login_required
def populate_details_pdf(request):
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
                

                product_images_data = []
                try:
                    product_images = product.images.all()  
                    for img_obj in product_images:
                        images_list = []
                        for i in range(1, 11):
                            image_field = getattr(img_obj, f'image{i}')
                            if image_field and image_field.name:
                                images_list.append(request.build_absolute_uri(image_field.url))
                        
                        if images_list:  
                            product_images_data.append({
                                'id': img_obj.id,
                                'images': images_list,
                                'condition': img_obj.condition_of_product,
                                'image_date': img_obj.image_date.strftime('%Y-%m-%d') if img_obj.image_date else None,
                                'images_count': len(images_list)
                            })
                except Exception as e:
                    print(f"Error fetching product images: {e}")
                    product_images_data = []
                
                product_data = {
                    'type': product.product_type,
                    'brand': product.brand,
                    'color': product.color,
                    'product_condition': product.product_condition,
                    "password_lock_pattern": product.password_info,
                    'configuration': product.configuration,
                    "product_status":product.status,
                    'model': product.model_name,
                    'model_number': product.model_number,
                    'serial': product.serial_number_1,
                    'serial_2': product.serial_number_2,
                    # 'problems': product.reported_problems if product.reported_problems else [],
                    'problems': clean_problems_list(product.reported_problems),
                    'estimated_cost': float(product.estimated_cost) if product.estimated_cost else 0.0,
                    'advance_paid': float(product.advance_paid) if product.advance_paid else 0.0,
                    'created_by_id': product.created_by_id if hasattr(product, 'created_by_id') else None,
                    'created_by_name': f"{product.created_by.first_name} {product.created_by.last_name}".strip() if hasattr(product, 'created_by') and product.created_by else None,
                    'created_by_role': product.created_by.profile.role if hasattr(product, 'created_by') and product.created_by and hasattr(product.created_by, 'profile') else None,
                    'images': product_images_data, 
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
                
                service_info_data = None
                try:
                    service_info = job_sheet.service_info  
                    service_info_data = {
                        'service_date': service_info.service_date.strftime('%Y-%m-%d') if service_info.service_date else None,
                        'internal_remarks': service_info.internal_remarks,
                        'customer_remarks': service_info.customer_remarks,
                        'send_notifications': service_info.send_notifications,
                        'created_at': service_info.created_at.astimezone(pytz.timezone('Asia/Kolkata')).strftime('%Y-%m-%d %I:%M:%S %p') if service_info.created_at else None,
                        'updated_at': service_info.updated_at.astimezone(pytz.timezone('Asia/Kolkata')).strftime('%Y-%m-%d %I:%M:%S %p') if service_info.updated_at else None,
                    }
                except ServiceInformation.DoesNotExist:
                    service_info_data = None
                
                job_sheet_data = {
                    'number': job_sheet.job_sheet_number,
                    'service_type': job_sheet.service_type,
                    'status': job_sheet.current_status,
                    'assigned_to': job_sheet.current_assignee.get_full_name() if job_sheet.current_assignee else '',
                    'expected_date': job_sheet.expected_completion_date.strftime('%Y-%m-%d') if job_sheet.expected_completion_date else '',
                    'created_date': job_sheet.created_at.astimezone(pytz.timezone('Asia/Kolkata')).strftime('%Y-%m-%d %I:%M:%S.%f %p'),
                }
                
                response_data = {
                    'status': 'success',
                    'message': 'Details fetched successfully',
                    'branch': branch_data,
                    'customer': customer_data,
                    'product': product_data,
                    'job_sheet': job_sheet_data,
                    'received_items': received_items_data,
                    'service_information': service_info_data, 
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