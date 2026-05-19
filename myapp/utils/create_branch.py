import json
import logging
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.db import IntegrityError
from django.contrib.auth.decorators import login_required
from django.conf import settings
from ..models import Branch
from django.db.models import Q


logger = logging.getLogger(__name__)


@csrf_exempt
@require_http_methods(["POST"])
@login_required
def create_branch_api(request):
    """
    API endpoint to create a new branch
    """
    try:
        data = json.loads(request.body)
        
        required_fields = ['name', 'address', 'city', 'contact_no','email']
        for field in required_fields:
            if field not in data or not str(data[field]).strip():
                return JsonResponse({
                    'status': 'error',
                    'message': f'{field.replace("_", " ").title()} is required'
                }, status=400)
        
        name = data['name'].strip()
        address = data['address'].strip()
        city = data['city'].strip()
        contact_no = data['contact_no'].strip()
        email = data['email'].strip()
        
        if Branch.objects.filter(name=name).exists():
            return JsonResponse({
                'status': 'error',
                'message': 'Branch with this name already exists'
            }, status=400)
        
        branch = Branch(
            name=name,
            address=address,
            city=city,
            contact_no=contact_no,
            email = email,
            created_by=request.user
        )
        
        def to_boolean(value, default=False):
            """Convert various types to boolean"""
            if value is None:
                return default
            
            if isinstance(value, bool):
                return value
            
            if isinstance(value, str):
                value_lower = value.lower().strip()
                if value_lower in ['false', '0', 'no', 'n', 'off']:
                    return False
                elif value_lower in ['true', '1', 'yes', 'y', 'on']:
                    return True
                return bool(value_lower)
            
            if isinstance(value, (int, float)):
                return bool(value)
            
            return default
        
        optional_string_fields = [
            'state', 'country', 'pincode', 
            'additional_contact_no'
        ]
        
        for field in optional_string_fields:
            if field in data and data[field] is not None:
                value = str(data[field]).strip()
                if value:  
                    setattr(branch, field, value)
        
        boolean_fields = [
            'services_interest', 
            'sales_interest', 
            'distribution_interest',
            'is_active'
        ]
        
        for field in boolean_fields:
            if field in data:
                branch_value = to_boolean(data[field], default=False)
                setattr(branch, field, branch_value)
            else:
                if field == 'is_active':
                    setattr(branch, field, True)
                else:
                    setattr(branch, field, False)  
        if branch.email:
            from django.core.validators import validate_email
            from django.core.exceptions import ValidationError
            try:
                validate_email(branch.email)
            except ValidationError:
                return JsonResponse({
                    'status': 'error',
                    'message': 'Invalid email format'
                }, status=400)
        
        if not contact_no.replace(' ', '').replace('-', '').replace('+', '').isdigit():
            return JsonResponse({
                'status': 'error',
                'message': 'Contact number should contain only digits and optional +, -, spaces'
            }, status=400)
        
        branch.save()
        
        response_data = {
            'status': 'success',
            'message': 'Branch created successfully',
            'branch': {
                'id': branch.id,
                'name': branch.name,
                'address': branch.address,
                'city': branch.city,
                'state': branch.state or '',
                'country': branch.country or 'India',
                'pincode': branch.pincode or '',
                'contact_no': branch.contact_no,
                'additional_contact_no': branch.additional_contact_no or '',
                'email': branch.email or '',
                'services_interest': branch.services_interest,
                'sales_interest': branch.sales_interest,
                'distribution_interest': branch.distribution_interest,
                'is_active': branch.is_active,
                'created_by': {
                    'id': request.user.id,
                    'username': request.user.username,
                    'email': request.user.email,
                },
                'created_at': branch.created_at.isoformat(),
                'updated_at': branch.updated_at.isoformat()
            }
        }
        print(response_data,'===')
        
        return JsonResponse(response_data, status=201)
        
    except json.JSONDecodeError:
        return JsonResponse({
            'status': 'error',
            'message': 'Invalid JSON data'
        }, status=400)
        
    except IntegrityError as e:
        logger.error(f"IntegrityError creating branch: {str(e)}")
        return JsonResponse({
            'status': 'error',
            'message': 'A branch with this name may already exist',
            'detail': str(e) if settings.DEBUG else None
        }, status=400)
        
    except Exception as e:
        logger.error(f"Error creating branch: {str(e)}", exc_info=True)
        
        return JsonResponse({
            'status': 'error',
            'message': 'An error occurred while creating branch',
            'detail': str(e) if settings.DEBUG else 'Internal server error'
        }, status=500)




# @login_required
# @require_http_methods(["GET"])
# def get_branches_api(request):
#     """
#     API endpoint to get branches based on user role.
#     Branch Admin -> all branches
#     Other roles -> only assigned branches
#     """
#     try:
#         user = request.user
#         profile = getattr(user, 'profile', None)
#         print(profile,'============')
#         if not profile:
#             return JsonResponse({"status": "error", "message": "User profile not found"}, status=400)
        
#         is_active = request.GET.get('is_active')
#         search = request.GET.get('search', '').strip()

#         if profile.role == 'Branch Admin':
#             print("deepak") 
#             branches = Branch.objects.all()
#         else:
#             branches = profile.assigned_branches.all()

#         if is_active is not None:
#             branches = branches.filter(is_active=is_active.lower() == 'true')
#         if search:
#             branches = branches.filter(
#                 Q(name__icontains=search) |
#                 Q(city__icontains=search) |
#                 Q(address__icontains=search) |
#                 Q(contact_no__icontains=search) |
#                 Q(email__icontains=search)
#             )

#         branches_data = []
#         for branch in branches:
#             branches_data.append({
#                 'id': branch.id,
#                 'name': branch.name,
#                 'address': branch.address,
#                 'city': branch.city,
#                 'state': branch.state or '',
#                 'country': branch.country or 'India',
#                 'pincode': branch.pincode or '',
#                 'contact_no': branch.contact_no,
#                 'additional_contact_no': branch.additional_contact_no or '',
#                 'email': branch.email or '',
#                 'services_interest': branch.services_interest,
#                 'sales_interest': branch.sales_interest,
#                 'distribution_interest': branch.distribution_interest,
#                 'is_active': branch.is_active,
#                 'created_by': {
#                     'id': branch.created_by.id if branch.created_by else None,
#                     'username': branch.created_by.username if branch.created_by else '',
#                     'email': branch.created_by.email if branch.created_by else '',
#                 } if branch.created_by else None,
#                 'created_at': branch.created_at.isoformat(),
#                 'updated_at': branch.updated_at.isoformat()
#             })

#         return JsonResponse({
#             'status': 'success',
#             'message': 'Branches retrieved successfully',
#             'branches': branches_data,
#             'count': len(branches_data),
#             'total': branches.count()
#         })

#     except Exception as e:
#         logger.error(f"Error fetching branches: {str(e)}", exc_info=True)
#         return JsonResponse({
#             'status': 'error',
#             'message': 'An error occurred while fetching branches',
#             'detail': str(e) if settings.DEBUG else 'Internal server error'
#         }, status=500)


@login_required
@require_http_methods(["GET"])
def get_branches_api(request):
    """
    API endpoint to get branches based on user role.
    Branch Admin -> all branches
    Other roles -> only assigned branches
    """
    try:
        user = request.user
        profile = getattr(user, 'profile', None)
        print(profile,'============')
        
        if not profile:
            response = JsonResponse({"status": "error", "message": "User profile not found"}, status=400)
            response['Cache-Control'] = 'no-cache, no-store, must-revalidate'
            response['Pragma'] = 'no-cache'
            response['Expires'] = '0'
            return response
        
        is_active = request.GET.get('is_active')
        search = request.GET.get('search', '').strip()

        if profile.role == 'Branch Admin':
            print("deepak") 
            branches = Branch.objects.all()
        else:
            branches = profile.assigned_branches.all()

        if is_active is not None:
            branches = branches.filter(is_active=is_active.lower() == 'true')
        if search:
            branches = branches.filter(
                Q(name__icontains=search) |
                Q(city__icontains=search) |
                Q(address__icontains=search) |
                Q(contact_no__icontains=search) |
                Q(email__icontains=search)
            )

        branches_data = []
        for branch in branches:
            branches_data.append({
                'id': branch.id,
                'name': branch.name,
                'address': branch.address,
                'city': branch.city,
                'state': branch.state or '',
                'country': branch.country or 'India',
                'pincode': branch.pincode or '',
                'contact_no': branch.contact_no,
                'additional_contact_no': branch.additional_contact_no or '',
                'email': branch.email or '',
                'services_interest': branch.services_interest,
                'sales_interest': branch.sales_interest,
                'distribution_interest': branch.distribution_interest,
                'is_active': branch.is_active,
                'created_by': {
                    'id': branch.created_by.id if branch.created_by else None,
                    'username': branch.created_by.username if branch.created_by else '',
                    'email': branch.created_by.email if branch.created_by else '',
                } if branch.created_by else None,
                'created_at': branch.created_at.isoformat(),
                'updated_at': branch.updated_at.isoformat()
            })

        response = JsonResponse({
            'status': 'success',
            'message': 'Branches retrieved successfully',
            'branches': branches_data,
            'count': len(branches_data),
            'total': branches.count()
        })
        
        response['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        response['Pragma'] = 'no-cache'
        response['Expires'] = '0'
        return response

    except Exception as e:
        logger.error(f"Error fetching branches: {str(e)}", exc_info=True)
        response = JsonResponse({
            'status': 'error',
            'message': 'An error occurred while fetching branches',
            'detail': str(e) if settings.DEBUG else 'Internal server error'
        }, status=500)
        
        response['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        response['Pragma'] = 'no-cache'
        response['Expires'] = '0'
        return response




@require_http_methods(["POST"])
@csrf_exempt
@login_required
def update_branch_details(request):
    try:
        branch_id = request.POST.get('id')
        
        if not branch_id:
            return JsonResponse({
                'status': 'error',
                'message': 'Branch ID is required'
            }, status=400)
        
        branch = Branch.objects.get(id=branch_id)

        branch.name = request.POST.get('name', branch.name)
        branch.address = request.POST.get('address', branch.address)
        branch.city = request.POST.get('city', branch.city)
        branch.contact_no = request.POST.get('contact_no', branch.contact_no)
        branch.additional_contact_no = request.POST.get('additional_contact_no', branch.additional_contact_no)
        branch.email = request.POST.get('email', branch.email)
        branch.save()
        
        return JsonResponse({
            'status': 'success',
            'message': 'Branch updated successfully',
            'branch_id': branch.id
        })
        
    except Branch.DoesNotExist:
        return JsonResponse({
            'status': 'error',
            'message': 'Branch not found'
        }, status=404)
        
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=500)