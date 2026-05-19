import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.db import transaction
from decimal import Decimal
from ..models import *
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.db.models import Q, Prefetch
import traceback
from django.core.validators import MinValueValidator
from django.conf import settings 
import logging
from ..models import *
from django.db import IntegrityError, transaction  
import os
import uuid
import base64
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.mail import send_mail 
from django.core.mail import EmailMultiAlternatives
from django.utils.html import strip_tags
from myapp.tasks import delivered_email_task
from myapp.tasks import client_account_email  


logger = logging.getLogger(__name__)







@csrf_exempt
@require_http_methods(["POST"])
def create_billing(request):
    """
    API endpoint to create billing information with component charges
    Expected JSON format:
    {
        "jobsheet_id": 1,
        "service_type": "paid",
        "advance_paid": "1000.00",
        "move_to": "Customer Location",
        "delivery_status": "delivered",
        "gstin": "22AAAAA0000A1Z5",
        "internal_remarks": "Some remarks",
        "dont_send_alerts": false,  # false = send email, true = don't send email
        "components": [
            {
                "name": "Component 1",
                "warranty": "1 year",
                "hsn_code": "123456",
                "unit_quantity": "2",
                "rate": "500.00",
                "discount_per_unit": "0",
                "sub_total": "1000.00",
                "select_tax_class": "GST 18%",
                "tax_percent": "18",
                "tax_amount": "180.00",
                "total": "1180.00",
                "rate_including_tax": "590.00"
            }
        ]
    }
    """
    
    if request.method != "POST":
        return JsonResponse({
            'success': False,
            'message': 'Method not allowed. Use POST.'
        }, status=405)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'message': 'Invalid JSON format.'
        }, status=400)

    if 'jobsheet_id' not in data:
        return JsonResponse({
            'success': False,
            'message': 'jobsheet_id is required.'
        }, status=400)

    try:
        with transaction.atomic():
            try:
                jobsheet = JobSheet.objects.get(id=data['jobsheet_id'])
            except JobSheet.DoesNotExist:
                return JsonResponse({
                    'success': False,
                    'message': f'JobSheet with ID {data["jobsheet_id"]} does not exist.'
                }, status=404)
            
            if BillingInformation.objects.filter(jobsheet=jobsheet).exists():
                return JsonResponse({
                    'success': False,
                    'message': 'Billing information already exists for this JobSheet.'
                }, status=400)
            
            previous_status = jobsheet.current_status
            jobsheet.current_status = 'DELIVERED'
            jobsheet.save()

            dont_send_alerts = data.get('dont_send_alerts', False)
            logger.info(f"Creating billing for jobsheet {jobsheet.id} with dont_send_alerts={dont_send_alerts}")
            
            billing = BillingInformation.objects.create(
                jobsheet=jobsheet,
                service_type=data.get('service_type'),
                advance_paid=Decimal(str(data.get('advance_paid', 0))),
                payment_method=data.get('payment_method', ''),
                delivery_status=data.get('delivery_status', BillingInformation.DeliveryStatus.DELIVERED),
                gstin=data.get('gstin', ''),
                internal_remarks=data.get('internal_remarks', ''),
                customer_remark=data.get('customer_remark', ''),
                dont_send_alerts=dont_send_alerts
            )

            logger.info(f"Billing created with dont_send_alerts={billing.dont_send_alerts}")
            
            internal_remark_text = data.get('internal_remarks', '')
            if internal_remark_text and internal_remark_text.strip():

                formatted_remark = f"Delivered : {internal_remark_text.strip()}"
                InternalRemark.objects.create(
                    job_sheet=jobsheet,
                    remark=formatted_remark,
                    created_by=request.user if request.user.is_authenticated else None,
                )
                logger.info(f"Internal remark created for DELIVERED jobsheet {jobsheet.id}: {formatted_remark}")
            else:
  
                default_remark = f"Delivered : Billing created. Previous status: {previous_status}"
                InternalRemark.objects.create(
                    job_sheet=jobsheet,
                    remark=default_remark,
                    created_by=request.user if request.user.is_authenticated else None,
                )
                logger.info(f"Default internal remark created for DELIVERED jobsheet {jobsheet.id}: {default_remark}")

            history_remarks = f"{previous_status} → DELIVERED"
            if internal_remark_text and internal_remark_text.strip():
                history_remarks += f" | {internal_remark_text.strip()}"
            
            JobSheetHistory.objects.create(
                job_sheet=jobsheet,
                action_by=request.user if request.user.is_authenticated else None,
                status='DELIVERED',
                assignee=request.user if request.user.is_authenticated else None, 
                remarks=history_remarks,
                sms_sent_to_assignee=False,
                sms_sent_to_customer=False,
            )
            logger.info(f"JobSheetHistory created for jobsheet {jobsheet.id} - Status: DELIVERED with remarks: {history_remarks}")
            
            components_created = []
            components_data = []
            
            if 'components' in data and isinstance(data['components'], list):
                for component_data in data['components']:
                    if 'name' not in component_data:
                        raise Exception('Component name is required for all components.')
                    
                    component = ComponentCharge.objects.create(
                        jobsheet=jobsheet,
                        name=component_data.get('name'),
                        warranty=component_data.get('warranty', ''),
                        hsn_code=component_data.get('hsn_code', ''),
                        unit_quantity=component_data.get('unit_quantity', ''),
                        rate=component_data.get('rate', ''),
                        discount_per_unit=component_data.get('discount_per_unit', ''),
                        sub_total=component_data.get('sub_total', ''),
                        select_tax_class=component_data.get('select_tax_class', ''),
                        tax_percent=component_data.get('tax_percent', ''),
                        tax_amount=component_data.get('tax_amount', ''),
                        total=component_data.get('total', ''),
                        rate_including_tax=component_data.get('rate_including_tax', '')
                    )
                    
                    component_response = {
                        'name': component.name,
                        'unit_quantity': str(component.unit_quantity) if component.unit_quantity else '',
                        'rate': str(component.rate) if component.rate else '',
                        'sub_total': str(component.sub_total) if component.sub_total else '',
                        'tax_percent': str(component.tax_percent) if component.tax_percent else '',
                        'tax_amount': str(component.tax_amount) if component.tax_amount else '',
                        'total': str(component.total) if component.total else ''
                    }
                    
                    if component.warranty:
                        component_response['warranty'] = component.warranty
                    if component.hsn_code:
                        component_response['hsn_code'] = component.hsn_code
                    if component.discount_per_unit:
                        component_response['discount_per_unit'] = str(component.discount_per_unit)
                    if component.select_tax_class:
                        component_response['select_tax_class'] = component.select_tax_class
                    if component.rate_including_tax:
                        component_response['rate_including_tax'] = str(component.rate_including_tax)
                    
                    components_data.append(component_response)
                    components_created.append({
                        'id': component.id,
                        'name': component.name
                    })
                
                if components_created:
                    billing.update_totals_from_components()
                    
                    total_sub_total = sum(Decimal(str(c.sub_total or 0)) for c in ComponentCharge.objects.filter(jobsheet=jobsheet))
                    total_tax = sum(Decimal(str(c.tax_amount or 0)) for c in ComponentCharge.objects.filter(jobsheet=jobsheet))
                    grand_total = total_sub_total + total_tax
                else:
                    total_sub_total = Decimal('0')
                    total_tax = Decimal('0')
                    grand_total = Decimal('0')
            else:
                total_sub_total = Decimal('0')
                total_tax = Decimal('0')
                grand_total = Decimal('0')
            
            advance_paid = Decimal(str(data.get('advance_paid', 0)))
            balance_due = grand_total - advance_paid
            
            billing.total_sub_total = total_sub_total
            billing.total_tax_amount = total_tax
            billing.grand_total = grand_total
            billing.total_payable = grand_total - advance_paid  
            billing.balance_amount = balance_due
            billing.save()

            email_status = {}
            logger.info(f"Checking email condition: billing.dont_send_alerts = {billing.dont_send_alerts}")
            
            if billing.dont_send_alerts == False or billing.dont_send_alerts == 0: 
                logger.info(f"Condition met: Queueing email to customer for jobsheet #{jobsheet.job_sheet_number}")
                try:
                    customer = jobsheet.customer
                    
                    if not customer.email_id:
                        email_status = {
                            'sent': False,
                            'reason': 'Customer has no email address'
                        }
                        logger.warning(f"Email skipped for job #{jobsheet.job_sheet_number} - Customer has no email")
                    else:

                        request_data = {
                            'build_absolute_uri': request.build_absolute_uri('/'),
                            'META': {
                                'HTTP_HOST': request.META.get('HTTP_HOST', ''),
                                'wsgi.url_scheme': request.META.get('wsgi.url_scheme', 'https'),
                            }
                        }
                        
                        task = delivered_email_task.delay(
                            job_sheet_id=jobsheet.id,
                            customer_id=customer.id,
                            dont_send_alerts=False, 
                            request_data=request_data
                        )
                        
                        email_status = {
                            'queued': True,
                            'success': True,
                            'message': f'Email task queued successfully with Celery',
                            'task_id': task.id,
                            'customer_email': customer.email_id
                        }
                        
                        logger.info(f"✅ Delivered email task queued - Task ID: {task.id} for jobsheet #{jobsheet.job_sheet_number}")
                        
                except Exception as email_error:
                    logger.error(f"❌ Failed to queue email for jobsheet {jobsheet.id}: {str(email_error)}")
                    email_status = {
                        'sent': False,
                        'error': str(email_error)
                    }
            else:
                email_status = {
                    'sent': False,
                    'reason': f'Email disabled by user (dont_send_alerts={billing.dont_send_alerts})',
                    'skipped': True
                }
                logger.info(f"Email skipped for job #{jobsheet.job_sheet_number} - dont_send_alerts={billing.dont_send_alerts}")
            
            response_data = {
                'jobsheet_id': jobsheet.id,
                'service_type': billing.service_type,
                'advance_paid': str(advance_paid),
                'delivery_status': billing.delivery_status,
                'gstin': billing.gstin,
                'dont_send_alerts': billing.dont_send_alerts, 
                'components': components_data,
                'jobsheet_status': jobsheet.current_status, 
                'summary': {
                    'total_sub_total': str(total_sub_total),
                    'total_tax': str(total_tax),
                    'grand_total': str(grand_total),
                    'total_payable': str(grand_total - advance_paid),  
                    'balance_due': str(balance_due)
                },
                'email_notification': email_status  
            }
            
            return JsonResponse({
                'success': True,
                'message': 'Billing information created successfully. JobSheet status updated to Delivered.',
                'data': response_data
            }, status=201)
            
    except Exception as e:
        logger.error(f"Error creating billing: {str(e)}")
        return JsonResponse({
            'success': False,
            'message': f'Error creating billing: {str(e)}'
        }, status=500)






import json
import ast

def clean_problems_list(problems_value):
    """
    Clean and normalize problems list data from various formats
    Returns a list of problems
    """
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
def get_branch_job_sheets_with_billing_api(request):
    """
    API to fetch SPECIFIC job sheet for a branch with exact match on job_sheet_id
    Returns ONLY the exact matching record, not partial matches
    Includes complete branch details, initial check info, service information, and received items
    """
    if request.method == 'GET':
        try:
            branch_id = request.GET.get('branch_id', '').strip()
            
            if not branch_id:
                return JsonResponse({
                    'status': 'error',
                    'message': 'Branch ID is required as query parameter: ?branch_id=1'
                }, status=400)
            
            try:
                branch_id = int(branch_id)
            except ValueError:
                return JsonResponse({
                    'status': 'error',
                    'message': 'Invalid Branch ID format'
                }, status=400)

            try:
                branch = Branch.objects.get(id=branch_id, is_active=True)
                branch_details = {
                    'id': branch.id,
                    'name': branch.name,
                    'address': branch.address,
                    'city': branch.city,
                    'state': branch.state,
                    'country': branch.country,
                    'pincode': branch.pincode,
                    'contact_no': branch.contact_no,
                    'additional_contact_no': branch.additional_contact_no,
                    'email': branch.email,
                    'image': branch.image.url if branch.image else None,
                    'services_interest': branch.services_interest,
                    'sales_interest': branch.sales_interest,
                    'distribution_interest': branch.distribution_interest,
                    'is_active': branch.is_active,
                    'created_at': branch.created_at.strftime('%d-%b-%Y %I:%M %p') if branch.created_at else '',
                    'updated_at': branch.updated_at.strftime('%d-%b-%Y %I:%M %p') if branch.updated_at else '',
                    'created_by': {
                        'id': branch.created_by.id,
                        'username': branch.created_by.username,
                        'full_name': branch.created_by.get_full_name() or branch.created_by.username
                    } if branch.created_by else None,
                    'display_name': str(branch)
                }
            except Branch.DoesNotExist:
                return JsonResponse({
                    'status': 'error',
                    'message': f'Branch with ID {branch_id} not found'
                }, status=404)
            
            job_sheet_id = request.GET.get('job_sheet_id', '').strip()
            
            if not job_sheet_id:
                return JsonResponse({
                    'status': 'error',
                    'message': 'job_sheet_id is required for specific data filter. Use ?job_sheet_id=JS001 or ?job_sheet_id=101'
                }, status=400)
            

            job_sheets_qs = JobSheet.objects.filter(
                is_active=True,
                branch_id=branch_id
            )
            
            if job_sheet_id.isdigit():
                try:
                    job_id_int = int(job_sheet_id)
                    job_sheets_qs = job_sheets_qs.filter(
                        Q(id=job_id_int) |  
                        Q(job_sheet_number=job_sheet_id) |  
                        Q(job_sheet_number=f"JS{job_id_int}") |  
                        Q(job_sheet_number=f"JS{job_id_int:03d}") |  
                        Q(job_sheet_number=f"{branch_id}JS{job_id_int}") | 
                        Q(job_sheet_number=f"{branch_id}JS{job_id_int:03d}") 
                    )
                except ValueError:
                    job_sheets_qs = job_sheets_qs.none()
            else:
                job_sheets_qs = job_sheets_qs.filter(
                    Q(job_sheet_number__iexact=job_sheet_id) |  
                    Q(job_sheet_number__iexact=f"JS{job_sheet_id}") |  
                    Q(job_sheet_number__iexact=f"{branch_id}JS{job_sheet_id}") 
                )
            
            job_sheets_qs = job_sheets_qs.select_related(
                'billing_information',
                'customer',
                'product',
                'branch',
                'current_assignee',
                'created_by',
                'updated_by',
                'initial_check',
                'service_info'     
            ).prefetch_related(
                'histories',
                'component_charges',
                'received_items'
            )
            
            total_records = job_sheets_qs.count()
            
            if total_records == 0:
                return JsonResponse({
                    'status': 'success',
                    'message': f'No job sheet found for branch: {branch.name} with exact job_sheet_id: {job_sheet_id}',
                    'branch_info': branch_details,
                    'filters_applied': {
                        'branch_id': branch_id,
                        'job_sheet_id': job_sheet_id,
                        'match_type': 'exact'
                    },
                    'data': [],
                    'total_records': 0,
                    'summary': {
                        'total_job_sheets': 0,
                        'job_sheets_with_billing': 0,
                        'job_sheets_without_billing': 0,
                        'total_component_charges': 0,
                        'total_billing_amount': 0,
                        'total_advance_collected': 0,
                        'total_balance_pending': 0,
                        'job_sheets_with_initial_check': 0,
                        'job_sheets_with_service_info': 0,
                        'total_received_items': 0
                    }
                }, status=200)
            
            job_sheets = job_sheets_qs.order_by('-created_at')
            
            job_sheet_ids = [js.id for js in job_sheets]
            quotations = Quotation.objects.filter(
                jobsheet_id__in=job_sheet_ids,
                is_active=True
            ).values('id', 'quotation_number', 'status', 'jobsheet_id', 'grand_total')

            quotation_map = {}
            for q in quotations:
                if q['jobsheet_id'] not in quotation_map:
                    quotation_map[q['jobsheet_id']] = []
                quotation_map[q['jobsheet_id']].append({
                    'id': q['id'],
                    'quotation_number': q['quotation_number'],
                    'status': q['status'],
                    'grand_total': float(q['grand_total']) if q['grand_total'] else 0.0
                })
            
            today = timezone.now().date()
            
            job_sheet_data = []
            for js in job_sheets:
                tat_days = (today - js.job_sheet_date).days if js.job_sheet_date else 0
                formatted_date = js.job_sheet_date.strftime('%d-%b-%Y') if js.job_sheet_date else ''
                
                customer_info = {}
                if js.customer:
                    customer_info = {
                        'id': js.customer.id,
                        'surname': js.customer.surname or '',
                        'first_name': js.customer.first_name or '',
                        'last_name': js.customer.last_name or '',
                        'full_name': js.customer.full_name,
                        'mobile_number': js.customer.mobile_number or '',
                        'alternate_mobile_number': js.customer.alternate_mobile_number or '',
                        'email_id': js.customer.email_id or '',
                        'address1': js.customer.address1 or '',
                        'address2': js.customer.address2 or '',
                        'gstin': js.customer.gstin or '',
                        'created_at': js.customer.created_at.strftime('%d-%b-%Y') if js.customer.created_at else ''
                    }
                
                product_info = {}
                if js.product:
                    product = js.product
                    product_info = {
                        'id': product.id,
                        'product_type': product.product_type,
                        'product_type_display': product.get_product_type_display(),
                        'brand': product.brand,
                        'model_name': product.model_name or '',
                        'model_number': product.model_number or '',
                        'color': product.color or '',
                        'configuration': product.configuration or '',
                        'password_info': product.password_info or '',
                        'serial_number_1': product.serial_number_1 or '',
                        'serial_number_2': product.serial_number_2 or '',
                        'status': product.status or '',
                        'warranty_reference': product.warranty_reference or '',
                        'reported_problems': clean_problems_list(product.reported_problems),
                        'problem_description': product.problem_description or '',
                        'product_condition': product.product_condition or '',
                        'estimated_cost': float(product.estimated_cost) if product.estimated_cost else 0.0,
                        'advance_paid': float(product.advance_paid) if product.advance_paid else 0.0
                    }
                
                assignee_info = {}
                if js.current_assignee:
                    assignee_info = {
                        'id': js.current_assignee.id,
                        'username': js.current_assignee.username,
                        'first_name': js.current_assignee.first_name or '',
                        'last_name': js.current_assignee.last_name or '',
                        'full_name': js.current_assignee.get_full_name() or js.current_assignee.username,
                        'email': js.current_assignee.email or ''
                    }
                
                billing_info = {}
                if hasattr(js, 'billing_information') and js.billing_information:
                    billing = js.billing_information
                    billing_info = {
                        'id': billing.id,
                        'service_type': billing.service_type,
                        'service_type_display': billing.get_service_type_display(),
                        'total_sub_total': float(billing.total_sub_total),
                        'total_tax_amount': float(billing.total_tax_amount),
                        'grand_total': float(billing.grand_total),
                        'advance_paid': float(billing.advance_paid),
                        'total_payable': float(billing.total_payable),
                        'balance_amount': float(billing.balance_amount),
                        'move_to': billing.move_to or '',
                        'delivery_status': billing.delivery_status,
                        'delivery_status_display': billing.get_delivery_status_display(),
                        'gstin': billing.gstin or '',
                        'internal_remarks': billing.internal_remarks or '',
                        'customer_remark': billing.customer_remark or '',
                        'dont_send_alerts': billing.dont_send_alerts,
                        'payment_method': billing.payment_method or '',
                        'created_at': billing.created_at.strftime('%d-%b-%Y %I:%M %p'),
                        'updated_at': billing.updated_at.strftime('%d-%b-%Y %I:%M %p')
                    }
                
                initial_check_info = {}
                if hasattr(js, 'initial_check') and js.initial_check:
                    ic = js.initial_check
                    initial_check_info = {
                        'job_sheet_id': ic.job_sheet_id,
                        'initial_check_date': ic.initial_check_date.strftime('%d-%b-%Y') if ic.initial_check_date else '',
                        'revised_estimate': float(ic.revised_estimate) if ic.revised_estimate else None,
                        'problem_diagnosed': ic.problem_diagnosed or '',
                        'move_to': ic.move_to,
                        'move_to_display': dict(InitialCheckInformation.MOVE_TO_CHOICES).get(ic.move_to, '') if ic.move_to else '',
                        'send_notification': ic.send_notification,
                        'created_by': {
                            'id': ic.created_by.id,
                            'username': ic.created_by.username,
                            'full_name': ic.created_by.get_full_name() or ic.created_by.username
                        } if ic.created_by else None,
                        'updated_by': {
                            'id': ic.updated_by.id,
                            'username': ic.updated_by.username,
                            'full_name': ic.updated_by.get_full_name() or ic.updated_by.username
                        } if ic.updated_by else None,
                        'created_at': ic.created_at.strftime('%d-%b-%Y %I:%M %p') if ic.created_at else '',
                        'updated_at': ic.updated_at.strftime('%d-%b-%Y %I:%M %p') if ic.updated_at else ''
                    }
                
                service_info = {}
                if hasattr(js, 'service_info') and js.service_info:
                    si = js.service_info
                    service_info = {
                        'job_sheet_id': si.job_sheet_id,
                        'service_date': si.service_date.strftime('%d-%b-%Y') if si.service_date else '',
                        'internal_remarks': si.internal_remarks or '',
                        'customer_remarks': si.customer_remarks or '',
                        'send_notifications': si.send_notifications,
                        'created_at': si.created_at.strftime('%d-%b-%Y %I:%M %p') if si.created_at else '',
                        'updated_at': si.updated_at.strftime('%d-%b-%Y %I:%M %p') if si.updated_at else ''
                    }
                
                # Fetch received items
                received_items = []
                for item in js.received_items.all().order_by('-created_at'):
                    received_items.append({
                        'id': item.id,
                        'item_name': item.item_name,
                        'reference_number': item.reference_number or '',
                        'created_at': item.created_at.strftime('%d-%b-%Y %I:%M %p') if item.created_at else ''
                    })
                
                component_charges = []
                for component in js.component_charges.all():
                    component_charges.append({
                        'id': component.id,
                        'name': component.name,
                        'rate_including_tax': component.rate_including_tax or '',
                        'warranty': component.warranty or '',
                        'hsn_code': component.hsn_code or '',
                        'unit_quantity': component.unit_quantity or '',
                        'rate': component.rate or '',
                        'discount_per_unit': component.discount_per_unit or '',
                        'sub_total': component.sub_total or '',
                        'select_tax_class': component.select_tax_class or '',
                        'tax_percent': component.tax_percent or '',
                        'tax_amount': component.tax_amount or '',
                        'total': component.total or '',
                    })
                
                history_logs = []
                try:
                    histories = js.histories.all().order_by('-created_at')[:5]
                    
                    for history in histories:
                        action_by_info = {}
                        if history.action_by:
                            action_by_info = {
                                'id': history.action_by.id,
                                'username': history.action_by.username,
                                'full_name': history.action_by.get_full_name() or history.action_by.username,
                                'email': history.action_by.email or ''
                            }
                        
                        assignee_history_info = {}
                        if history.assignee:
                            assignee_history_info = {
                                'id': history.assignee.id,
                                'username': history.assignee.username,
                                'full_name': history.assignee.get_full_name() or history.assignee.username,
                                'email': history.assignee.email or ''
                            }
                        
                        history_logs.append({
                            'id': history.id,
                            'action_by': action_by_info,
                            'status': history.status,
                            'assignee': assignee_history_info,
                            'remarks': history.remarks or '',
                            'sms_sent_to_assignee': history.sms_sent_to_assignee,
                            'sms_sent_to_customer': history.sms_sent_to_customer,
                            'sms_sent_at': history.sms_sent_at.strftime('%d-%b-%Y %I:%M %p') if history.sms_sent_at else '',
                            'created_at': history.created_at.strftime('%d-%b-%Y %I:%M %p')
                        })
                except Exception as e:
                    print(f"Error fetching history for job sheet {js.id}: {str(e)}")
                
                job_quotations = quotation_map.get(js.id, [])
                
                financial_summary = {
                    'total_estimated_cost': product_info.get('estimated_cost', 0) if product_info else 0,
                    'product_advance_paid': product_info.get('advance_paid', 0) if product_info else 0,
                    'billing_grand_total': billing_info.get('grand_total', 0) if billing_info else 0,
                    'billing_advance_paid': billing_info.get('advance_paid', 0) if billing_info else 0,
                    'billing_total_payable': billing_info.get('total_payable', 0) if billing_info else 0,
                    'billing_balance': billing_info.get('balance_amount', 0) if billing_info else 0,
                    'total_components': len(component_charges)
                }
                
                job_sheet_info = {
                    'id': js.id,
                    'job_sheet_number': js.job_sheet_number,
                    'job_sheet_date': formatted_date,
                    'service_type': js.service_type,
                    'current_status': js.current_status,
                    'quotation_status': js.quotation_status,
                    'quotations': job_quotations,
                    'quotation_count': len(job_quotations),
                    'latest_quotation': job_quotations[0] if job_quotations else None,
                    'quotation_id': job_quotations[0]['id'] if job_quotations else None,
                    'tat_days': tat_days,
                    'tat_display': f"{tat_days} days",
                    'expected_completion_date': js.expected_completion_date.strftime('%d-%b-%Y') if js.expected_completion_date else '',
                    'send_notifications': js.send_notifications,
                    'created_at': js.created_at.strftime('%d-%b-%Y %I:%M %p'),
                    'updated_at': js.updated_at.strftime('%d-%b-%Y %I:%M %p'),
                    'customer': customer_info,
                    'product': product_info,
                    'assignee': assignee_info,
                    'created_by_id': js.created_by.id if js.created_by else None,
                    'created_by_name': js.created_by.get_full_name() if js.created_by else '',
                    'updated_by_id': js.updated_by.id if js.updated_by else None,
                    'updated_by_name': js.updated_by.get_full_name() if js.updated_by else '',
                    'history': history_logs,
                    'history_count': len(history_logs),
                    'billing_information': billing_info,
                    'initial_check': initial_check_info,
                    'has_initial_check': bool(initial_check_info),
                    'service_information': service_info, 
                    'has_service_info': bool(service_info),
                    'received_items': received_items,
                    'received_items_count': len(received_items),
                    'component_charges': component_charges,
                    'component_charges_count': len(component_charges),
                    'financial_summary': financial_summary,
                    'has_billing': bool(billing_info)
                }
                
                job_sheet_data.append(job_sheet_info)
            
            filter_summary = {
                'branch_id': branch_id,
                'job_sheet_id': job_sheet_id,
                'match_type': 'exact'
            }
            
            response_data = {
                'status': 'success',
                'message': f'Found {total_records} job sheet(s) for branch: {branch.name} with exact match: {job_sheet_id}',
                'branch_info': branch_details,
                'filters_applied': filter_summary,
                'data': job_sheet_data,
                'total_records': total_records,
                'summary': {
                    'total_job_sheets': total_records,
                    'job_sheets_with_billing': sum(1 for js in job_sheet_data if js['has_billing']),
                    'job_sheets_without_billing': sum(1 for js in job_sheet_data if not js['has_billing']),
                    'job_sheets_with_initial_check': sum(1 for js in job_sheet_data if js['has_initial_check']),
                    'job_sheets_with_service_info': sum(1 for js in job_sheet_data if js['has_service_info']),
                    'total_component_charges': sum(js['component_charges_count'] for js in job_sheet_data),
                    'total_billing_amount': sum(js['financial_summary']['billing_grand_total'] for js in job_sheet_data),
                    'total_advance_collected': sum(js['financial_summary']['billing_advance_paid'] for js in job_sheet_data),
                    'total_balance_pending': sum(js['financial_summary']['billing_balance'] for js in job_sheet_data),
                    'total_received_items': sum(js['received_items_count'] for js in job_sheet_data)
                }
            }
            
            return JsonResponse(response_data, status=200)
            
        except ValueError as e:
            return JsonResponse({
                'status': 'error',
                'message': f'Invalid parameter value: {str(e)}'
            }, status=400)
            
        except Exception as e:
            traceback.print_exc()
            return JsonResponse({
                'status': 'error',
                'message': f'Failed to fetch job sheets: {str(e)}'
            }, status=500)
    
    return JsonResponse({
        'status': 'error',
        'message': 'Only GET method is allowed'
    }, status=405)




@csrf_exempt
def trigger_client_account_email(request):
    """
    Single API to trigger client account email via AJAX
    """
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Only POST method allowed'}, status=405)
    try:
        data = json.loads(request.body)
        job_sheet_id = data.get('jobsheet_id')
        
        if not job_sheet_id:
            return JsonResponse({'success': False, 'message': 'Job Sheet ID is required'})
        
        try:
            jobsheet = JobSheet.objects.select_related('customer', 'branch').get(id=job_sheet_id)
        except JobSheet.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Job Sheet not found'})
        
        customer = jobsheet.customer
        if not customer or not customer.email_id:
            return JsonResponse({
                'success': False, 
                'message': 'No email address found for this customer'
            })
        
        request_data = {
            'build_absolute_uri': request.build_absolute_uri('/'),
            'META': {
                'HTTP_HOST': request.META.get('HTTP_HOST', ''),
                'wsgi.url_scheme': request.META.get('wsgi.url_scheme', 'https'),
            }
        }
        
        base_url = request_data['build_absolute_uri'].rstrip('/')
        
        branch = jobsheet.branch
        branch_name = branch.name if branch else ""
        branch_address = branch.address if branch else ""
        branch_phone = branch.contact_no if branch else ""
        branch_email = branch.email if branch else ""
        
        contact_html = ""
        if branch_phone:
            contact_html += f"<br>Ph: {branch_phone}"
        if branch_email:
            contact_html += f"<br>Email: <a href='mailto:{branch_email}'>{branch_email}</a>"
        
        formatted_address = branch_address.replace(",", ",") if branch_address else ""
        
        branch_id = branch.id if branch else ""
        job_link = f"{base_url}/send_client_account?branch_id={branch_id}&jobsheet_id={jobsheet.id}"
        
        customer_name = f"{customer.first_name} {customer.last_name}"
        subject = f"My Invoice and device delivery, JSno. {jobsheet.job_sheet_number}"
        
        task = client_account_email.delay(
            to_email=customer.email_id,
            subject=subject,
            customer_name=customer_name,
            job_link=job_link,
            branch_name=branch_name,
            formatted_address=formatted_address,
            contact_html=contact_html
        )
        
        logger.info(f"✅ Email queued - Task ID: {task.id} for job #{jobsheet.job_sheet_number}")
        
        return JsonResponse({
            'success': True,
            'message': 'Email has been queued successfully',
            'data': {
                'task_id': task.id,
                'customer_email': customer.email_id,
                'job_sheet_number': jobsheet.job_sheet_number,
                'job_link': job_link
            }
        })
            
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'message': 'Invalid JSON data'})
    except Exception as e:
        logger.error(f"Error in trigger_client_account_email: {str(e)}")
        return JsonResponse({'success': False, 'message': f'Server error: {str(e)}'})