from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.views import View
from ..models import *
import json
from django.contrib.auth.decorators import login_required

@login_required
def populate_branch_customer_details(request, branch_id):
    """
    API endpoint to get branch details
    (Currently returns only branch details, can be extended later)
    """
    try:
        branch = get_object_or_404(Branch, id=branch_id)
        print(branch,'deepaksahani==================================================')
        
        response_data = {
            'success': True,
            'branch': {
                'id': branch.id,
                'name': branch.name,
                'email': branch.email,
                'is_active': branch.is_active,
            },
            'message': 'Branch details retrieved successfully',
            'note': 'Customer and other details can be added later'
        }

        print(response_data,'===============================sssssssssssssssssssssssssssssssss')
        
        return JsonResponse(response_data, safe=False)
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)
    