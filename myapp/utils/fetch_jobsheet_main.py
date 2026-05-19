
from django.db.models import Q
from django.utils import timezone
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.shortcuts import render, get_object_or_404
import json
from ..models import *
from django.http import StreamingHttpResponse
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.core.paginator import Paginator, EmptyPage
from django.db.models import Prefetch
import logging
import hashlib
from datetime import datetime

logger = logging.getLogger(__name__)



@login_required
@csrf_exempt
@require_POST
def create_jobsheet_history(request):
    """
    Create a JobSheetHistory entry for tracking assignment changes
    This doesn't update the JobSheet model, just tracks history
    """
    try:
        data = json.loads(request.body)
        job_sheet_id = data.get('job_sheet_id')
        assignee_id = data.get('assignee_id')
        remarks = data.get('remarks', '')
        sms_to_assignee = data.get('sms_sent_to_assignee', False)
        sms_to_customer = data.get('sms_sent_to_customer', False)
        
        if not job_sheet_id:
            return JsonResponse({
                'success': False,
                'message': 'Job Sheet ID is required',
                'errors': {'job_sheet_id': 'This field is required'}
            }, status=400)
        
        job_sheet = get_object_or_404(JobSheet, id=job_sheet_id, is_active=True)

        current_status = job_sheet.current_status
        
        assignee = None
        if assignee_id:
            try:
                assignee = get_object_or_404(User, id=assignee_id, is_active=True)
            except:
                return JsonResponse({
                    'success': False,
                    'message': 'Assignee not found or inactive'
                }, status=404)
        
        with transaction.atomic():
            history_entry = JobSheetHistory.objects.create(
                job_sheet=job_sheet,
                action_by=request.user,
                status=current_status,
                assignee=assignee,
                remarks=remarks,
                sms_sent_to_assignee=sms_to_assignee,
                sms_sent_to_customer=sms_to_customer,
                sms_sent_at=timezone.now() if (sms_to_assignee or sms_to_customer) else None
            )
            
            response_data = {
                'success': True,
                'message': 'Job Sheet history entry created successfully',
                'history_entry': {
                    'id': history_entry.id,
                    'job_sheet_id': job_sheet.id,
                    'job_sheet_number': job_sheet.job_sheet_number,
                    'action_by': {
                        'id': request.user.id,
                        'username': request.user.username,
                        'email': request.user.email,
                        'full_name': request.user.get_full_name() or request.user.username
                    },
                    'status': current_status,  
                    'assignee': {
                        'id': assignee.id if assignee else None,
                        'username': assignee.username if assignee else None,
                        'email': assignee.email if assignee else None,
                        'full_name': assignee.get_full_name() if assignee else None
                    } if assignee else None,
                    'remarks': remarks,
                    'sms_sent': {
                        'to_assignee': sms_to_assignee,
                        'to_customer': sms_to_customer,
                        'sent_at': history_entry.sms_sent_at.isoformat() if history_entry.sms_sent_at else None
                    },
                    'created_at': history_entry.created_at.isoformat(),
                    'created_date': history_entry.created_at.strftime('%d-%b-%Y'),
                    'created_time': history_entry.created_at.strftime('%I:%M %p')
                }
            }

            print(response_data,'===============================================================')
        
        return JsonResponse(response_data, status=201)
        
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'message': 'Invalid JSON data in request body'
        }, status=400)
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error creating job sheet history: {str(e)}'
        }, status=500)