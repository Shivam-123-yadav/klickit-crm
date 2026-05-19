from django.http import JsonResponse
from django.contrib.auth.models import User
from django.utils import timezone
from ..models import *
from django.views.decorators.csrf import csrf_exempt




@csrf_exempt
def user_registration(request):
    if request.method == 'POST':
        try:
            password = request.POST.get('password')
            confirm_password = request.POST.get('confirm_password')
            email = request.POST.get('email')
            first_name = request.POST.get('first_name')
            last_name = request.POST.get('last_name')
            primary_branch_id = request.POST.get('primary_branch', None)  
            role = request.POST.get('role')
            phone = request.POST.get('phone', '')
            company_name = request.POST.get('company_name', '')
            date_of_joining = request.POST.get('date_of_joining', timezone.now().date())
            profile_image = request.FILES.get('profile_image') 
            show_only_assigned_jobsheets = request.POST.get('show_only_assigned_jobsheets', False)
            restrict_view_other_users = request.POST.get('restrict_view_other_users', False)

            if not password or not confirm_password or not email:
                return JsonResponse({'error': 'Password, confirm password, and email are required.'}, status=400)

            if password != confirm_password:
                return JsonResponse({'error': 'Passwords do not match.'}, status=400)

            if User.objects.filter(email=email).exists():
                return JsonResponse({'error': 'A user with this email already exists.'}, status=400)
            
            if User.objects.filter(username=email).exists():
                return JsonResponse({'error': 'A user with this email already exists.'}, status=400)

            user = User.objects.create_user(
                username=email, 
                password=password, 
                email=email,
                first_name=first_name,
                last_name=last_name
            )

            primary_branch = None
            if primary_branch_id:
                try:
                    primary_branch = Branch.objects.get(id=primary_branch_id)
                except Branch.DoesNotExist:
                    return JsonResponse({'error': 'Primary branch not found'}, status=400)

            user_profile = UserProfile.objects.create(
                user=user,
                primary_branch=primary_branch,
                role=role,
                phone=phone,
                company_name=company_name,
                date_of_joining=date_of_joining,
                profile_image=profile_image, 
                show_only_assigned_jobsheets=show_only_assigned_jobsheets,
                restrict_view_other_users=restrict_view_other_users,
                created_by=request.user if request.user.is_authenticated else None
            )

            return JsonResponse({
                'message': 'User registered successfully',
                'user': {
                    'id': user.id,
                    'email': user.email,
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'role': user_profile.role,
                    'primary_branch': user_profile.primary_branch.name if user_profile.primary_branch else "No Branch"
                }
            })

        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)

    return JsonResponse({'error': 'Invalid HTTP method'}, status=405)