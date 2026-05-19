from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.shortcuts import get_object_or_404
from ..models import *
from decimal import Decimal
import json



@require_http_methods(["GET"])
def edit_jobsheet_main(request):
    """
    API endpoint to fetch job sheet by ID with optional branch filter
    Query Parameters:
        - branch_id: Branch ID (optional but recommended)
        - job_sheet_id: Job sheet ID (required)
    
    Example:
        /edit_jobsheet_main?branch_id=1&job_sheet_id=1
    """
    
    try:
        branch_id = request.GET.get('branch_id')
        job_sheet_id = request.GET.get('job_sheet_id')
        
        if not job_sheet_id:
            return JsonResponse({
                'success': False,
                'error': 'Job sheet ID is required',
                'message': 'Please provide job_sheet_id as query parameter'
            }, status=400)
        
        try:
            job_sheet_id = int(job_sheet_id)
        except ValueError:
            return JsonResponse({
                'success': False,
                'error': 'Invalid ID format',
                'message': 'Job sheet ID must be a number'
            }, status=400)
        
        if branch_id:
            try:
                branch_id = int(branch_id)
            except ValueError:
                return JsonResponse({
                    'success': False,
                    'error': 'Invalid branch ID format',
                    'message': 'Branch ID must be a number'
                }, status=400)
        
        if branch_id:
            job_sheet = get_object_or_404(JobSheet, id=job_sheet_id, branch_id=branch_id)
        else:
            job_sheet = get_object_or_404(JobSheet, id=job_sheet_id)
        
        product = job_sheet.product
        customer = job_sheet.customer
        
        initial_check_data = None
        if hasattr(job_sheet, 'initial_check') and job_sheet.initial_check:
            initial_check = job_sheet.initial_check
            initial_check_data = {
                'initial_check_date': initial_check.initial_check_date.strftime('%Y-%m-%d') if initial_check.initial_check_date else None,
                'revised_estimate': str(initial_check.revised_estimate) if initial_check.revised_estimate is not None else None,
                'problem_diagnosed': initial_check.problem_diagnosed if initial_check.problem_diagnosed else None,
                'move_to': initial_check.move_to if initial_check.move_to else None,
                'move_to_display': initial_check.get_move_to_display() if initial_check.move_to else None,
                'send_notification': initial_check.send_notification,
                'created_by': {
                    'id': initial_check.created_by.id if initial_check.created_by else None,
                    'username': initial_check.created_by.username if initial_check.created_by else None,
                    'full_name': initial_check.created_by.get_full_name() if initial_check.created_by else None,
                } if initial_check.created_by else None,
                'updated_by': {
                    'id': initial_check.updated_by.id if initial_check.updated_by else None,
                    'username': initial_check.updated_by.username if initial_check.updated_by else None,
                    'full_name': initial_check.updated_by.get_full_name() if initial_check.updated_by else None,
                } if initial_check.updated_by else None,
                'created_at': initial_check.created_at.strftime('%Y-%m-%d %H:%M:%S') if initial_check.created_at else None,
                'updated_at': initial_check.updated_at.strftime('%Y-%m-%d %H:%M:%S') if initial_check.updated_at else None,
            }
        
        service_info_data = None
        service_spare_parts_data = None
        
        if hasattr(job_sheet, 'service_info') and job_sheet.service_info:
            service_info = job_sheet.service_info
            service_info_data = {
                'service_date': service_info.service_date.strftime('%Y-%m-%d') if service_info.service_date else None,
                'internal_remarks': service_info.internal_remarks if service_info.internal_remarks else None,
                'customer_remarks': service_info.customer_remarks if service_info.customer_remarks else None,
                'send_notifications': service_info.send_notifications,
                'created_at': service_info.created_at.strftime('%Y-%m-%d %H:%M:%S') if service_info.created_at else None,
                'updated_at': service_info.updated_at.strftime('%Y-%m-%d %H:%M:%S') if service_info.updated_at else None,
            }
            
            spare_parts = service_info.spare_parts.all()
            service_spare_parts_data = []
            for part in spare_parts:
                service_spare_parts_data.append({
                    'id': part.id,
                    'part_name': part.part_name if part.part_name else None,
                    'part_type': part.part_type if part.part_type else None,
                    'status': part.status if part.status else None,
                    'warranty': part.warranty if part.warranty else None,
                    'warranty_display': part.get_warranty_display() if part.warranty else None,
                    'batch': part.batch if part.batch else None,
                    'hsn_code': part.hsn_code if part.hsn_code else None,
                    'serial_no': part.serial_no if part.serial_no else None,
                    'new_warranty_details': part.new_warranty_details if part.new_warranty_details else None,
                    'rate': str(part.rate) if part.rate is not None else None,
                    'quantity': part.quantity,
                    'total': str(part.rate * part.quantity) if part.rate is not None and part.quantity else None,
                })
        
        received_items_data = []
        received_items = job_sheet.received_items.all()  
        for item in received_items:
            received_items_data.append({
                'id': item.id,
                'item_name': item.item_name,
                'reference_number': item.reference_number,
                'created_at': item.created_at.strftime('%Y-%m-%d %H:%M:%S') if item.created_at else None,
            })
        

        billing_info_data = None
        if hasattr(job_sheet, 'billing_information') and job_sheet.billing_information:
            billing_info = job_sheet.billing_information
            billing_info_data = {
                'id': billing_info.id,
                'service_type': billing_info.service_type,
                'service_type_display': billing_info.get_service_type_display(),
                'total_sub_total': str(billing_info.total_sub_total) if billing_info.total_sub_total is not None else '0',
                'total_tax_amount': str(billing_info.total_tax_amount) if billing_info.total_tax_amount is not None else '0',
                'grand_total': str(billing_info.grand_total) if billing_info.grand_total is not None else '0',
                'advance_paid': str(billing_info.advance_paid) if billing_info.advance_paid is not None else '0',
                'total_payable': str(billing_info.total_payable) if billing_info.total_payable is not None else '0',
                'balance_amount': str(billing_info.balance_amount) if billing_info.balance_amount is not None else '0',
                'move_to': billing_info.move_to if billing_info.move_to else None,
                'delivery_status': billing_info.delivery_status,
                'delivery_status_display': billing_info.get_delivery_status_display(),
                'gstin': billing_info.gstin if billing_info.gstin else None,
                'internal_remarks': billing_info.internal_remarks if billing_info.internal_remarks else None,
                'customer_remark': billing_info.customer_remark if billing_info.customer_remark else None,
                'dont_send_alerts': billing_info.dont_send_alerts,
                'payment_method': billing_info.payment_method if billing_info.payment_method else None,
                'created_at': billing_info.created_at.strftime('%Y-%m-%d %H:%M:%S') if billing_info.created_at else None,
                'updated_at': billing_info.updated_at.strftime('%Y-%m-%d %H:%M:%S') if billing_info.updated_at else None,
            }
        
        # Component Charges Data
        component_charges_data = []
        component_charges = job_sheet.component_charges.all()
        for component in component_charges:
            component_charges_data.append({
                'id': component.id,
                'name': component.name,
                'rate_including_tax': component.rate_including_tax if component.rate_including_tax else None,
                'warranty': component.warranty if component.warranty else None,
                'hsn_code': component.hsn_code if component.hsn_code else None,
                'unit_quantity': component.unit_quantity if component.unit_quantity else None,
                'rate': component.rate if component.rate else None,
                'discount_per_unit': component.discount_per_unit if component.discount_per_unit else None,
                'sub_total': component.sub_total if component.sub_total else None,
                'select_tax_class': component.select_tax_class if component.select_tax_class else None,
                'tax_percent': component.tax_percent if component.tax_percent else None,
                'tax_amount': component.tax_amount if component.tax_amount else None,
                'total': component.total if component.total else None,
            })
        
        data = {
            'success': True,
            'data': {
                'id': job_sheet.id,
                'job_sheet_number': job_sheet.job_sheet_number,
                'service_type': job_sheet.service_type,
                'service_type_display': job_sheet.get_service_type_display(),
                'quotation_status': job_sheet.quotation_status,
                'current_status': job_sheet.current_status,
                'job_sheet_date': job_sheet.job_sheet_date.strftime('%Y-%m-%d') if job_sheet.job_sheet_date else None,
                'expected_completion_date': job_sheet.expected_completion_date.strftime('%Y-%m-%d') if job_sheet.expected_completion_date else None,
                'is_active': job_sheet.is_active,
                'send_notifications': job_sheet.send_notifications,
                'job_sheet_created_date': job_sheet.job_sheet_created_date,
                'job_sheet_created_time': job_sheet.job_sheet_created_time,
                'created_at': job_sheet.created_at.strftime('%Y-%m-%d %H:%M:%S') if job_sheet.created_at else None,
                'updated_at': job_sheet.updated_at.strftime('%Y-%m-%d %H:%M:%S') if job_sheet.updated_at else None,
                
                'customer': {
                    'id': customer.id,
                    'surname': customer.surname if customer.surname else None,
                    'first_name': customer.first_name if customer.first_name else None,
                    'last_name': customer.last_name if customer.last_name else None,
                    'full_name': customer.full_name if customer.full_name else None,
                    'mobile_number': customer.mobile_number if customer.mobile_number else None,
                    'alternate_mobile_number': customer.alternate_mobile_number if customer.alternate_mobile_number else None,
                    'email_id': customer.email_id if customer.email_id else None,
                    'address1': customer.address1 if customer.address1 else None,
                    'address2': customer.address2 if customer.address2 else None,
                    'gstin': customer.gstin if customer.gstin else None,
                    'is_active': customer.is_active,
                    'created_at': customer.created_at.strftime('%Y-%m-%d %H:%M:%S') if customer.created_at else None,
                    'updated_at': customer.updated_at.strftime('%Y-%m-%d %H:%M:%S') if customer.updated_at else None,
                },
                
                'product': {
                    'id': product.id,
                    'product_type': product.product_type if product.product_type else None,
                    'product_type_display': product.get_product_type_display() if product.product_type else None,
                    'brand': product.brand if product.brand else None,
                    'model_name': product.model_name if product.model_name else None,
                    'model_number': product.model_number if product.model_number else None,
                    'color': product.color if product.color else None,
                    'configuration': product.configuration if product.configuration else None,
                    'password_info': product.password_info if product.password_info else None,
                    'serial_number_1': product.serial_number_1 if product.serial_number_1 else None,
                    'serial_number_2': product.serial_number_2 if product.serial_number_2 else None,
                    'status': product.status if product.status else None,
                    'status_display': product.get_status_display() if product.status else None,
                    'warranty_reference': product.warranty_reference if product.warranty_reference else None,
                    'reported_problems': product.reported_problems if product.reported_problems else [],
                    'problem_description': product.problem_description if product.problem_description else None,
                    'product_condition': product.product_condition if product.product_condition else None,
                    'estimated_cost': str(product.estimated_cost) if product.estimated_cost is not None else None,
                    'advance_paid': str(product.advance_paid) if product.advance_paid is not None else None,
                },
                
                'branch': {
                    'id': job_sheet.branch.id,
                    'name': job_sheet.branch.name if job_sheet.branch.name else None,
                    'code': getattr(job_sheet.branch, 'code', None),
                    'address': getattr(job_sheet.branch, 'address', None),
                },
                
                'current_assignee': {
                    'id': job_sheet.current_assignee.id if job_sheet.current_assignee else None,
                    'username': job_sheet.current_assignee.username if job_sheet.current_assignee else None,
                    'full_name': job_sheet.current_assignee.get_full_name() if job_sheet.current_assignee else None,
                    'email': job_sheet.current_assignee.email if job_sheet.current_assignee else None,
                } if job_sheet.current_assignee else None,
                
                'created_by': {
                    'id': job_sheet.created_by.id if job_sheet.created_by else None,
                    'username': job_sheet.created_by.username if job_sheet.created_by else None,
                    'full_name': job_sheet.created_by.get_full_name() if job_sheet.created_by else None,
                } if job_sheet.created_by else None,
                
                'initial_check': initial_check_data,
                'service_information': service_info_data,
                'service_spare_parts': service_spare_parts_data if service_spare_parts_data else [],
                'received_items': received_items_data,
                'billing_information': billing_info_data,
                'component_charges': component_charges_data,
            }
        }
        
        return JsonResponse(data, status=200)
        
    except JobSheet.DoesNotExist:
        error_message = f'No job sheet found with ID: {job_sheet_id}'
        if branch_id:
            error_message += f' in branch ID: {branch_id}'
        
        return JsonResponse({
            'success': False,
            'error': 'Job sheet not found',
            'message': error_message
        }, status=404)
        
    except ProductInformations.DoesNotExist:
        return JsonResponse({
            'success': False,
            'error': 'Product information not found',
            'message': f'No product found for job sheet ID: {job_sheet_id}'
        }, status=404)
        
    except CustomerInformations.DoesNotExist:
        return JsonResponse({
            'success': False,
            'error': 'Customer information not found',
            'message': f'No customer found for job sheet ID: {job_sheet_id}'
        }, status=404)
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': 'Internal server error',
            'message': str(e)
        }, status=500)