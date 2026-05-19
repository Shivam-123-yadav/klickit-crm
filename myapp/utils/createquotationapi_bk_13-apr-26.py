import json
import uuid
import traceback
from datetime import datetime
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError, ObjectDoesNotExist
from django.db import transaction, IntegrityError
from django.utils import timezone
from django.db.models import Sum
from ..models import *
from django.db.models import Sum, Q
from django.views.decorators.http import require_GET
from django.core.paginator import Paginator
from django.db.models import Prefetch
from django.conf import settings
from django.core.mail import send_mail
from django.core.mail import EmailMultiAlternatives
from django.utils.html import strip_tags






@login_required
@csrf_exempt
@require_http_methods(["POST"])
def create_quotation_api(request):
    """
    API to create quotation with component charges only
    URL: /api/quotations/create/
    Method: POST
    Headers: 
        - Content-Type: application/json
        - Authorization: Bearer <token> or session cookie
    """
    try:
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({
                'status': 'error',
                'message': 'Invalid JSON format',
                'errors': {'body': 'Request body must be valid JSON'}
            }, status=400)
        
        if 'jobsheet_id' not in data:
            return JsonResponse({
                'status': 'error',
                'message': 'Missing required fields',
                'errors': {'jobsheet_id': 'This field is required'}
            }, status=400)
        
        try:
            jobsheet = JobSheet.objects.select_related('customer').get(id=data['jobsheet_id'])
        except ObjectDoesNotExist:
            return JsonResponse({
                'status': 'error',
                'message': 'JobSheet not found',
                'errors': {'jobsheet_id': f'JobSheet with id {data["jobsheet_id"]} does not exist'}
            }, status=404)
        
        if hasattr(jobsheet, 'quotation'):
            return JsonResponse({
                'status': 'error',
                'message': 'Quotation already exists',
                'errors': {'jobsheet_id': 'A quotation already exists for this jobsheet'}
            }, status=400)
        
        component_charges = data.get('component_charges', [])
        
        valid_until = data.get('valid_until')
        if valid_until and isinstance(valid_until, str):
            try:
                valid_until = datetime.strptime(valid_until, '%Y-%m-%d').date()
            except ValueError:
                return JsonResponse({
                    'status': 'error',
                    'message': 'Invalid date format',
                    'errors': {'valid_until': 'Date must be in YYYY-MM-DD format'}
                }, status=400)
        
        with transaction.atomic():
            quotation = Quotation.objects.create(
                jobsheet=jobsheet,
                valid_until=valid_until,
                status=data.get('status', 'CREATED'),
                created_by=request.user,
                updated_by=request.user,
                is_active=True
            )
            
            quotation.save()
            grand_total = 0
            created_components = []
            
            if component_charges and isinstance(component_charges, list):
                for component_data in component_charges:
                    if isinstance(component_data, dict):
                        component = QuotationComponentCharge.objects.create(
                            quotation=quotation,
                            rate_including_tax=component_data.get('rate_including_tax', False),
                            name=component_data.get('name', ''),
                            batch=component_data.get('batch', ''),
                            warranty=component_data.get('warranty', ''),
                            hsn_code=component_data.get('hsn_code', ''),
                            unit_quantity=component_data.get('unit_quantity', 0),
                            rate=component_data.get('rate', 0),
                            discount_per_unit=component_data.get('discount_per_unit', 0),
                            sub_total=component_data.get('sub_total', 0),
                            tax_name=component_data.get('tax_name'),
                            tax_percentage=component_data.get('tax_percentage', 0),
                            tax_amount=component_data.get('tax_amount', 0),
                            total=component_data.get('total', 0)
                        )
                        grand_total += component.total
                        created_components.append(component)
            
            quotation.grand_total = grand_total
            quotation.save(update_fields=['grand_total'])
            
            jobsheet.quotation_status = 'CREATED'
            jobsheet.save(update_fields=['quotation_status'])
            
            def format_datetime(value):
                if value and hasattr(value, 'isoformat'):
                    return value.isoformat()
                return None
            
            def format_date(value):
                if value and hasattr(value, 'isoformat'):
                    return value.isoformat()
                elif value and isinstance(value, str):
                    return value
                return None
            
            response_data = {
                'status': 'success',
                'message': 'Quotation created successfully',
                'data': {
                    'quotation': {
                        'id': quotation.id,
                        'quotation_number': quotation.quotation_number,
                        'uuid': str(quotation.uuid),
                        'status': quotation.status,
                        'valid_until': format_date(quotation.valid_until),
                        'grand_total': float(quotation.grand_total),
                        'is_active': quotation.is_active,
                        'created_at': format_datetime(quotation.created_at),
                        'updated_at': format_datetime(quotation.updated_at),
                        'email_sent_at': format_datetime(quotation.email_sent_at),
                        'email_opened_at': format_datetime(quotation.email_opened_at),
                        'customer_action_at': format_datetime(quotation.customer_action_at),
                        'created_by': {
                            'id': request.user.id,
                            'username': request.user.username,
                            'email': request.user.email,
                            'full_name': request.user.get_full_name() or request.user.username
                        },
                        'updated_by': {
                            'id': request.user.id,
                            'username': request.user.username,
                            'email': request.user.email,
                            'full_name': request.user.get_full_name() or request.user.username
                        },
                        'jobsheet': {
                            'id': jobsheet.id,
                            'job_number': getattr(jobsheet, 'job_number', str(jobsheet.id)),
                            'quotation_status': jobsheet.quotation_status, 
                            'customer': {
                                'id': getattr(jobsheet.customer, 'id', None) if hasattr(jobsheet, 'customer') and jobsheet.customer else None,
                                'name': getattr(jobsheet.customer, 'name', 'N/A') if hasattr(jobsheet, 'customer') and jobsheet.customer else 'N/A',
                                'email': getattr(jobsheet.customer, 'email', None) if hasattr(jobsheet, 'customer') and jobsheet.customer else None,
                                'phone': getattr(jobsheet.customer, 'phone', None) if hasattr(jobsheet, 'customer') and jobsheet.customer else None
                            } if hasattr(jobsheet, 'customer') and jobsheet.customer else None
                        }
                    },
                    'summary': {
                        'total_component_charges': len(created_components),
                        'component_charges_total': float(sum(c.total for c in created_components)),
                        'grand_total': float(grand_total)
                    },
                    'component_charges': [
                        {
                            'id': c.id,
                            'name': c.name,
                            'batch': c.batch,
                            'warranty': c.warranty,
                            'hsn_code': c.hsn_code,
                            'unit_quantity': float(c.unit_quantity),
                            'rate': float(c.rate),
                            'discount_per_unit': float(c.discount_per_unit),
                            'sub_total': float(c.sub_total),
                            'tax_name': c.tax_name,
                            'tax_percentage': float(c.tax_percentage) if c.tax_percentage else 0,
                            'tax_amount': float(c.tax_amount),
                            'total': float(c.total),
                            'rate_including_tax': c.rate_including_tax
                        }
                        for c in created_components
                    ],
                    'history': [
                        {
                            'id': h.id,
                            'status': h.status,
                            'remarks': h.remarks,
                            'formatted_datetime': h.formatted_datetime,
                            'created_at': format_datetime(h.created_at),
                            'action_by': {
                                'id': h.action_by.id,
                                'username': h.action_by.username,
                                'email': h.action_by.email,
                                'full_name': h.action_by.get_full_name() or h.action_by.username
                            } if h.action_by else None
                        }
                        for h in quotation.histories.all().select_related('action_by')[:5]
                    ]
                }
            }
            
            return JsonResponse(response_data, status=201)
            
    except IntegrityError as e:
        print("IntegrityError:", str(e))
        print(traceback.format_exc())
        return JsonResponse({
            'status': 'error',
            'message': 'Database integrity error',
            'errors': {'database': str(e)}
        }, status=400)
        
    except ValidationError as e:
        print("ValidationError:", str(e))
        print(traceback.format_exc())
        return JsonResponse({
            'status': 'error',
            'message': 'Validation error',
            'errors': dict(e) if hasattr(e, 'error_dict') else {'error': str(e)}
        }, status=400)
        
    except Exception as e:
        print("Unexpected error:", str(e))
        print(traceback.format_exc())
        return JsonResponse({
            'status': 'error',
            'message': 'An unexpected error occurred',
            'errors': {'system': str(e) if request.user.is_superuser else 'Internal server error'}
        }, status=500)



# fetch quotations details





@login_required
@csrf_exempt
@require_http_methods(["GET"])
def get_quotation_api(request):
    """
    API to fetch quotation details by quotation_id or jobsheet_id
    URL: /api/quotations/get/
    Method: GET
    Parameters: 
        - quotation_id (optional): Quotation ID
        - jobsheet_id (optional): JobSheet ID
    If both are provided, quotation_id takes precedence
    Headers:
        - Authorization: Bearer <token> or session cookie
    """
    try:
        quotation_id = request.GET.get('quotation_id')
        jobsheet_id = request.GET.get('jobsheet_id')
        
        if not quotation_id and not jobsheet_id:
            return JsonResponse({
                'status': 'error',
                'message': 'Missing required parameters',
                'errors': {'params': 'Provide either quotation_id or jobsheet_id'}
            }, status=400)
        
        queryset = Quotation.objects.select_related(
            'jobsheet',
            'jobsheet__customer',
            'jobsheet__product',
            'jobsheet__branch',
            'created_by',
            'updated_by'
        ).prefetch_related(
            'component_charges',
            'histories__action_by'
        ).filter(is_active=True)
        
        if quotation_id:
            quotation = queryset.filter(id=quotation_id).first()
            
            if quotation:
                pass
            elif jobsheet_id:
                quotation = queryset.filter(jobsheet_id=jobsheet_id).first()
                if quotation:
                    print(f"Quotation not found with id {quotation_id}, using jobsheet_id {jobsheet_id}")
                else:
                    return JsonResponse({
                        'status': 'error',
                        'message': 'Quotation not found',
                        'errors': {
                            'quotation_id': f'Quotation with id {quotation_id} does not exist',
                            'jobsheet_id': f'No quotation found for jobsheet id {jobsheet_id}'
                        }
                    }, status=404)
            else:
                return JsonResponse({
                    'status': 'error',
                    'message': 'Quotation not found',
                    'errors': {'quotation_id': f'Quotation with id {quotation_id} does not exist'}
                }, status=404)
        
        elif jobsheet_id:
            quotation = queryset.filter(jobsheet_id=jobsheet_id).first()
            if not quotation:
                return JsonResponse({
                    'status': 'error',
                    'message': 'Quotation not found for this jobsheet',
                    'errors': {'jobsheet_id': f'No quotation found for jobsheet id {jobsheet_id}'}
                }, status=404)
        
        if quotation_id and jobsheet_id and quotation:
            if str(quotation.id) != str(quotation_id) or str(quotation.jobsheet.id) != str(jobsheet_id):
                return JsonResponse({
                    'status': 'error',
                    'message': 'Quotation does not match both parameters',
                    'errors': {
                        'quotation_id': f'Quotation with id {quotation_id} does not belong to jobsheet {jobsheet_id}'
                    }
                }, status=400)
        
        def format_datetime(value):
            if value and hasattr(value, 'isoformat'):
                return value.isoformat()
            return None
        
        def format_date(value):
            if value and hasattr(value, 'isoformat'):
                return value.isoformat()
            elif value and isinstance(value, str):
                return value
            return None


        jobsheet = quotation.jobsheet
        customer = jobsheet.customer if hasattr(jobsheet, 'customer') and jobsheet.customer else None
        branch = jobsheet.branch if hasattr(jobsheet, 'branch') and jobsheet.branch else None
        product = jobsheet.product if hasattr(jobsheet, 'product') and jobsheet.product else None
        
        response_data = {
            'status': 'success',
            'message': 'Quotation retrieved successfully',
            'data': {
                'quotation': {
                    'id': quotation.id,
                    'quotation_number': quotation.quotation_number,
                    'uuid': str(quotation.uuid),
                    'status': quotation.status,
                    'valid_until': format_date(quotation.valid_until),
                    'grand_total': float(quotation.grand_total),
                    'is_active': quotation.is_active,
                    'created_at': format_datetime(quotation.created_at),
                    'updated_at': format_datetime(quotation.updated_at),
                    'email_sent_at': format_datetime(quotation.email_sent_at),
                    'email_opened_at': format_datetime(quotation.email_opened_at),
                    'customer_action_at': format_datetime(quotation.customer_action_at),
                    'created_by': {
                        'id': quotation.created_by.id,
                        'username': quotation.created_by.username,
                        'email': quotation.created_by.email,
                        'full_name': quotation.created_by.get_full_name() or quotation.created_by.username
                    } if quotation.created_by else None,
                    'updated_by': {
                        'id': quotation.updated_by.id,
                        'username': quotation.updated_by.username,
                        'email': quotation.updated_by.email,
                        'full_name': quotation.updated_by.get_full_name() or quotation.updated_by.username
                    } if quotation.updated_by else None,
                    'jobsheet': {
                        'id': jobsheet.id,
                        'job_sheet_number': jobsheet.job_sheet_number,
                        'service_type': jobsheet.service_type,
                        'job_sheet_date': format_date(jobsheet.job_sheet_date),
                        'expected_completion_date': format_date(jobsheet.expected_completion_date),
                        'current_status': jobsheet.current_status,
                        'created_at': format_datetime(jobsheet.created_at),
                        'job_sheet_created_date': jobsheet.job_sheet_created_date,
                        'job_sheet_created_time': jobsheet.job_sheet_created_time,
                        

                        'branch': {
                            'id': branch.id,
                            'name': branch.name,
                            'code': getattr(branch, 'code', ''),
                            'address': getattr(branch, 'address', ''),
                            'phone': getattr(branch, 'contact_no', ''),
                            'email': getattr(branch, 'email', ''),
                            'gst_number': getattr(branch, 'gst_number', ''),
                            'contact_person': getattr(branch, 'contact_person', ''),
                            'city': getattr(branch, 'city', ''),
                            'state': getattr(branch, 'state', ''),
                            'pincode': getattr(branch, 'pincode', '')
                        } if branch else None,
                        

                        'customer': {
                            'id': customer.id if customer else None,
                            'first_name': customer.first_name if customer else '',
                            'last_name': customer.last_name if customer else '',
                            'full_name': customer.full_name if customer else 'N/A',
                            'email': getattr(customer, 'email', getattr(customer, 'email_id', '')),
                            'email_id': getattr(customer, 'email_id', getattr(customer, 'email', '')),
                            'phone': getattr(customer, 'phone', getattr(customer, 'mobile_number', '')),
                            'mobile_number': getattr(customer, 'mobile_number', getattr(customer, 'phone', '')),
                            'alternate_phone': getattr(customer, 'alternate_phone', getattr(customer, 'alternate_mobile_number', '')),
                            'alternate_mobile_number': getattr(customer, 'alternate_mobile_number', getattr(customer, 'alternate_phone', '')),
                            'address1': customer.address1 if customer else '',
                            'address2': customer.address2 if customer else '',
                            'city': getattr(customer, 'city', ''),
                            'state': getattr(customer, 'state', ''),
                            'pincode': getattr(customer, 'pincode', ''),
                            'gstin': customer.gstin if customer else '',
                            'surname': customer.surname if customer else 'Mr.',
                            'customer_type': getattr(customer, 'customer_type', 'Regular'),
                            'created_at': format_datetime(customer.created_at) if customer and hasattr(customer, 'created_at') else None
                        } if customer else None,
                        

                        'product': {
                            'id': product.id,
                            'product_type': product.product_type,
                            'brand': product.brand,
                            'model_name': product.model_name,
                            'model_number': product.model_number,
                            'full_model': f"{product.brand or ''} {product.model_name or ''}".strip(),
                            'color': product.color,
                            'configuration': product.configuration,
                            'password_info': product.password_info,
                            'serial_number_1': product.serial_number_1,
                            'serial_number_2': product.serial_number_2,
                            'serial_number': product.serial_number_1 or product.serial_number_2 or '',
                            'status': product.status,
                            'warranty_status': getattr(product, 'warranty_status', product.status),
                            'warranty_reference': product.warranty_reference,
                            'reported_problems': product.reported_problems if hasattr(product, 'reported_problems') else [],
                            'problem_description': product.problem_description if hasattr(product, 'problem_description') else '',
                            'product_condition': product.product_condition if hasattr(product, 'product_condition') else '',
                            'estimated_cost': float(product.estimated_cost) if product.estimated_cost else 0,
                            'advance_paid': float(product.advance_paid) if product.advance_paid else 0,
                            'purchase_date': format_date(getattr(product, 'purchase_date', None)),
                            'invoice_number': getattr(product, 'invoice_number', ''),
                            'created_at': format_datetime(product.created_at)
                        } if product else None,
                        
                        'current_assignee': {
                            'id': jobsheet.current_assignee.id,
                            'username': jobsheet.current_assignee.username,
                            'email': jobsheet.current_assignee.email,
                            'full_name': jobsheet.current_assignee.get_full_name()
                        } if jobsheet.current_assignee else None
                    }
                },
                'summary': {
                    'total_component_charges': quotation.component_charges.count(),
                    'component_charges_total': float(quotation.component_charges.aggregate(total=Sum('total'))['total'] or 0),
                    'grand_total': float(quotation.grand_total)
                },
                'component_charges': [
                    {
                        'id': component.id,
                        'name': component.name,
                        'batch': component.batch,
                        'warranty': component.warranty,
                        'hsn_code': component.hsn_code,
                        'unit_quantity': component.unit_quantity,
                        'rate': float(component.rate),
                        'discount_per_unit': float(component.discount_per_unit),
                        'sub_total': float(component.sub_total),
                        'tax_name': component.tax_name,
                        'tax_percentage': float(component.tax_percentage) if component.tax_percentage else 0,
                        'tax_amount': float(component.tax_amount),
                        'total': float(component.total),
                        'rate_including_tax': component.rate_including_tax,
                        'created_at': format_datetime(component.created_at)
                    }
                    for component in quotation.component_charges.all().order_by('-created_at')
                ],
                'history': [
                    {
                        'id': history.id,
                        'status': history.status,
                        'remarks': history.remarks,
                        'formatted_datetime': history.formatted_datetime if hasattr(history, 'formatted_datetime') else None,
                        'created_at': format_datetime(history.created_at),
                        'action_by': {
                            'id': history.action_by.id,
                            'username': history.action_by.username,
                            'email': history.action_by.email,
                            'full_name': history.action_by.get_full_name() or history.action_by.username
                        } if history.action_by else None
                    }
                    for history in quotation.histories.all().select_related('action_by').order_by('-created_at')[:10]
                ],
                'customer_action_urls': {
                    'approve_url': quotation.get_customer_approve_url() if hasattr(quotation, 'get_customer_approve_url') else None,
                    'reject_url': quotation.get_customer_reject_url() if hasattr(quotation, 'get_customer_reject_url') else None,
                    'view_url': quotation.get_customer_view_url() if hasattr(quotation, 'get_customer_view_url') else None
                } if quotation.status == 'sent' else None
            }
        }
        
        return JsonResponse(response_data, status=200)
        
    except ValidationError as e:
        print("ValidationError:", str(e))
        print(traceback.format_exc())
        return JsonResponse({
            'status': 'error',
            'message': 'Validation error',
            'errors': dict(e) if hasattr(e, 'error_dict') else {'error': str(e)}
        }, status=400)
        
    except Exception as e:
        print("Unexpected error:", str(e))
        print(traceback.format_exc())
        return JsonResponse({
            'status': 'error',
            'message': 'An unexpected error occurred',
            'errors': {'system': str(e) if request.user.is_superuser else 'Internal server error'}
        }, status=500)








@require_http_methods(["GET"])
def get_quotation_api_for_approval(request):
    """
    API to fetch quotation details by quotation_id or jobsheet_id
    URL: /api/quotations/get/
    Method: GET
    Parameters: 
        - quotation_id (optional): Quotation ID
        - jobsheet_id (optional): JobSheet ID
    If both are provided, quotation_id takes precedence
    Headers:
        - Authorization: Bearer <token> or session cookie
    """
    try:
        quotation_id = request.GET.get('quotation_id')
        jobsheet_id = request.GET.get('jobsheet_id')
        
        if not quotation_id and not jobsheet_id:
            return JsonResponse({
                'status': 'error',
                'message': 'Missing required parameters',
                'errors': {'params': 'Provide either quotation_id or jobsheet_id'}
            }, status=400)
        
        queryset = Quotation.objects.select_related(
            'jobsheet',
            'jobsheet__customer',
            'jobsheet__product',
            'jobsheet__branch',
            'created_by',
            'updated_by'
        ).prefetch_related(
            'component_charges',
            'histories__action_by'
        ).filter(is_active=True)
        
        if quotation_id:
            quotation = queryset.filter(id=quotation_id).first()
            
            if quotation:
                pass
            elif jobsheet_id:
                quotation = queryset.filter(jobsheet_id=jobsheet_id).first()
                if quotation:
                    print(f"Quotation not found with id {quotation_id}, using jobsheet_id {jobsheet_id}")
                else:
                    return JsonResponse({
                        'status': 'error',
                        'message': 'Quotation not found',
                        'errors': {
                            'quotation_id': f'Quotation with id {quotation_id} does not exist',
                            'jobsheet_id': f'No quotation found for jobsheet id {jobsheet_id}'
                        }
                    }, status=404)
            else:
                return JsonResponse({
                    'status': 'error',
                    'message': 'Quotation not found',
                    'errors': {'quotation_id': f'Quotation with id {quotation_id} does not exist'}
                }, status=404)
        
        elif jobsheet_id:
            quotation = queryset.filter(jobsheet_id=jobsheet_id).first()
            if not quotation:
                return JsonResponse({
                    'status': 'error',
                    'message': 'Quotation not found for this jobsheet',
                    'errors': {'jobsheet_id': f'No quotation found for jobsheet id {jobsheet_id}'}
                }, status=404)
        
        if quotation_id and jobsheet_id and quotation:
            if str(quotation.id) != str(quotation_id) or str(quotation.jobsheet.id) != str(jobsheet_id):
                return JsonResponse({
                    'status': 'error',
                    'message': 'Quotation does not match both parameters',
                    'errors': {
                        'quotation_id': f'Quotation with id {quotation_id} does not belong to jobsheet {jobsheet_id}'
                    }
                }, status=400)
        
        def format_datetime(value):
            if value and hasattr(value, 'isoformat'):
                return value.isoformat()
            return None
        
        def format_date(value):
            if value and hasattr(value, 'isoformat'):
                return value.isoformat()
            elif value and isinstance(value, str):
                return value
            return None


        jobsheet = quotation.jobsheet
        customer = jobsheet.customer if hasattr(jobsheet, 'customer') and jobsheet.customer else None
        branch = jobsheet.branch if hasattr(jobsheet, 'branch') and jobsheet.branch else None
        product = jobsheet.product if hasattr(jobsheet, 'product') and jobsheet.product else None
        
        response_data = {
            'status': 'success',
            'message': 'Quotation retrieved successfully',
            'data': {
                'quotation': {
                    'id': quotation.id,
                    'quotation_number': quotation.quotation_number,
                    'uuid': str(quotation.uuid),
                    'status': quotation.status,
                    'valid_until': format_date(quotation.valid_until),
                    'grand_total': float(quotation.grand_total),
                    'is_active': quotation.is_active,
                    'created_at': format_datetime(quotation.created_at),
                    'updated_at': format_datetime(quotation.updated_at),
                    'email_sent_at': format_datetime(quotation.email_sent_at),
                    'email_opened_at': format_datetime(quotation.email_opened_at),
                    'customer_action_at': format_datetime(quotation.customer_action_at),
                    'created_by': {
                        'id': quotation.created_by.id,
                        'username': quotation.created_by.username,
                        'email': quotation.created_by.email,
                        'full_name': quotation.created_by.get_full_name() or quotation.created_by.username
                    } if quotation.created_by else None,
                    'updated_by': {
                        'id': quotation.updated_by.id,
                        'username': quotation.updated_by.username,
                        'email': quotation.updated_by.email,
                        'full_name': quotation.updated_by.get_full_name() or quotation.updated_by.username
                    } if quotation.updated_by else None,
                    'jobsheet': {
                        'id': jobsheet.id,
                        'job_sheet_number': jobsheet.job_sheet_number,
                        'service_type': jobsheet.service_type,
                        'job_sheet_date': format_date(jobsheet.job_sheet_date),
                        'expected_completion_date': format_date(jobsheet.expected_completion_date),
                        'current_status': jobsheet.current_status,
                        'created_at': format_datetime(jobsheet.created_at),
                        'job_sheet_created_date': jobsheet.job_sheet_created_date,
                        'job_sheet_created_time': jobsheet.job_sheet_created_time,
                        

                        'branch': {
                            'id': branch.id,
                            'name': branch.name,
                            'code': getattr(branch, 'code', ''),
                            'address': getattr(branch, 'address', ''),
                            'phone': getattr(branch, 'contact_no', ''),
                            'email': getattr(branch, 'email', ''),
                            'gst_number': getattr(branch, 'gst_number', ''),
                            'contact_person': getattr(branch, 'contact_person', ''),
                            'city': getattr(branch, 'city', ''),
                            'state': getattr(branch, 'state', ''),
                            'pincode': getattr(branch, 'pincode', '')
                        } if branch else None,
                        

                        'customer': {
                            'id': customer.id if customer else None,
                            'first_name': customer.first_name if customer else '',
                            'last_name': customer.last_name if customer else '',
                            'full_name': customer.full_name if customer else 'N/A',
                            'email': getattr(customer, 'email', getattr(customer, 'email_id', '')),
                            'email_id': getattr(customer, 'email_id', getattr(customer, 'email', '')),
                            'phone': getattr(customer, 'phone', getattr(customer, 'mobile_number', '')),
                            'mobile_number': getattr(customer, 'mobile_number', getattr(customer, 'phone', '')),
                            'alternate_phone': getattr(customer, 'alternate_phone', getattr(customer, 'alternate_mobile_number', '')),
                            'alternate_mobile_number': getattr(customer, 'alternate_mobile_number', getattr(customer, 'alternate_phone', '')),
                            'address1': customer.address1 if customer else '',
                            'address2': customer.address2 if customer else '',
                            'city': getattr(customer, 'city', ''),
                            'state': getattr(customer, 'state', ''),
                            'pincode': getattr(customer, 'pincode', ''),
                            'gstin': customer.gstin if customer else '',
                            'surname': customer.surname if customer else 'Mr.',
                            'customer_type': getattr(customer, 'customer_type', 'Regular'),
                            'created_at': format_datetime(customer.created_at) if customer and hasattr(customer, 'created_at') else None
                        } if customer else None,
                        

                        'product': {
                            'id': product.id,
                            'product_type': product.product_type,
                            'brand': product.brand,
                            'model_name': product.model_name,
                            'model_number': product.model_number,
                            'full_model': f"{product.brand or ''} {product.model_name or ''}".strip(),
                            'color': product.color,
                            'configuration': product.configuration,
                            'password_info': product.password_info,
                            'serial_number_1': product.serial_number_1,
                            'serial_number_2': product.serial_number_2,
                            'serial_number': product.serial_number_1 or product.serial_number_2 or '',
                            'status': product.status,
                            'warranty_status': getattr(product, 'warranty_status', product.status),
                            'warranty_reference': product.warranty_reference,
                            'reported_problems': product.reported_problems if hasattr(product, 'reported_problems') else [],
                            'problem_description': product.problem_description if hasattr(product, 'problem_description') else '',
                            'product_condition': product.product_condition if hasattr(product, 'product_condition') else '',
                            'estimated_cost': float(product.estimated_cost) if product.estimated_cost else 0,
                            'advance_paid': float(product.advance_paid) if product.advance_paid else 0,
                            'purchase_date': format_date(getattr(product, 'purchase_date', None)),
                            'invoice_number': getattr(product, 'invoice_number', ''),
                            'created_at': format_datetime(product.created_at)
                        } if product else None,
                        
                        'current_assignee': {
                            'id': jobsheet.current_assignee.id,
                            'username': jobsheet.current_assignee.username,
                            'email': jobsheet.current_assignee.email,
                            'full_name': jobsheet.current_assignee.get_full_name()
                        } if jobsheet.current_assignee else None
                    }
                },
                'summary': {
                    'total_component_charges': quotation.component_charges.count(),
                    'component_charges_total': float(quotation.component_charges.aggregate(total=Sum('total'))['total'] or 0),
                    'grand_total': float(quotation.grand_total)
                },
                'component_charges': [
                    {
                        'id': component.id,
                        'name': component.name,
                        'batch': component.batch,
                        'warranty': component.warranty,
                        'hsn_code': component.hsn_code,
                        'unit_quantity': component.unit_quantity,
                        'rate': float(component.rate),
                        'discount_per_unit': float(component.discount_per_unit),
                        'sub_total': float(component.sub_total),
                        'tax_name': component.tax_name,
                        'tax_percentage': float(component.tax_percentage) if component.tax_percentage else 0,
                        'tax_amount': float(component.tax_amount),
                        'total': float(component.total),
                        'rate_including_tax': component.rate_including_tax,
                        'created_at': format_datetime(component.created_at)
                    }
                    for component in quotation.component_charges.all().order_by('-created_at')
                ],
                'history': [
                    {
                        'id': history.id,
                        'status': history.status,
                        'remarks': history.remarks,
                        'formatted_datetime': history.formatted_datetime if hasattr(history, 'formatted_datetime') else None,
                        'created_at': format_datetime(history.created_at),
                        'action_by': {
                            'id': history.action_by.id,
                            'username': history.action_by.username,
                            'email': history.action_by.email,
                            'full_name': history.action_by.get_full_name() or history.action_by.username
                        } if history.action_by else None
                    }
                    for history in quotation.histories.all().select_related('action_by').order_by('-created_at')[:10]
                ],
                'customer_action_urls': {
                    'approve_url': quotation.get_customer_approve_url() if hasattr(quotation, 'get_customer_approve_url') else None,
                    'reject_url': quotation.get_customer_reject_url() if hasattr(quotation, 'get_customer_reject_url') else None,
                    'view_url': quotation.get_customer_view_url() if hasattr(quotation, 'get_customer_view_url') else None
                } if quotation.status == 'sent' else None
            }
        }
        
        return JsonResponse(response_data, status=200)
        
    except ValidationError as e:
        print("ValidationError:", str(e))
        print(traceback.format_exc())
        return JsonResponse({
            'status': 'error',
            'message': 'Validation error',
            'errors': dict(e) if hasattr(e, 'error_dict') else {'error': str(e)}
        }, status=400)
        
    except Exception as e:
        print("Unexpected error:", str(e))
        print(traceback.format_exc())
        return JsonResponse({
            'status': 'error',
            'message': 'An unexpected error occurred',
            'errors': {'system': str(e) if request.user.is_superuser else 'Internal server error'}
        }, status=500)





# @require_GET
# @csrf_exempt
# def quotations_history(request):
#     """
#     API to fetch quotation history for a specific job sheet
#     """
#     try:
#         job_sheet_id = request.GET.get('job_sheet_id')
        
#         if not job_sheet_id:
#             return JsonResponse({
#                 'success': False,
#                 'message': 'job_sheet_id is required'
#             }, status=400)
        
#         quotations = Quotation.objects.filter(
#             jobsheet_id=job_sheet_id,
#             is_active=True
#         ).select_related('jobsheet', 'created_by', 'updated_by').prefetch_related(
#             Prefetch('histories', queryset=QuotationHistory.objects.all().order_by('-created_at'))
#         ).order_by('-created_at')
        
#         if not quotations.exists():
#             return JsonResponse({
#                 'success': True,
#                 'data': [],
#                 'message': 'No quotations found for this job sheet'
#             })
        
#         page = int(request.GET.get('page', 1))
#         limit = int(request.GET.get('limit', 10))
        
#         paginator = Paginator(quotations, limit)
#         current_page = paginator.page(page)
        
#         data = []
#         for quotation in current_page:
#             histories = []
#             for history in quotation.histories.all():
#                 histories.append({
#                     'id': history.id,
#                     'status': history.status,
#                     'remarks': history.remarks,
#                     'action_by': history.action_by.get_full_name() if history.action_by else 'System',
#                     'created_at': history.formatted_datetime,
#                     'formatted_date': history.formatted_date,
#                     'formatted_time': history.formatted_time
#                 })
            
#             data.append({
#                 'id': quotation.id,
#                 'quotation_id': quotation.id,
#                 'quotation_number': quotation.quotation_number,
#                 'job_sheet_id': quotation.jobsheet.id,
#                 'job_sheet_number': quotation.jobsheet.job_sheet_number if quotation.jobsheet else None,
#                 'status': quotation.status,
#                 'status_display': dict(Quotation.STATUS_CHOICES).get(quotation.status, quotation.status),
#                 'grand_total': str(quotation.grand_total),
#                 'valid_until': quotation.valid_until.strftime('%d-%b-%Y') if quotation.valid_until else None,
#                 'is_active': quotation.is_active,
#                 'created_at': quotation.created_at.strftime('%d-%b-%Y %I:%M %p'),
#                 'updated_at': quotation.updated_at.strftime('%d-%b-%Y %I:%M %p'),
#                 'created_by': quotation.created_by.get_full_name() if quotation.created_by else 'System',
#                 'updated_by': quotation.updated_by.get_full_name() if quotation.updated_by else 'System',
#                 'histories': histories,
#             })
        
#         return JsonResponse({
#             'success': True,
#             'data': data,
#             'pagination': {
#                 'current_page': page,
#                 'total_pages': paginator.num_pages,
#                 'total_items': paginator.count,
#                 'items_per_page': limit,
#                 'has_next': current_page.has_next(),
#                 'has_previous': current_page.has_previous()
#             },
#             'total_quotations': quotations.count()
#         })
        
#     except JobSheet.DoesNotExist:
#         return JsonResponse({
#             'success': False,
#             'message': 'Job sheet not found'
#         }, status=404)
#     except Exception as e:
#         return JsonResponse({
#             'success': False,
#             'message': str(e)
#         }, status=500)


@require_GET
@csrf_exempt
def quotations_history(request):
    """
    API to fetch quotation history for a specific job sheet
    """
    try:
        job_sheet_id = request.GET.get('job_sheet_id')
        
        if not job_sheet_id:
            return JsonResponse({
                'success': False,
                'message': 'job_sheet_id is required'
            }, status=400)
        
        quotations = Quotation.objects.filter(
            jobsheet_id=job_sheet_id,
            is_active=True
        ).select_related(
            'jobsheet', 
            'jobsheet__customer',
            'created_by', 
            'updated_by'
        ).prefetch_related(
            Prefetch('histories', queryset=QuotationHistory.objects.all().order_by('-created_at'))
        ).order_by('-created_at')
        
        if not quotations.exists():
            return JsonResponse({
                'success': True,
                'data': [],
                'message': 'No quotations found for this job sheet'
            })
        
        page = int(request.GET.get('page', 1))
        limit = int(request.GET.get('limit', 10))
        
        paginator = Paginator(quotations, limit)
        current_page = paginator.page(page)
        
        data = []
        for quotation in current_page:
            histories = []
            for history in quotation.histories.all():
                action_by_email = None
                action_by_name = 'System'
                
                if history.action_by:
                    action_by_name = history.action_by.get_full_name() or history.action_by.username
                    action_by_email = history.action_by.email if hasattr(history.action_by, 'email') else None
                
                histories.append({
                    'id': history.id,
                    'status': history.status,
                    'remarks': history.remarks,
                    'action_by': action_by_name,
                    'action_by_email': action_by_email, 
                    'created_at': history.formatted_datetime,
                    'formatted_date': history.formatted_date,
                    'formatted_time': history.formatted_time
                })
            
            customer = quotation.jobsheet.customer if quotation.jobsheet else None
            customer_email = None
            customer_name = None
            customer_mobile = None
            
            if customer:
                customer_name = getattr(customer, 'full_name', None) or \
                               getattr(customer, 'name', None) or \
                               str(customer)
                
                customer_mobile = getattr(customer, 'mobile_number', None) or \
                                 getattr(customer, 'phone', None)
                
                customer_email = getattr(customer, 'email_id', None) or \
                                getattr(customer, 'email', None)
            
            created_by_email = None
            created_by_name = 'System'
            if quotation.created_by:
                created_by_name = quotation.created_by.get_full_name() or quotation.created_by.username
                created_by_email = quotation.created_by.email if hasattr(quotation.created_by, 'email') else None
            
            updated_by_email = None
            updated_by_name = 'System'
            if quotation.updated_by:
                updated_by_name = quotation.updated_by.get_full_name() or quotation.updated_by.username
                updated_by_email = quotation.updated_by.email if hasattr(quotation.updated_by, 'email') else None
            
            data.append({
                'id': quotation.id,
                'quotation_id': quotation.id,
                'quotation_number': quotation.quotation_number,
                'job_sheet_id': quotation.jobsheet.id,
                'job_sheet_number': quotation.jobsheet.job_sheet_number if quotation.jobsheet else None,
                'status': quotation.status,
                'status_display': dict(Quotation.STATUS_CHOICES).get(quotation.status, quotation.status),
                'grand_total': str(quotation.grand_total),
                'valid_until': quotation.valid_until.strftime('%d-%b-%Y') if quotation.valid_until else None,
                'is_active': quotation.is_active,
                'created_at': quotation.created_at.strftime('%d-%b-%Y %I:%M %p'),
                'updated_at': quotation.updated_at.strftime('%d-%b-%Y %I:%M %p'),
                'created_by': created_by_name,
                'created_by_email': created_by_email,  
                'updated_by': updated_by_name,
                'updated_by_email': updated_by_email,  
                'histories': histories,
                'customer_info': {
                    'name': customer_name,
                    'mobile': customer_mobile,
                    'email': customer_email,
                    'email_sent_at': quotation.email_sent_at.strftime('%d-%b-%Y %I:%M %p') if quotation.email_sent_at else None,
                    'email_opened_at': quotation.email_opened_at.strftime('%d-%b-%Y %I:%M %p') if quotation.email_opened_at else None,
                    'customer_action_at': quotation.customer_action_at.strftime('%d-%b-%Y %I:%M %p') if quotation.customer_action_at else None
                }
            })
        
        return JsonResponse({
            'success': True,
            'data': data,
            'pagination': {
                'current_page': page,
                'total_pages': paginator.num_pages,
                'total_items': paginator.count,
                'items_per_page': limit,
                'has_next': current_page.has_next(),
                'has_previous': current_page.has_previous()
            },
            'total_quotations': quotations.count()
        })
        
    except JobSheet.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': 'Job sheet not found'
        }, status=404)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)






# def split_text_by_chars(text, chars_per_line=45):
#     """Splits a long string into lines of at most `chars_per_line` characters with <br> for HTML."""
#     if not text:
#         return ""
#     lines = [text[i:i+chars_per_line] for i in range(0, len(text), chars_per_line)]
#     return "<br>".join(lines)





# @csrf_exempt
# def quotation_for_approval_email(request):
#     """
#     Move quotation to FOR_APPROVAL status and send email to customer:
#     - Updates JobSheet and Quotation status to FOR_APPROVAL.
#     - Creates ONLY ONE QuotationHistory record with the remark (no automatic status message).
#     - Sends email to customer for approval.
#     """
#     if request.method != "POST":
#         return JsonResponse({"success": False, "message": "Only POST method allowed", "status": 405}, status=405)
#     try:
#         jobsheet_id = request.POST.get("jobsheet_id")
#         remark = request.POST.get("remark", "").strip()
        
#         if not jobsheet_id:
#             return JsonResponse({"success": False, "message": "jobsheet_id is required", "status": 400}, status=400)
        
#         user = request.user if request.user.is_authenticated else None
        
#         with transaction.atomic():
#             jobsheet = JobSheet.objects.select_related('quotation', 'customer').get(id=jobsheet_id)
#             quotation = getattr(jobsheet, 'quotation', None)
#             customer = jobsheet.customer 

#             if not quotation:
#                 return JsonResponse({"success": False, "message": "Quotation not found", "status": 404}, status=404)


#             JobSheet.objects.filter(id=jobsheet_id).update(
#                 quotation_status="FOR_APPROVAL",
#                 updated_by=user,
#                 updated_at=timezone.now()
#             )
            
#             Quotation.objects.filter(id=quotation.id).update(
#                 status="FOR_APPROVAL",
#                 updated_by=user,
#                 updated_at=timezone.now()
#             )


#             QuotationHistory.objects.filter(
#                 quotation=quotation,
#                 status__icontains="Status changed from"
#             ).delete()


#             if remark:
#                 QuotationHistory.objects.create(
#                     quotation=quotation,
#                     action_by=user,
#                     status="FOR_APPROVAL",
#                     remarks=remark,
#                     created_at=timezone.now()
#                 )
#             else:
#                 QuotationHistory.objects.create(
#                     quotation=quotation,
#                     action_by=user,
#                     status="FOR_APPROVAL",
#                     remarks="Quotation sent for customer approval",
#                     created_at=timezone.now()
#                 )

#             if customer and customer.email_id:
#                 subject = f"Quotation {quotation.quotation_number} Pending Approval"
#                 quotation_link = f"https://crm.klickitsolutions.in/quotation_send_email_phase1?quotation_id={quotation.id}&jobsheet_id={jobsheet.id}&token={quotation.uuid}"

#                 html_content = f"""
#                     <!DOCTYPE html>
#                     <html>
#                     <body style="margin:0; padding:0; background-color:#f4f4f4; font-family: Arial, sans-serif;">
#                         <table width="100%" cellpadding="0" cellspacing="0" border="0" style="padding:40px 0;">
#                             <tr>
#                                 <td align="center">
#                                     <table width="600" cellpadding="0" cellspacing="0" border="0" style="background:#ffffff; border-radius:6px; box-shadow:0 0 10px rgba(0,0,0,0.1);">
#                                         <tr>
#                                             <td align="center" style="padding: 30px 0 15px 0;">
#                                                 <img src="https://upload.wikimedia.org/wikipedia/commons/4/48/Dell_Logo.svg" alt="Dell" width="120" style="display:block;">
#                                             </td>
#                                         </tr>
#                                         <tr>
#                                             <td style="padding: 0 40px 40px 40px; color:#333;">
#                                                 <p style="font-weight:bold; font-size:16px; margin:0 0 15px 0;">Hi {customer.full_name},</p>
#                                                 <p style="font-size:14px; line-height:22px; margin:0 0 25px 0; color:#333;">
#                                                     Below is a link to the quotation for your service request. Please click on the button and approve the quote for us to proceed with the service/repair.
#                                                 </p>
#                                                 <div style="text-align:center; margin-bottom: 30px;">
#                                                     <a href="{quotation_link}" target="_blank" 
#                                                     style="background-color:#00a1de; color:#ffffff; padding:12px 35px; text-decoration:none; border-radius:4px; font-weight:bold; font-size:14px; letter-spacing:1px;">
#                                                         QUOTATION
#                                                     </a>
#                                                 </div>
#                                                 <hr style="border:none; border-top:1px solid #ddd; margin: 0 0 25px 0;">
#                                                 <p style="font-size:12px; color:#555; margin:0 0 10px 0;">
#                                                     If the button above doesn't work, paste the below link into your browser.
#                                                 </p>
#                                                 <p style="font-size:12px; color:#1a73e8; word-break:break-word; margin:0 0 20px 0;">
#                                                     <a href="{quotation_link}" style="color:#1a73e8;">{quotation_link}</a>
#                                                 </p>
#                                                 <p style="font-size:14px; margin: 20px 0 5px 0;">Thank you,</p>
#                                                 <p style="font-size:12px; color:#000; line-height:18px; font-weight:bold; margin:0;">
#                                                     Dell Authorised Service Centre<br>
#                                                     504, 5th Floor, Morya Landmark - 1, Near Infinity Mall, Off Link Road, Andheri West,<br>
#                                                     (Near Infinity Mall, Behind Crytsal Plaza), Mumbai - 400053.<br>
#                                                     Ph: 02242939316<br>
#                                                     Email: <a href="mailto:info@dellsparesindia.com" style="color:#1a73e8;">info@dellsparesindia.com</a>
#                                                 </p>
#                                             </td>
#                                         </tr>
#                                     </table>
#                                 </td>
#                             </tr>
#                         </table>
#                     </body>
#                     </html>
#                 """
#                 from django.utils.html import strip_tags
#                 text_content = strip_tags(html_content)

#                 email = EmailMultiAlternatives(
#                     subject=subject,
#                     body=text_content,
#                     from_email=settings.DEFAULT_FROM_EMAIL,
#                     to=[customer.email_id],
#                 )
#                 email.attach_alternative(html_content, "text/html")
#                 email.send(fail_silently=False)
#             else:
#                 return JsonResponse({"success": False, "message": "Customer email not found", "status": 400}, status=400)

#         return JsonResponse({
#             "success": True,
#             "message": "Quotation moved to FOR_APPROVAL and email sent successfully.",
#             "status": 200,
#             "data": {"jobsheet_id": jobsheet.id, "quotation_id": quotation.id}
#         }, status=200)

#     except JobSheet.DoesNotExist:
#         return JsonResponse({"success": False, "message": "JobSheet not found", "status": 404}, status=404)
#     except Exception as e:
#         import traceback
#         print("Exception:", e)
#         print(traceback.format_exc())
#         return JsonResponse({"success": False, "message": str(e), "status": 500}, status=500)




def split_text_by_chars(text, chars_per_line=45):
    """Splits a long string into lines of at most `chars_per_line` characters with <br> for HTML."""
    if not text:
        return ""
    lines = [text[i:i+chars_per_line] for i in range(0, len(text), chars_per_line)]
    return "<br>".join(lines)





@csrf_exempt
def quotation_for_approval_email(request):
    """
    Move quotation to FOR_APPROVAL status and send email to customer:
    - Updates JobSheet and Quotation status to FOR_APPROVAL.
    - Creates ONLY ONE QuotationHistory record with the remark (no automatic status message).
    - Sends email to customer for approval.
    """
    if request.method != "POST":
        return JsonResponse({"success": False, "message": "Only POST method allowed", "status": 405}, status=405)
    try:
        jobsheet_id = request.POST.get("jobsheet_id")
        remark = request.POST.get("remark", "").strip()
        
        if not jobsheet_id:
            return JsonResponse({"success": False, "message": "jobsheet_id is required", "status": 400}, status=400)
        
        user = request.user if request.user.is_authenticated else None
        
        with transaction.atomic():
            jobsheet = JobSheet.objects.select_related('quotation', 'customer', 'branch').get(id=jobsheet_id)
            quotation = getattr(jobsheet, 'quotation', None)
            customer = jobsheet.customer
            branch = jobsheet.branch  

            if not quotation:
                return JsonResponse({"success": False, "message": "Quotation not found", "status": 404}, status=404)

   
            JobSheet.objects.filter(id=jobsheet_id).update(
                quotation_status="FOR_APPROVAL",
                updated_by=user,
                updated_at=timezone.now()
            )
            
            Quotation.objects.filter(id=quotation.id).update(
                status="FOR_APPROVAL",
                updated_by=user,
                updated_at=timezone.now()
            )

            QuotationHistory.objects.filter(
                quotation=quotation,
                status__icontains="Status changed from"
            ).delete()


            if remark:
                QuotationHistory.objects.create(
                    quotation=quotation,
                    action_by=user,
                    status="FOR_APPROVAL",
                    remarks=remark,
                    created_at=timezone.now()
                )
            else:
                QuotationHistory.objects.create(
                    quotation=quotation,
                    action_by=user,
                    status="FOR_APPROVAL",
                    remarks="Quotation sent for customer approval",
                    created_at=timezone.now()
                )

            if customer and customer.email_id:
                subject = f"Quotation {quotation.quotation_number} Pending Approval"
                quotation_link = f"https://crm.klickitsolutions.in/quotation_send_email_phase1?quotation_id={quotation.id}&jobsheet_id={jobsheet.id}&token={quotation.uuid}"


                if branch:
                    branch_name = branch.name if branch.name else "Dell Authorised Service Centre"

                    full_address = branch.address
                    if branch.city:
                        full_address += f", {branch.city}"
                    if branch.state:
                        full_address += f", {branch.state}"
                    if branch.pincode:
                        full_address += f" - {branch.pincode}"
                    if branch.country and branch.country != "India":
                        full_address += f", {branch.country}"
                    
                    branch_contact_no = branch.contact_no if branch.contact_no else ""
                    branch_additional_contact_no = branch.additional_contact_no if branch.additional_contact_no else ""
                    branch_email = branch.email if branch.email else "info@dellsparesindia.com"
                else:
                    branch_name = "Dell Authorised Service Centre"
                    full_address = "504, 5th Floor, Morya Landmark - 1, Near Infinity Mall, Off Link Road, Andheri West, Mumbai - 400053"
                    branch_contact_no = "02242939316"
                    branch_additional_contact_no = ""
                    branch_email = "info@dellsparesindia.com"


                formatted_address = split_text_by_chars(full_address, 45)
                
                contact_numbers = []
                if branch_contact_no:
                    contact_numbers.append(f"Tel: {branch_contact_no}")
                if branch_additional_contact_no:
                    contact_numbers.append(f"Mobile: {branch_additional_contact_no}")
                
                contact_line = "<br>".join(contact_numbers) if contact_numbers else ""

                html_content = f"""
                    <!DOCTYPE html>
                    <html>
                    <body style="margin:0; padding:0; background-color:#f4f4f4; font-family: Arial, sans-serif;">
                        <table width="100%" cellpadding="0" cellspacing="0" border="0" style="padding:40px 0;">
                            <tr>
                                <td align="center">
                                    <table width="600" cellpadding="0" cellspacing="0" border="0" style="background:#ffffff; border-radius:6px; box-shadow:0 0 10px rgba(0,0,0,0.1);">
                                        <tr>
                                            <td align="center" style="padding: 30px 0 15px 0;">
                                                <img src="https://upload.wikimedia.org/wikipedia/commons/4/48/Dell_Logo.svg" alt="Dell" width="120" style="display:block;">
                                            </td>
                                        </tr>
                                        <tr>
                                            <td style="padding: 0 40px 40px 40px; color:#333;">
                                                <p style="font-weight:bold; font-size:16px; margin:0 0 15px 0;">Hi {customer.full_name},</p>
                                                <p style="font-size:14px; line-height:22px; margin:0 0 25px 0; color:#333;">
                                                    Below is a link to the quotation for your service request. Please click on the button and approve the quote for us to proceed with the service/repair.
                                                </p>
                                                <div style="text-align:center; margin-bottom: 30px;">
                                                    <a href="{quotation_link}" target="_blank" 
                                                    style="background-color:#00a1de; color:#ffffff; padding:12px 35px; text-decoration:none; border-radius:4px; font-weight:bold; font-size:14px; letter-spacing:1px;">
                                                        QUOTATION
                                                    </a>
                                                </div>
                                                <hr style="border:none; border-top:1px solid #ddd; margin: 0 0 25px 0;">
                                                <p style="font-size:12px; color:#555; margin:0 0 10px 0;">
                                                    If the button above doesn't work, paste the below link into your browser.
                                                </p>
                                                <p style="font-size:12px; color:#1a73e8; word-break:break-word; margin:0 0 20px 0;">
                                                    <a href="{quotation_link}" style="color:#1a73e8;">{quotation_link}</a>
                                                </p>
                                                <p style="font-size:14px; margin: 20px 0 5px 0;">Thank you,</p>
                                                <p style="font-size:12px; color:#000; line-height:18px; font-weight:bold; margin:0;">
                                                    {branch_name}<br>
                                                    {formatted_address}<br>
                                                    {contact_line}
                                                    {f'<br>Email: <a href="mailto:{branch_email}" style="color:#1a73e8;">{branch_email}</a>' if branch_email else ''}
                                                </p>
                                            </td>
                                        </tr>
                                    </table>
                                </td>
                            </tr>
                        </table>
                    </body>
                    </html>
                """
                from django.utils.html import strip_tags
                text_content = strip_tags(html_content)

                email = EmailMultiAlternatives(
                    subject=subject,
                    body=text_content,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    to=[customer.email_id],
                )
                email.attach_alternative(html_content, "text/html")
                email.send(fail_silently=False)
            else:
                return JsonResponse({"success": False, "message": "Customer email not found", "status": 400}, status=400)

        return JsonResponse({
            "success": True,
            "message": "Quotation moved to FOR_APPROVAL and email sent successfully.",
            "status": 200,
            "data": {"jobsheet_id": jobsheet.id, "quotation_id": quotation.id}
        }, status=200)

    except JobSheet.DoesNotExist:
        return JsonResponse({"success": False, "message": "JobSheet not found", "status": 404}, status=404)
    except Exception as e:
        import traceback
        print("Exception:", e)
        print(traceback.format_exc())
        return JsonResponse({"success": False, "message": str(e), "status": 500}, status=500)
        




@csrf_exempt
def approve_quotation(request):
    """
    Approve a quotation:
    - Updates JobSheet and Quotation status to APPROVED.
    - Creates ONLY ONE QuotationHistory record with the remark (no automatic status message).
    """
    if request.method != "POST":
        return JsonResponse({"success": False, "message": "Only POST method allowed", "status": 405}, status=405)

    try:
        jobsheet_id = request.POST.get("jobsheet_id")
        remark = request.POST.get("remark", "").strip()

        if not jobsheet_id:
            return JsonResponse({"success": False, "message": "jobsheet_id is required", "status": 400}, status=400)

        user = request.user if request.user.is_authenticated else None

        with transaction.atomic():
            jobsheet = JobSheet.objects.select_related('quotation').get(id=jobsheet_id)
            quotation = getattr(jobsheet, 'quotation', None)

            if not quotation:
                return JsonResponse({"success": False, "message": "Quotation not found", "status": 404}, status=404)

            if jobsheet.quotation_status == "REJECTED":
                return JsonResponse({"success": False, "message": "Cannot approve a rejected quotation", "status": 400}, status=400)

            JobSheet.objects.filter(id=jobsheet_id).update(
                quotation_status="APPROVED",
                updated_by=user,
                updated_at=timezone.now()
            )
            
            Quotation.objects.filter(id=quotation.id).update(
                status="APPROVED",
                updated_by=user,
                updated_at=timezone.now()
            )

            QuotationHistory.objects.filter(
                quotation=quotation,
                status__icontains="Status changed from"
            ).delete()

            QuotationHistory.objects.create(
                quotation=quotation,
                action_by=user,
                status="APPROVED",
                remarks=remark if remark else "Approved by admin",
                created_at=timezone.now()
            )

        return JsonResponse({
            "success": True,
            "message": "Quotation approved successfully and history recorded.",
            "status": 200,
            "data": {"jobsheet_id": jobsheet.id, "quotation_id": quotation.id}
        }, status=200)

    except JobSheet.DoesNotExist:
        return JsonResponse({"success": False, "message": "JobSheet not found", "status": 404}, status=404)
    except Exception as e:
        import traceback
        print("Exception:", e)
        print(traceback.format_exc())
        return JsonResponse({"success": False, "message": str(e), "status": 500}, status=500)




@csrf_exempt
def reject_quotation(request):
    """
    Reject a quotation:
    - Updates JobSheet and Quotation status to REJECTED.
    - Creates ONLY ONE QuotationHistory record with the remark (no automatic status message).
    """
    if request.method != "POST":
        return JsonResponse({"success": False, "message": "Only POST method allowed", "status": 405}, status=405)
    try:
        jobsheet_id = request.POST.get("jobsheet_id")
        remark = request.POST.get("remark", "").strip()

        if not jobsheet_id:
            return JsonResponse({"success": False, "message": "jobsheet_id is required", "status": 400}, status=400)

        if not remark:
            return JsonResponse({"success": False, "message": "Remark is required for rejection", "status": 400}, status=400)

        user = request.user if request.user.is_authenticated else None

        with transaction.atomic():
            jobsheet = JobSheet.objects.select_related('quotation').get(id=jobsheet_id)
            quotation = getattr(jobsheet, 'quotation', None)

            if not quotation:
                return JsonResponse({"success": False, "message": "Quotation not found", "status": 404}, status=404)

            if jobsheet.quotation_status == "APPROVED":
                return JsonResponse({"success": False, "message": "Cannot reject an already approved quotation", "status": 400}, status=400)

            JobSheet.objects.filter(id=jobsheet_id).update(
                quotation_status="REJECTED",
                updated_by=user,
                updated_at=timezone.now()
            )
            
            Quotation.objects.filter(id=quotation.id).update(
                status="REJECTED",
                updated_by=user,
                updated_at=timezone.now()
            )

            QuotationHistory.objects.filter(
                quotation=quotation,
                status__icontains="Status changed from"
            ).delete()

            QuotationHistory.objects.create(
                quotation=quotation,
                action_by=user,
                status="REJECTED",
                remarks=remark,
                created_at=timezone.now()
            )

        return JsonResponse({
            "success": True,
            "message": "Quotation rejected successfully and history recorded.",
            "status": 200,
            "data": {"jobsheet_id": jobsheet.id, "quotation_id": quotation.id}
        }, status=200)

    except JobSheet.DoesNotExist:
        return JsonResponse({"success": False, "message": "JobSheet not found", "status": 404}, status=404)
    except Exception as e:
        import traceback
        print("Exception:", e)
        print(traceback.format_exc())
        return JsonResponse({"success": False, "message": str(e), "status": 500}, status=500)