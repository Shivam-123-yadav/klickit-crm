from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from django.core.validators import MinValueValidator
from django.utils import timezone
from django.conf import settings 
import json
import logging
from ..models import *
from django.db.models import Q
from django.http import JsonResponse
from django.db import IntegrityError, transaction  
import os
import uuid
import base64
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.mail import send_mail 
from django.core.mail import EmailMultiAlternatives
from django.utils.html import strip_tags
from myapp.tasks import closed_jobsheet_email_task , return_without_repaired_email_task



logger = logging.getLogger(__name__)



@login_required
@csrf_exempt
@require_http_methods(["POST"])
def update_initial_check(request):
    """API to update job sheet with initial check or service information"""
    try:
        data = json.loads(request.body) if request.body else request.POST
        
        job_sheet_id = data.get('job_sheet_id')
        move_to = data.get('moveTo')  
        remarks = data.get('remarks')  
        no_alerts_raw = data.get('noAlerts', False)
        
        if isinstance(no_alerts_raw, str):
            no_alerts = no_alerts_raw.lower() == 'true'
        else:
            no_alerts = bool(no_alerts_raw)
        
        date_value = data.get('dateValue')  
        problem_diagnosed = data.get('problem_diagnosed') 
        revised_estimate = data.get('revised_estimate')
        
        service_date = data.get('service_date')
        service_remarks_internal = data.get('service_remarks_internal')  
        service_remarks_customer = data.get('service_remarks_customer')
        
        if not job_sheet_id:
            return JsonResponse({
                'status': 'error',
                'message': 'Job sheet ID is required'
            }, status=400)
        
        try:
            job_sheet_id = int(job_sheet_id)
        except (ValueError, TypeError):
            return JsonResponse({
                'status': 'error',
                'message': 'Invalid job sheet ID format'
            }, status=400)

        try:
            job_sheet = JobSheet.objects.select_related('customer', 'branch').get(id=job_sheet_id)
        except JobSheet.DoesNotExist:
            return JsonResponse({
                'status': 'error',
                'message': 'Job sheet not found'
            }, status=400)
        
        if move_to == 'service':
            if not date_value:
                return JsonResponse({
                    'status': 'error',
                    'message': 'Date is required for initial check'
                }, status=400)
            
            if not problem_diagnosed or not problem_diagnosed.strip():
                return JsonResponse({
                    'status': 'error',
                    'message': 'Problem diagnosed is required for initial check'
                }, status=400)
            
            if not service_date:
                return JsonResponse({
                    'status': 'error',
                    'message': 'Service date is required'
                }, status=400)
            
            if not service_remarks_internal or not service_remarks_internal.strip():
                return JsonResponse({
                    'status': 'error',
                    'message': 'Service remarks (internal) is required'
                }, status=400)
        else:
            if not date_value:
                return JsonResponse({
                    'status': 'error',
                    'message': 'Date is required'
                }, status=400)
            
            if not problem_diagnosed or not problem_diagnosed.strip():
                return JsonResponse({
                    'status': 'error',
                    'message': 'Problem diagnosed is required'
                }, status=400)
        
        valid_move_to_choices = [choice[0] for choice in InitialCheckInformation.MOVE_TO_CHOICES]
        valid_move_to_choices.append('saveexit')
        
        if move_to and move_to not in valid_move_to_choices:
            return JsonResponse({
                'status': 'error',
                'message': f'Invalid move_to value. Must be one of: {", ".join(valid_move_to_choices)}'
            }, status=400)
        
        if revised_estimate:
            try:
                revised_estimate = float(revised_estimate)
                if revised_estimate < 0:
                    return JsonResponse({
                        'status': 'error',
                        'message': 'Revised estimate cannot be negative'
                    }, status=400)
            except (ValueError, TypeError):
                return JsonResponse({
                    'status': 'error',
                    'message': 'Invalid revised estimate format'
                }, status=400)
        
        previous_status = job_sheet.current_status
        
        status_display_names = {
            'pending': 'Pending',
            'parts_pending': 'Parts-pending',
            'service': 'Service',
            'return_without_repair': 'Return Without Repair',
            'saveexit': 'Initial Check'
        }
        
        with transaction.atomic():
            initial_check, created = InitialCheckInformation.objects.update_or_create(
                job_sheet=job_sheet,
                defaults={
                    'initial_check_date': date_value or timezone.now().date(),
                    'revised_estimate': revised_estimate if revised_estimate else None,
                    'problem_diagnosed': problem_diagnosed.strip(),
                    'move_to': move_to if move_to != 'saveexit' else None,
                    'send_notification': not no_alerts,
                    'updated_by': request.user
                }
            )
            
            if created:
                initial_check.created_by = request.user
                initial_check.save()
            
            if remarks and remarks.strip():
                status_display = status_display_names.get(move_to, move_to.replace('_', ' ').title())
                formatted_remark = f"{status_display} : {remarks.strip()}"
                
                remark = RemarkHistory.objects.create(
                    job_sheet=job_sheet,
                    remark_by=request.user,
                    remark_text=formatted_remark
                )
                logger.info(f"RemarkHistory created for job #{job_sheet.job_sheet_number}: {formatted_remark}")
            
            if remarks and remarks.strip():
                status_display = status_display_names.get(move_to, move_to.replace('_', ' ').title())
                
                formatted_internal_remark = f"{status_display} : {remarks.strip()}"
                
                internal_remark = InternalRemark.objects.create(
                    job_sheet=job_sheet,
                    remark=formatted_internal_remark,
                    created_by=request.user
                )
                logger.info(f"InternalRemark created for job #{job_sheet.job_sheet_number}: {formatted_internal_remark}")
            else:
                if problem_diagnosed and problem_diagnosed.strip():
                    status_display = status_display_names.get(move_to, move_to.replace('_', ' ').title())
                    formatted_internal_remark = f"{status_display} : {problem_diagnosed.strip()}"
                    
                    internal_remark = InternalRemark.objects.create(
                        job_sheet=job_sheet,
                        remark=formatted_internal_remark,
                        created_by=request.user
                    )
                    logger.info(f"InternalRemark created for job #{job_sheet.job_sheet_number}: {formatted_internal_remark}")
            
            if move_to == 'service':
                service_info, service_created = ServiceInformation.objects.update_or_create(
                    job_sheet=job_sheet,
                    defaults={
                        'service_date': service_date,
                        'internal_remarks': service_remarks_internal.strip(),
                        'customer_remarks': service_remarks_customer.strip() if service_remarks_customer else None,
                        'send_notifications': not no_alerts
                    }
                )
                logger.info(f"ServiceInformation created for CLOSED job #{job_sheet.job_sheet_number}")
                
                spare_parts_data = data.get('spare_parts', [])
                if spare_parts_data and isinstance(spare_parts_data, list):
                    service_info.spare_parts.all().delete()
                    
                    for part_data in spare_parts_data:
                        ServiceSparePart.objects.create(
                            service_info=service_info,
                            part_name=part_data.get('name'),
                            part_type=part_data.get('type', 'Self'),
                            status=part_data.get('status'),
                            warranty=part_data.get('warranty', 'yes'),
                            batch=part_data.get('batch'),
                            hsn_code=part_data.get('hsn'),
                            serial_no=part_data.get('si_no'),
                            new_warranty_details=part_data.get('new_warranty'),
                            rate=part_data.get('rate', 0),
                            quantity=part_data.get('quantity', 1)
                        )
            
            elif move_to == 'return_without_repair':
                default_service_remarks = f"RWR - Return Without Repair - {problem_diagnosed.strip()}"
                if remarks and remarks.strip():
                    default_service_remarks = f"RWR - {remarks.strip()}"
                
                service_info, service_created = ServiceInformation.objects.update_or_create(
                    job_sheet=job_sheet,
                    defaults={
                        'service_date': timezone.now().date(),
                        'internal_remarks': default_service_remarks,
                        'customer_remarks': "Customer opted for Return Without Repair",
                        'send_notifications': not no_alerts
                    }
                )
                
                if service_created:
                    logger.info(f"Default ServiceInformation CREATED for RWR job #{job_sheet.job_sheet_number}")
                else:
                    logger.info(f"Default ServiceInformation UPDATED for RWR job #{job_sheet.job_sheet_number}")
                
                if hasattr(models, 'RWRInformation'):
                    rwr_info, rwr_created = RWRInformation.objects.update_or_create(
                        job_sheet=job_sheet,
                        defaults={
                            'rwr_date': timezone.now().date(),
                            'internal_remarks': default_service_remarks,
                            'customer_remarks': "Customer opted for Return Without Repair",
                            'reason': problem_diagnosed.strip(),
                            'send_notifications': not no_alerts
                        }
                    )
                    logger.info(f"RWRInformation created for job #{job_sheet.job_sheet_number}")
            
            status_mapping = {
                'pending': 'PENDING',
                'parts_pending': 'PARTS-PENDING',
                'service': 'CLOSED',
                'return_without_repair': 'RWR',
                'saveexit': 'INITIAL_CHECK'
            }
            
            status_updated = False
            new_status = None
            
            if move_to and move_to in status_mapping:
                new_status = status_mapping[move_to]
                job_sheet.current_status = new_status
                job_sheet.updated_by = request.user
                job_sheet.updated_at = timezone.now()
                job_sheet.save()
                status_updated = True
            
            assignee_user = job_sheet.assignee if hasattr(job_sheet, 'assignee') and job_sheet.assignee else request.user
            history_status = new_status if new_status else previous_status
            
            should_create_history = (
                status_updated or
                move_to == 'saveexit' or
                move_to == 'service' or
                move_to == 'return_without_repair'
            )
            
            if should_create_history:
                history_entry = JobSheetHistory.objects.create(
                    job_sheet=job_sheet,
                    action_by=request.user,
                    status=history_status,
                    assignee=assignee_user,
                    remarks=remarks.strip() if remarks else f"Initial check completed - Moved to {move_to}",
                    sms_sent_to_assignee=False,
                    sms_sent_to_customer=False,
                    sms_sent_at=None
                )
                logger.info(f"JobSheetHistory created for job #{job_sheet.job_sheet_number} with status {history_status}")

            
            email_sent_status = None
            
            send_notifications_value = no_alerts  
            
            should_send_closed_email = (
                move_to == 'service' and  
                send_notifications_value == False and  #
                job_sheet.customer and   
                job_sheet.customer.email_id  
            )
            
            should_send_rwr_email = (
                move_to == 'return_without_repair' and  
                send_notifications_value == False and  
                job_sheet.customer and   
                job_sheet.customer.email_id  
            )
            
            request_data = {
                'build_absolute_uri': request.build_absolute_uri('/'),
                'META': {
                    'HTTP_HOST': request.META.get('HTTP_HOST', ''),
                    'wsgi.url_scheme': request.META.get('wsgi.url_scheme', 'https'),
                }
            }
            
            if should_send_closed_email:
                logger.info(f"Queueing CLOSED email task for job #{job_sheet.job_sheet_number}")
                try:
                    customer = job_sheet.customer
                    
                    task = closed_jobsheet_email_task.delay(
                        job_sheet_id=job_sheet.id,
                        customer_id=customer.id,
                        send_notification=False, 
                        request_data=request_data
                    )
                    
                    email_sent_status = {
                        'success': True,
                        'message': 'Closed email task queued successfully with Celery',
                        'task_id': task.id,
                        'queued': True,
                        'email_type': 'closed'
                    }
                    
                    logger.info(f"✅ Closed email task queued - Task ID: {task.id}")
                    
                except Exception as email_error:
                    logger.error(f"Failed to queue closed email: {str(email_error)}")
                    email_sent_status = {'success': False, 'error': str(email_error), 'email_type': 'closed'}
            
            elif should_send_rwr_email:
                logger.info(f"Queueing RWR email task for job #{job_sheet.job_sheet_number}")
                try:
                    customer = job_sheet.customer
                    

                    task = return_without_repaired_email_task.delay(
                        job_sheet_id=job_sheet.id,
                        customer_id=customer.id,
                        send_notification=False, 
                        request_data=request_data
                    )
                    
                    email_sent_status = {
                        'success': True,
                        'message': 'RWR email task queued successfully with Celery',
                        'task_id': task.id,
                        'queued': True,
                        'email_type': 'rwr'
                    }
                    
                    logger.info(f"✅ RWR email task queued - Task ID: {task.id}")
                    
                except Exception as email_error:
                    logger.error(f"Failed to queue RWR email: {str(email_error)}")
                    email_sent_status = {'success': False, 'error': str(email_error), 'email_type': 'rwr'}
            
            else:
                if move_to not in ['service', 'return_without_repair']:
                    logger.info(f"Email skipped for job #{job_sheet.job_sheet_number} - Status is {move_to} (only CLOSED and RWR get email)")
                elif send_notifications_value == True:
                    logger.info(f"Email skipped for job #{job_sheet.job_sheet_number} - send_notifications={send_notifications_value} (True means user opted out)")
                elif not job_sheet.customer or not job_sheet.customer.email_id:
                    logger.warning(f"Email skipped for job #{job_sheet.job_sheet_number} - Customer has no email")
                else:
                    logger.info(f"Email skipped for job #{job_sheet.job_sheet_number} - Unknown reason")
                
                email_sent_status = {
                    'success': True,
                    'message': 'Email skipped based on conditions',
                    'skipped': True
                }
            
            if should_create_history and 'history_entry' in locals():
                if email_sent_status and email_sent_status.get('queued'):
                    history_entry.sms_sent_to_customer = True
                    history_entry.sms_sent_at = timezone.now()
                    history_entry.save(update_fields=['sms_sent_to_customer', 'sms_sent_at'])
        
        response_data = {
            'status': 'success',
            'message': 'Job sheet information updated successfully',
            'data': {
                'job_sheet_id': job_sheet.id,
                'job_sheet_number': job_sheet.job_sheet_number,
                'initial_check_date': str(initial_check.initial_check_date),
                'move_to': move_to,
                'current_status': job_sheet.current_status,
                'status_updated': status_updated,
                'created': created,
                'remark_created': bool(remarks and remarks.strip()),
                'history_created': should_create_history,
                'internal_remark_created': bool(remarks and remarks.strip() or problem_diagnosed)
            }
        }
        
        if email_sent_status:
            response_data['email_notification'] = {
                'send_notifications_value': send_notifications_value,
                'triggered': bool(should_send_closed_email or should_send_rwr_email),
                'success': email_sent_status.get('success', False),
                'message': email_sent_status.get('message', ''),
                'skipped': email_sent_status.get('skipped', False),
                'email_type': email_sent_status.get('email_type', '')
            }
            
            if email_sent_status.get('task_id'):
                response_data['email_notification']['celery_task_id'] = email_sent_status.get('task_id')
                response_data['email_notification']['task_status_url'] = f"/api/task-status/{email_sent_status.get('task_id')}/"
            
            if email_sent_status.get('success') and not email_sent_status.get('skipped') and job_sheet.customer:
                response_data['email_notification']['customer_email'] = job_sheet.customer.email_id
        
        if move_to == 'service':
            response_data['redirect'] = False
            response_data['ui_action'] = 'service_completed'
            response_data['message'] = 'Job moved to Closed status with service information'
            response_data['current_status'] = 'CLOSED'
            if 'service_info' in locals():
                response_data['data']['service_info'] = {
                    'service_date': str(service_info.service_date),
                    'internal_remarks': service_info.internal_remarks,
                    'spare_parts_count': service_info.spare_parts.count() if hasattr(service_info, 'spare_parts') else 0
                }
            
        elif move_to == 'saveexit':
            response_data['redirect'] = True
            response_data['redirect_url'] = 'https://crm.klickitsolutions.in/service_base_rest_api'
            response_data['ui_action'] = 'exit'
            response_data['message'] = 'Initial check saved successfully. Redirecting to dashboard...'
            response_data['current_status'] = 'INITIAL_CHECK'
            
        elif move_to == 'return_without_repair':
            response_data['redirect'] = False
            response_data['ui_action'] = 'return_view'
            response_data['message'] = 'Job marked as Return Without Repair'
            response_data['current_status'] = 'RWR'
            if 'service_info' in locals():
                response_data['data']['service_info'] = {
                    'service_date': str(service_info.service_date),
                    'internal_remarks': service_info.internal_remarks,
                    'is_rwr_default': True
                }
            
        elif move_to in ['pending', 'parts_pending']:
            response_data['redirect'] = False
            response_data['ui_action'] = 'pending_view'
            response_data['message'] = f'Job status updated to {move_to.replace("_", " ").title()}'
            response_data['current_status'] = status_mapping.get(move_to, move_to.upper())
            
        else:
            response_data['redirect'] = False
            response_data['ui_action'] = 'updated'
            response_data['message'] = 'Job sheet information updated successfully'
        
        return JsonResponse(response_data)
        
    except json.JSONDecodeError:
        return JsonResponse({
            'status': 'error',
            'message': 'Invalid JSON data format'
        }, status=400)
        
    except Exception as e:
        logger.error(f"Error in update_initial_check: {str(e)}", exc_info=True)
        
        if settings.DEBUG:
            error_message = str(e)
        else:
            error_message = 'An internal server error occurred'
        
        return JsonResponse({
            'status': 'error',
            'message': error_message
        }, status=500)