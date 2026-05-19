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
def create_internal_remark(request):
    """
    API endpoint to create a new internal remark
    """
    try:
        data = json.loads(request.body)
        
        job_sheet_id = data.get('job_sheet_id')
        job_sheet = get_object_or_404(JobSheet, id=job_sheet_id)
        remark = InternalRemark.objects.create(
            job_sheet=job_sheet,
            remark=data.get('remark'),
            created_by=request.user
        )
        
        response_data = {
            'success': True,
            'message': 'Remark created successfully',
            'remark': {
                'id': remark.id,
                'remark': remark.remark,
                'created_by': {
                    'id': remark.created_by.id,
                    'username': remark.created_by.username,
                    'full_name': f"{remark.created_by.first_name} {remark.created_by.last_name}".strip()
                },
                'created_at': remark.created_at.strftime('%Y-%m-%d %H:%M'),
                'created_at_timestamp': remark.created_at.timestamp(),
                'job_sheet_id': remark.job_sheet.id
            }
        }
        return JsonResponse(response_data, status=201)
        
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'message': 'Invalid JSON data'
        }, status=400)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)

        

@login_required
@csrf_exempt
@require_http_methods(["GET"])
def get_internal_remarks(request, job_sheet_id):
    """
    API endpoint to get all internal remarks using job_sheet_id as URL parameter
    URL: /api/job-sheet/123/remarks/
    """
    try:
        job_sheet = get_object_or_404(JobSheet, id=job_sheet_id)
        
        remarks = InternalRemark.objects.filter(job_sheet=job_sheet).order_by('-created_at')
        
        remarks_data = []
        for remark in remarks:
            remarks_data.append({
                'id': remark.id,
                'remark': remark.remark,
                'created_by': {
                    'id': remark.created_by.id,
                    'username': remark.created_by.username,
                    'full_name': f"{remark.created_by.first_name} {remark.created_by.last_name}".strip()
                },
                'created_at': remark.created_at.strftime('%Y-%m-%d %H:%M'),
                'created_at_timestamp': remark.created_at.timestamp(),
                'job_sheet_id': remark.job_sheet.id
            })
        
        response_data = {
            'success': True,
            'job_sheet_id': job_sheet_id,
            'count': len(remarks_data),
            'remarks': remarks_data
        }
        return JsonResponse(response_data, status=200)
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=500)