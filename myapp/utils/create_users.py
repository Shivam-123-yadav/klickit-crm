from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.core.exceptions import ValidationError
from django.db import transaction
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password  
import json
from datetime import datetime  
from ..models import Branch, UserProfile  
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_GET
from django.db.models import Prefetch
from django.views.decorators.http import require_http_methods, require_GET
from django.utils.dateparse import parse_date

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from django.db.models import Q  



@csrf_exempt
@require_POST
def create_user_api(request):
    """API endpoint to create user with branch assignments"""
    try:
        data = json.loads(request.body.decode("utf-8"))
        for field in ["email", "password"]:
            if not data.get(field):
                return JsonResponse(
                    {"success": False, "message": f"Missing required field: {field}"},
                    status=400,
                )

        base_username = data["email"].split("@")[0]
        username = base_username
        counter = 1
        while User.objects.filter(username=username).exists():
            username = f"{base_username}_{counter}"
            counter += 1

        if User.objects.filter(email=data["email"]).exists():
            return JsonResponse(
                {"success": False, "message": "Email already exists"},
                status=400,
            )

        try:
            validate_password(data["password"])
        except ValidationError as e:
            return JsonResponse(
                {"success": False, "message": ", ".join(e.messages)},
                status=400,
            )


        date_of_joining = None
        if data.get("date_of_joining"):
            try:
                date_of_joining = datetime.strptime(
                    data["date_of_joining"], "%Y-%m-%d"
                ).date()
            except ValueError:
                return JsonResponse(
                    {
                        "success": False,
                        "message": "Invalid date format for date_of_joining. Use YYYY-MM-DD",
                    },
                    status=400,
                )

        primary_branch_id = data.get("primary_branch_id")
        assigned_branch_ids = data.get("assigned_branch_ids", [])

        if isinstance(assigned_branch_ids, str):
            try:
                assigned_branch_ids = json.loads(assigned_branch_ids)
            except json.JSONDecodeError:
                assigned_branch_ids = []
        with transaction.atomic():

            user = User.objects.create_user(
                username=username,
                email=data["email"],
                password=data["password"],
                first_name=data.get("first_name", ""),
                last_name=data.get("last_name", ""),
                is_active=data.get("is_active", False),
            )

            primary_branch = None
            if primary_branch_id:
                try:
                    primary_branch = Branch.objects.get(
                        id=int(primary_branch_id), is_active=True
                    )
                except (Branch.DoesNotExist, ValueError):
                    return JsonResponse(
                        {
                            "success": False,
                            "message": "Primary branch not found or inactive",
                        },
                        status=400,
                    )

            assigned_branches = []
            if assigned_branch_ids:
                try:
                    branch_ids = list(set(map(int, assigned_branch_ids)))
                    assigned_branches = list(
                        Branch.objects.filter(id__in=branch_ids, is_active=True)
                    )

                    if len(assigned_branches) != len(branch_ids):
                        found_ids = [b.id for b in assigned_branches]
                        missing_ids = [
                            bid for bid in branch_ids if bid not in found_ids
                        ]
                        return JsonResponse(
                            {
                                "success": False,
                                "message": f"Some branches not found or inactive: {missing_ids}",
                            },
                            status=400,
                        )
                except (ValueError, TypeError) as e:
                    return JsonResponse(
                        {
                            "success": False,
                            "message": f"Invalid branch IDs: {str(e)}",
                        },
                        status=400,
                    )

            if primary_branch and primary_branch not in assigned_branches:
                assigned_branches.append(primary_branch)
            elif not primary_branch and assigned_branches:
                primary_branch = assigned_branches[0]

            profile_data = {
                "user": user,
                "primary_branch": primary_branch,
                "role": data.get("role", ""),
                "phone": data.get("phone", ""),
                "show_only_assigned_jobsheets": data.get(
                    "show_only_assigned_jobsheets", False
                ),
                "restrict_view_other_users": data.get(
                    "restrict_view_other_users", False
                ),
                "created_by": request.user
                if request.user.is_authenticated
                else None,
                "is_active": data.get("is_active", False),
            }

            if date_of_joining:
                profile_data["date_of_joining"] = date_of_joining

            user_profile = UserProfile.objects.create(**profile_data)

            if assigned_branches:
                user_profile.assigned_branches.set(assigned_branches)


        return JsonResponse(
            {
                "success": True,
                "message": "User created successfully.",
                "user": {
                    "id": user.id,
                    "username": user.username,
                    "email": user.email,
                    "is_active": user.is_active,
                    "profile_active": user_profile.is_active,
                    "full_name": user.get_full_name(),
                    "primary_branch": {
                        "id": primary_branch.id,
                        "name": primary_branch.name,
                    }
                    if primary_branch
                    else None,
                    "assigned_branches": [
                        {"id": b.id, "name": b.name} for b in assigned_branches
                    ],
                    "role": user_profile.role,
                    "phone": user_profile.phone,
                    "date_of_joining": str(user_profile.date_of_joining),
                },
            },
            status=201,
        )

    except json.JSONDecodeError:
        return JsonResponse(
            {"success": False, "message": "Invalid JSON data"}, status=400
        )
    except Exception as e:
        return JsonResponse(
            {"success": False, "message": f"Error: {str(e)}"}, status=500
        )







@login_required
@require_GET
def fetch_all_users(request):
    """API endpoint to fetch all user details along with profile and branches"""

    users = (
        User.objects
        .select_related("profile__primary_branch")
        .prefetch_related(
            Prefetch(
                "profile__assigned_branches",
                queryset=Branch.objects.only("id", "name")
            )
        )
    )
    
    users_data = []
    for user in users:
        profile = getattr(user, "profile", None)

        users_data.append({
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "is_active": user.is_active,
            "full_name": user.get_full_name(),
            "last_login": (
                user.last_login.isoformat()
                if user.last_login
                else None
            ),
            "profile_active": profile.is_active if profile else None,
            "role": profile.role if profile else "",
            "phone": profile.phone if profile else "",
            "date_of_joining": (
                profile.date_of_joining.isoformat()
                if profile and profile.date_of_joining
                else None
            ),
            "primary_branch": (
                {
                    "id": profile.primary_branch.id,
                    "name": profile.primary_branch.name,
                }
                if profile and profile.primary_branch
                else None
            ),
            "assigned_branches": (
                [
                    {"id": b.id, "name": b.name}
                    for b in profile.assigned_branches.all()
                ]
                if profile
                else []
            ),
            "show_only_assigned_jobsheets": (
                profile.show_only_assigned_jobsheets
                if profile
                else False
            ),
            "restrict_view_other_users": (
                profile.restrict_view_other_users
                if profile
                else False
            ),
        })
    
    all_branches = Branch.objects.all().order_by("name")
    
    branches_list = []
    for branch in all_branches:
        branch_data = {
            "id": branch.id,
            "name": branch.name,
            "code": getattr(branch, 'code', ''),
            "is_active": getattr(branch, 'is_active', True),
            "address": getattr(branch, 'address', ''),
            "phone": getattr(branch, 'phone', ''),
            "email": getattr(branch, 'email', ''),
            "created_at": (
                branch.created_at.isoformat()
                if hasattr(branch, 'created_at') and branch.created_at
                else None
            ),
        }
        branches_list.append(branch_data)

    return JsonResponse({
        "success": True, 
        "users": users_data,
        "all_branches": branches_list,
        "total_branches": len(branches_list)
    }, status=200)



# populate single for update user details



@login_required
@require_GET
def fetch_single_user(request, user_id):
    """API endpoint to fetch single user details for editing"""
    try:
        user = (
            User.objects
            .select_related("profile__primary_branch")
            .prefetch_related(
                Prefetch(
                    "profile__assigned_branches",
                    queryset=Branch.objects.only("id", "name")
                )
            )
            .get(id=user_id)
        )
        
        profile = getattr(user, "profile", None)
        
        assigned_branches = []
        if profile:
            assigned_branches = [
                {"id": b.id, "name": b.name}
                for b in profile.assigned_branches.all()
            ]
        
        primary_branch = None
        if profile and profile.primary_branch:
            primary_branch = {
                "id": profile.primary_branch.id,
                "name": profile.primary_branch.name,
            }
        
        branches_with_primary_flag = []
        
        if primary_branch:
            branches_with_primary_flag.append({
                **primary_branch,
                "is_primary": True
            })
        
        for branch in assigned_branches:
            if primary_branch and branch["id"] == primary_branch["id"]:
                continue
            branches_with_primary_flag.append({
                **branch,
                "is_primary": False
            })
        
        user_data = {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "is_active": user.is_active,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "full_name": user.get_full_name(),
            "last_login": (
                user.last_login.isoformat()
                if user.last_login
                else None
            ),
            "profile_active": profile.is_active if profile else None,
            "role": profile.role if profile else "",
            "phone": profile.phone if profile else "",
            "date_of_joining": (
                profile.date_of_joining.isoformat()
                if profile and profile.date_of_joining
                else None
            ),
            "primary_branch": primary_branch,
            "assigned_branches": assigned_branches,
            "branches": branches_with_primary_flag, 
            "show_only_assigned_jobsheets": (
                profile.show_only_assigned_jobsheets
                if profile
                else False
            ),
            "restrict_view_other_users": (
                profile.restrict_view_other_users
                if profile
                else False
            ),
        }
        
        return JsonResponse({"success": True, "user": user_data}, status=200)
    
    except User.DoesNotExist:
        return JsonResponse(
            {"success": False, "message": "User not found"},
            status=404,
        )
    except Exception as e:
        return JsonResponse(
            {"success": False, "message": f"Error: {str(e)}"},
            status=500,
        )

# update user details


@csrf_exempt
@login_required
@require_http_methods(["PUT", "PATCH"])
def update_single_user(request, user_id):
    """API endpoint to update single user details (simplified for form fields)"""
    try:
        user = User.objects.get(id=user_id)
        profile = getattr(user, "profile", None)
        
        if not profile:
            return JsonResponse(
                {"success": False, "message": "User profile not found"},
                status=404,
            )

        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse(
                {"success": False, "message": "Invalid JSON data"},
                status=400,
            )
        
        changes = {}
        
        if 'first_name' in data and data['first_name'] != user.first_name:
            user.first_name = data['first_name']
            changes['first_name'] = data['first_name']
        
        if 'last_name' in data and data['last_name'] != user.last_name:
            user.last_name = data['last_name']
            changes['last_name'] = data['last_name']
        
        if 'email' in data and data['email'] != user.email:
            if User.objects.filter(email=data['email']).exclude(id=user.id).exists():
                return JsonResponse(
                    {"success": False, "message": "Email already exists"},
                    status=400,
                )
            user.email = data['email']
            changes['email'] = data['email']
        
        if changes:
            user.save()
        
        profile_changes = {}
        
        if 'phone' in data and data['phone'] != profile.phone:
            profile.phone = data['phone']
            profile_changes['phone'] = data['phone']
        
        if 'role' in data and data['role'] != profile.role:
            profile.role = data['role']
            profile_changes['role'] = data['role']
        
        if 'branches' in data:
            try:
                assigned_branch_ids = [branch.get('id') for branch in data['branches'] if branch.get('id')]
                assigned_branches = Branch.objects.filter(id__in=assigned_branch_ids)
                profile.assigned_branches.set(assigned_branches)
                profile_changes['assigned_branches'] = assigned_branch_ids
            except (KeyError, ValueError) as e:
                return JsonResponse(
                    {"success": False, "message": f"Invalid branches data: {str(e)}"},
                    status=400,
                )
        
        if 'primary_branch' in data and data['primary_branch']:
            try:
                primary_branch_id = data['primary_branch'].get('id')
                if primary_branch_id:
                    primary_branch = Branch.objects.get(id=primary_branch_id)
                    if primary_branch != profile.primary_branch:
                        profile.primary_branch = primary_branch
                        profile_changes['primary_branch'] = primary_branch_id
            except Branch.DoesNotExist:
                return JsonResponse(
                    {"success": False, "message": "Primary branch not found"},
                    status=404,
                )
        
        if 'show_only_assigned_jobsheets' in data:
            profile.show_only_assigned_jobsheets = data['show_only_assigned_jobsheets']
            profile_changes['show_only_assigned_jobsheets'] = data['show_only_assigned_jobsheets']
        
        if 'restrict_view_other_users' in data:
            profile.restrict_view_other_users = data['restrict_view_other_users']
            profile_changes['restrict_view_other_users'] = data['restrict_view_other_users']
        
        if 'password' in data and data['password']:
            password = data['password']
            confirm_password = data.get('confirm_password')
            
            if not confirm_password:
                return JsonResponse(
                    {"success": False, "message": "Confirm password is required"},
                    status=400,
                )
            
            if password != confirm_password:
                return JsonResponse(
                    {"success": False, "message": "Passwords do not match"},
                    status=400,
                )
            
            try:
                validate_password(password, user)
            except ValidationError as e:
                return JsonResponse(
                    {"success": False, "message": "; ".join(e.messages)},
                    status=400,
                )
            
            user.set_password(password)
            user.save()
            changes['password'] = 'updated'  
        
        if profile_changes:
            profile.save()
        
        response_data = {
            "success": True,
            "message": "User updated successfully",
            "changes": {
                **changes,
                **profile_changes
            },
            "user": {
                "id": user.id,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "email": user.email,
                "full_name": user.get_full_name(),
                "phone": profile.phone,
                "role": profile.role,
                "show_only_assigned_jobsheets": profile.show_only_assigned_jobsheets,
                "restrict_view_other_users": profile.restrict_view_other_users,
            }
        }
        
        return JsonResponse(response_data, status=200)
    
    except User.DoesNotExist:
        return JsonResponse(
            {"success": False, "message": "User not found"},
            status=404,
        )
    except Exception as e:
        return JsonResponse(
            {"success": False, "message": f"Error: {str(e)}"},
            status=500,
        )


# fetch all users under branch



# class BranchUsersAPIView(APIView):
#     """API to get all users assigned to a specific branch"""
#     permission_classes = [permissions.IsAuthenticated]

#     def get(self, request):
#         branch_id = request.query_params.get('branch_id')
        
#         if not branch_id:
#             return Response(
#                 {'error': 'branch_id parameter is required'},
#                 status=status.HTTP_400_BAD_REQUEST
#             ) 
#         try:
#             branch_id_int = int(branch_id)   
#             branch = Branch.objects.get(id=branch_id_int)
            
#             user_profiles = UserProfile.objects.filter(
#                 assigned_branches__id=branch_id_int
#             ).distinct()
            
#             users = User.objects.filter(
#                 id__in=user_profiles.values_list('user_id', flat=True)
#             ).select_related('profile') 
            
#             users_data = []
#             for user in users:
#                 users_data.append({
#                     'id': user.id,
#                     'username': user.username,
#                     'email': user.email,
#                     'first_name': user.first_name,
#                     'last_name': user.last_name,
#                     'full_name': user.get_full_name(),
#                     'role': user.profile.role if hasattr(user, 'profile') else '',
#                     'phone': user.profile.phone if hasattr(user, 'profile') else '',
#                     'is_active': user.is_active,
#                     'profile_active': user.profile.is_active if hasattr(user, 'profile') else True,
#                     'is_primary_branch': user.profile.primary_branch_id == branch_id_int if hasattr(user, 'profile') else False
#                 })
            
#             return Response({
#                 'branch': {
#                     'id': branch.id,
#                     'name': branch.name,
#                     'city': branch.city
#                 },
#                 'users': users_data,  
#                 'total_users': len(users_data)
#             })
            
#         except Branch.DoesNotExist:
#             return Response(
#                 {'error': 'Branch not found'},
#                 status=status.HTTP_404_NOT_FOUND
#             )
#         except ValueError:
#             return Response(
#                 {'error': 'Invalid branch_id'},
#                 status=status.HTTP_400_BAD_REQUEST
#             )
#         except Exception as e:
#             import traceback
#             error_details = traceback.format_exc()
#             print(f"Error in BranchUsersAPIView: {str(e)}\n{error_details}")
            
#             return Response(
#                 {'error': str(e)},
#                 status=status.HTTP_500_INTERNAL_SERVER_ERROR
#             )



class BranchUsersAPIView(APIView):
    """API to get all users assigned to a specific branch including Branch Admin role users"""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        branch_id = request.query_params.get('branch_id')
        
        if not branch_id:
            return Response(
                {'error': 'branch_id parameter is required'},
                status=status.HTTP_400_BAD_REQUEST
            ) 
        try:
            branch_id_int = int(branch_id)   
            branch = Branch.objects.get(id=branch_id_int)
            
            user_profiles = UserProfile.objects.filter(
                Q(assigned_branches__id=branch_id_int) |
                Q(role='Branch Admin', is_active=True)
            ).distinct()
            
            users = User.objects.filter(
                id__in=user_profiles.values_list('user_id', flat=True)
            ).select_related('profile') 
            
            users_data = []
            for user in users:
                users_data.append({
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'full_name': user.get_full_name(),
                    'role': user.profile.role if hasattr(user, 'profile') else '',
                    'phone': user.profile.phone if hasattr(user, 'profile') else '',
                    'is_active': user.is_active,
                    'profile_active': user.profile.is_active if hasattr(user, 'profile') else True,
                    'is_primary_branch': user.profile.primary_branch_id == branch_id_int if hasattr(user, 'profile') else False,
                    'is_branch_admin': user.profile.role == 'Branch Admin' if hasattr(user, 'profile') else False
                })
            
            return Response({
                'branch': {
                    'id': branch.id,
                    'name': branch.name,
                    'city': branch.city
                },
                'users': users_data,  
                'total_users': len(users_data),
                'branch_admins_count': len([u for u in users_data if u.get('role') == 'Branch Admin'])
            })
            
        except Branch.DoesNotExist:
            return Response(
                {'error': 'Branch not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except ValueError:
            return Response(
                {'error': 'Invalid branch_id'},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            print(f"Error in BranchUsersAPIView: {str(e)}\n{error_details}")
            
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )