from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.shortcuts import get_object_or_404
from ..models import UserProfile
from django.views.decorators.csrf import csrf_exempt 

@csrf_exempt
@require_POST
def toggle_user_status(request, user_id):
    try:
        user_profile = get_object_or_404(UserProfile, user_id=user_id)
        user_profile.is_active = not user_profile.is_active
        user_profile.save()
        
        return JsonResponse({
            'success': True,
            'is_active': user_profile.is_active,
            'user_id': user_id
        })
    except:
        return JsonResponse({'success': False}, status=400)