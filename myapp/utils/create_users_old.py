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





# @login_required
# @require_GET
# def fetch_all_users(request):
#     """API endpoint to fetch all user details along with profile and branches"""

#     users = (
#         User.objects
#         .select_related("profile__primary_branch")
#         .prefetch_related(
#             Prefetch(
#                 "profile__assigned_branches",
#                 queryset=Branch.objects.only("id", "name")
#             )
#         )
#     )
    
#     users_data = []
#     for user in users:
#         profile = getattr(user, "profile", None)

#         users_data.append({
#             "id": user.id,
#             "username": user.username,
#             "email": user.email,
#             "is_active": user.is_active,
#             "full_name": user.get_full_name(),
#             "last_login": (
#                 user.last_login.isoformat()
#                 if user.last_login
#                 else None
#             ),
#             "profile_active": profile.is_active if profile else None,
#             "role": profile.role if profile else "",
#             "phone": profile.phone if profile else "",
#             "date_of_joining": (
#                 profile.date_of_joining.isoformat()
#                 if profile and profile.date_of_joining
#                 else None
#             ),
#             "primary_branch": (
#                 {
#                     "id": profile.primary_branch.id,
#                     "name": profile.primary_branch.name,
#                 }
#                 if profile and profile.primary_branch
#                 else None
#             ),
#             "assigned_branches": (
#                 [
#                     {"id": b.id, "name": b.name}
#                     for b in profile.assigned_branches.all()
#                 ]
#                 if profile
#                 else []
#             ),
#         })

#     return JsonResponse({"success": True, "users": users_data}, status=200)


# @login_required
# @require_GET
# def fetch_all_users(request):
#     """API endpoint to fetch all user details along with profile and branches"""

#     users = (
#         User.objects
#         .select_related("profile__primary_branch")
#         .prefetch_related(
#             Prefetch(
#                 "profile__assigned_branches",
#                 queryset=Branch.objects.only("id", "name")
#             )
#         )
#     )
    
#     users_data = []
#     for user in users:
#         profile = getattr(user, "profile", None)

#         users_data.append({
#             "id": user.id,
#             "username": user.username,
#             "email": user.email,
#             "is_active": user.is_active,
#             "full_name": user.get_full_name(),
#             "last_login": (
#                 user.last_login.isoformat()
#                 if user.last_login
#                 else None
#             ),
#             "profile_active": profile.is_active if profile else None,
#             "role": profile.role if profile else "",
#             "phone": profile.phone if profile else "",
#             "date_of_joining": (
#                 profile.date_of_joining.isoformat()
#                 if profile and profile.date_of_joining
#                 else None
#             ),
#             "primary_branch": (
#                 {
#                     "id": profile.primary_branch.id,
#                     "name": profile.primary_branch.name,
#                 }
#                 if profile and profile.primary_branch
#                 else None
#             ),
#             "assigned_branches": (
#                 [
#                     {"id": b.id, "name": b.name}
#                     for b in profile.assigned_branches.all()
#                 ]
#                 if profile
#                 else []
#             ),
#             "show_only_assigned_jobsheets": (
#                 profile.show_only_assigned_jobsheets
#                 if profile
#                 else False
#             ),
#             "restrict_view_other_users": (
#                 profile.restrict_view_other_users
#                 if profile
#                 else False
#             ),
#         })

#     return JsonResponse({"success": True, "users": users_data}, status=200)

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

# @login_required
# @require_GET
# def fetch_single_user(request, user_id):
#     """API endpoint to fetch single user details for editing"""
#     try:
#         user = (
#             User.objects
#             .select_related("profile__primary_branch")
#             .prefetch_related(
#                 Prefetch(
#                     "profile__assigned_branches",
#                     queryset=Branch.objects.only("id", "name")
#                 )
#             )
#             .get(id=user_id)
#         )
        
#         profile = getattr(user, "profile", None)

#         user_data = {
#             "id": user.id,
#             "username": user.username,
#             "email": user.email,
#             "is_active": user.is_active,
#             "first_name": user.first_name,
#             "last_name": user.last_name,
#             "full_name": user.get_full_name(),
#             "last_login": (
#                 user.last_login.isoformat()
#                 if user.last_login
#                 else None
#             ),
#             "profile_active": profile.is_active if profile else None,
#             "role": profile.role if profile else "",
#             "phone": profile.phone if profile else "",
#             "date_of_joining": (
#                 profile.date_of_joining.isoformat()
#                 if profile and profile.date_of_joining
#                 else None
#             ),
#             "primary_branch": (
#                 {
#                     "id": profile.primary_branch.id,
#                     "name": profile.primary_branch.name,
#                 }
#                 if profile and profile.primary_branch
#                 else None
#             ),
#             "assigned_branches": (
#                 [
#                     {"id": b.id, "name": b.name}
#                     for b in profile.assigned_branches.all()
#                 ]
#                 if profile
#                 else []
#             ),
#             "show_only_assigned_jobsheets": (
#                 profile.show_only_assigned_jobsheets
#                 if profile
#                 else False
#             ),
#             "restrict_view_other_users": (
#                 profile.restrict_view_other_users
#                 if profile
#                 else False
#             ),
#         }

#         return JsonResponse({"success": True, "user": user_data}, status=200)
        
#     except User.DoesNotExist:
#         return JsonResponse(
#             {"success": False, "message": "User not found"},
#             status=404,
#         )
#     except Exception as e:
#         return JsonResponse(
#             {"success": False, "message": f"Error: {str(e)}"},
#             status=500,
#         )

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
        all_branches = assigned_branches
        if primary_branch and primary_branch not in assigned_branches:
            all_branches.append(primary_branch)
        all_branches_with_primary_flag = []
        assigned_branch_ids = {b["id"] for b in assigned_branches}
        if primary_branch:
            all_branches_with_primary_flag.append({
                **primary_branch,
                "is_primary": True
            })
        for branch in assigned_branches:
            if branch["id"] != (primary_branch["id"] if primary_branch else None):
                all_branches_with_primary_flag.append({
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
            "all_branches": all_branches,
            "branches_with_primary_flag": all_branches_with_primary_flag, 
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