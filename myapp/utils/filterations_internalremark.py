from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.shortcuts import get_object_or_404
import json
from ..models import *
from django.contrib.auth.decorators import login_required



@login_required
@csrf_exempt
@require_http_methods(["POST"])
def get_internal_remarks_by_jobsheet(request):
    """
    API to get internal remarks by job_sheet_id using POST method
    Method: POST
    Parameters: job_sheet_id (required)
    """
    import logging
    from django.core import serializers
    from django.utils import timezone
    
    logger = logging.getLogger(__name__)
    
    try:
        job_sheet_id = request.POST.get('job_sheet_id')
        
        if not job_sheet_id:
            return JsonResponse({
                'status': 'error',
                'message': 'job_sheet_id is required'
            }, status=400)
        
        try:
            job_sheet_id = int(job_sheet_id)
        except (ValueError, TypeError):
            return JsonResponse({
                'status': 'error',
                'message': 'Invalid job_sheet_id format. Must be an integer.'
            }, status=400)
        
        try:
            job_sheet = JobSheet.objects.get(id=job_sheet_id)
        except JobSheet.DoesNotExist:
            return JsonResponse({
                'status': 'error',
                'message': f'Job sheet with id {job_sheet_id} not found'
            }, status=404)
        
        internal_remarks = InternalRemark.objects.filter(
            job_sheet_id=job_sheet_id
        ).select_related('created_by').order_by('-created_at')
        
        remarks_list = []
        for remark in internal_remarks:
            remarks_list.append({
                'id': remark.id,
                'job_sheet_id': remark.job_sheet_id,
                'job_sheet_number': remark.job_sheet.job_sheet_number if hasattr(remark.job_sheet, 'job_sheet_number') else None,
                'remark': remark.remark,
                'created_by_id': remark.created_by_id,
                'created_by_name': remark.created_by.get_full_name() or remark.created_by.username if remark.created_by else None,
                'created_by_email': remark.created_by.email if remark.created_by else None,
                'created_at': remark.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'created_at_formatted': remark.created_at.strftime('%d/%m/%Y, %I:%M:%S %p'),
                'updated_at': remark.updated_at.strftime('%Y-%m-%d %H:%M:%S') if remark.updated_at else None,
            })
        
        return JsonResponse({
            'status': 'success',
            'message': 'Internal remarks retrieved successfully',
            'data': {
                'job_sheet_id': job_sheet_id,
                'job_sheet_number': job_sheet.job_sheet_number if hasattr(job_sheet, 'job_sheet_number') else None,
                'total_remarks': len(remarks_list),
                'remarks': remarks_list
            }
        })
        
    except Exception as e:
        logger.error(f"Error in get_internal_remarks_by_jobsheet: {str(e)}", exc_info=True)
        return JsonResponse({
            'status': 'error',
            'message': 'An internal server error occurred',
            'error': str(e) if settings.DEBUG else None
        }, status=500)