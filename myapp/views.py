from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from .models import *
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import render, get_object_or_404, redirect

from django.contrib import messages
from django.utils import timezone
import json
from django.http import JsonResponse
import traceback
from datetime import datetime
from decimal import Decimal
from django.shortcuts import render, get_object_or_404
from django.contrib import messages
from django.core.exceptions import ValidationError
from uuid import UUID

from django.core.paginator import Paginator, EmptyPage
from django.db.models import Prefetch
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from .models import Branch, JobSheet, JobSheetHistory, Quotation
from .serializers import JobSheetSerializer



def base(request):
    return render(request, 'base.html')


def jobsheet(request):
    return render(request, 'jobsheet.html')


def login_credentials(request):
    return render(request,'login.html')



def forget_password(request):
    return render(request,'forget-password.html')


def registrations_page(request):
    return render(request,'signup.html')

def jobsheet_printbutton_mail_step3(request):
    return render(request,'jobsheet-printbutton-mail-step3.html')


@login_required
def branches(request):
    all_branches = Branch.objects.all()
    context = {
        'branch': all_branches,  
    }
    return render(request, 'branch.html', context)



@login_required
def usersdetails(request):
    return render(request,'user.html')



def service_base(request):
    return render(request, 'service_base.html', {
        'jobsheet_exists': JobSheet.objects.exists()
    })


@login_required
def jobsheetsection(request):
    return render(request,'jobsheetpage.html')

@login_required
def jobsheetconfirm(request):
    return render(request,'jobsheetpage-save.html')


def create_jobsheet_main(request):
    return render(request,'jobsheet-search.html')


# def jobsheet_save_confirm(request):
#     return render(request,'jobsheet-save-confirm.html')



def jobsheet_save_confirm(request):
    """
    View to show job sheet save confirmation and check if quotation exists
    """
    job_sheet_id = request.GET.get('job_sheet_id')
    
    if not job_sheet_id:
        context = {
            'error': 'No job sheet ID provided',
            'page_title': 'Error',
            'show_quotation_section': False,
        }
        return render(request, 'jobsheet-save-confirm.html', context)
    
    try:
        job_sheet = JobSheet.objects.get(id=job_sheet_id)
        
        try:
            quotation = Quotation.objects.get(jobsheet=job_sheet)
            quotation_exists = True
        except Quotation.DoesNotExist:
            quotation = None
            quotation_exists = False
        
        context = {
            'job_sheet': job_sheet,
            'quotation_exists': quotation_exists,
            'quotation': quotation,
            'page_title': 'Job Sheet Save Confirmation',
            'show_quotation_section': True,
            'branch_id': request.GET.get('branch_id'),  
        }
        
        return render(request, 'jobsheet-save-confirm.html', context)
        
    except JobSheet.DoesNotExist:
        context = {
            'error': f'Job sheet with ID {job_sheet_id} not found',
            'page_title': 'Error',
            'show_quotation_section': False,
        }
        return render(request, 'jobsheet-save-confirm.html', context)


# open stage






# def open_jobsheet(request):
#     job_sheet_id = request.GET.get('job_sheet_id')
#     context = {
#         'job_sheet_id': job_sheet_id,
#         'initial_checks': [],
#         'has_initial_check': False,
#         'show_service_section': False  
#     }
    
#     if job_sheet_id:
#         latest_check = InitialCheckInformation.objects.filter(
#             job_sheet_id=job_sheet_id
#         ).order_by('-created_at').first()  
        
#         if latest_check:
#             context['initial_checks'] = [latest_check]
#             context['has_initial_check'] = True
#             context['show_service_section'] = (latest_check.move_to == 'service')
#     else:
#         context['initial_checks'] = InitialCheckInformation.objects.all()
#         context['has_initial_check'] = context['initial_checks'].exists()
    
#     return render(request, 'open-jobsheet.html', context)


def open_jobsheet(request):
    job_sheet_id = request.GET.get('job_sheet_id')
    context = {
        'job_sheet_id': job_sheet_id,
        'initial_checks': [],
        'has_initial_check': False,
        'show_service_section': False,
        'show_move_to_section': True,
        'is_return_without_repair': False,
        'quotation_exists': False,
        'quotation_status': None,
        'quotation_is_active': False,
        'can_edit': True,  # Add permission logic as needed
    }
    
    if job_sheet_id:
        quotation = Quotation.objects.filter(jobsheet_id=job_sheet_id).first()
        
        if quotation:
            context['quotation_exists'] = True
            context['quotation_status'] = quotation.status
            context['quotation_is_active'] = quotation.is_active == 1  
        
        latest_check = InitialCheckInformation.objects.filter(
            job_sheet_id=job_sheet_id
        ).order_by('-created_at').first()  
        
        if latest_check:
            context['initial_checks'] = [latest_check]
            context['has_initial_check'] = True
            
            context['show_service_section'] = (latest_check.move_to == 'service')
            context['is_return_without_repair'] = (latest_check.move_to == 'return_without_repair')
            
            if latest_check.move_to == 'return_without_repair':
                context['show_move_to_section'] = False
    else:
        context['initial_checks'] = InitialCheckInformation.objects.all()
        context['has_initial_check'] = context['initial_checks'].exists()
    
    return render(request, 'open-jobsheet.html', context)




# create quotations

def create_quotation(request):
    return render(request,'create-quotation.html')



def open_jobsheet_update(request):
    return render(request,'open-jobsheet-update.html')

def close_jobsheet_update(request):
    return render(request,'close-jobsheet-update.html')




def create_quotation_submit(request):
    return render(request,'create-quotation-submit.html')


# def create_quotation_confirm(request):
#     return render(request,'create-quotation-confirm.html')


def create_quotation_confirm(request):
    quotation_id = request.GET.get('quotation_id')
    if not quotation_id:
        return redirect('/')
    try:
        quotation = Quotation.objects.get(id=quotation_id)
        context = {
            'quotation_status': quotation.status,
        }
        return render(request, 'create-quotation-confirm.html', context)
    except Quotation.DoesNotExist:
        return redirect('/')
    except Exception as e:
        print(f"Error: {str(e)}")
        return redirect('/')


def service_report(request):
    job_sheet_id = request.GET.get('job_sheet_id')
    job_sheet = get_object_or_404(JobSheet, id=job_sheet_id)
    spare_parts_exists = ServiceSparePart.objects.filter(
        service_info__job_sheet=job_sheet
    ).exists()
    context = {
        'job_sheet': job_sheet,
        'spare_parts_exists': spare_parts_exists,
    }
    return render(request, 'service-report.html', context)
    

# billing 

def open_jobsheet_billing(request):
    return render(request,'open-jobsheet-billing.html')


# def close_jobsheet_confirm_bill(request):
#     return render(request,'close-jobsheet-confirm-bill.html')


def close_jobsheet_confirm_bill(request):
    jobsheet_id = request.GET.get('job_sheet_id')  
    billing_info = BillingInformation.objects.filter(jobsheet_id=jobsheet_id)
    billing_data = []
    for bill in billing_info:
        billing_data.append({
            'id': bill.id,
            'service_type': bill.service_type,
            'total_sub_total': bill.total_sub_total,
            'total_tax_amount': bill.total_tax_amount,
            'grand_total': bill.grand_total,
            'advance_paid': bill.advance_paid,
            'total_payable': bill.total_payable,
            'balance_amount': bill.balance_amount,
            'move_to': bill.move_to,
            'delivery_status': bill.delivery_status,
            'gstin': bill.gstin,
            'internal_remarks': bill.internal_remarks,
            'customer_remark': bill.customer_remark,
            'dont_send_alerts': bill.dont_send_alerts,
            'payment_method': bill.payment_method,
            'created_at': bill.created_at,
            'updated_at': bill.updated_at,
            'jobsheet_id': bill.jobsheet_id,
        })
    context = {
        'billing_info': billing_data, 
        'jobsheet_id': jobsheet_id,
    }

    return render(request, 'close-jobsheet-confirm-bill.html', context)


# delivered next

def delivered_next(request):
    return render(request,'delivered-next.html')



@csrf_exempt
def edit_jobsheet(request):
    """
    View to render and update edit job sheet template with complete job sheet data
    """
    branch_id = request.GET.get('branch_id')
    job_sheet_id = request.GET.get('job_sheet_id')
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.META.get('HTTP_X_REQUESTED_WITH') == 'XMLHttpRequest'
    
    if not job_sheet_id:
        if is_ajax:
            return JsonResponse({'error': 'Job sheet ID is required'}, status=400)
        messages.error(request, 'Job sheet ID is required')
        return redirect('dashboard')
    
    try:
        job_sheet_id = int(job_sheet_id)
    except ValueError:
        if is_ajax:
            return JsonResponse({'error': 'Invalid ID format'}, status=400)
        messages.error(request, 'Invalid job sheet ID format')
        return redirect('dashboard')
    
    if branch_id:
        try:
            branch_id = int(branch_id)
            job_sheet = get_object_or_404(JobSheet, id=job_sheet_id, branch_id=branch_id)
        except ValueError:
            if is_ajax:
                return JsonResponse({'error': 'Invalid branch ID format'}, status=400)
            messages.error(request, 'Invalid branch ID format')
            return redirect('dashboard')
    else:
        job_sheet = get_object_or_404(JobSheet, id=job_sheet_id)
    
    if request.method == 'POST':
        try:
            current_status = job_sheet.current_status
            suffix = '_pending' if current_status in ['PENDING', 'RWR', 'PARTS-PENDING'] else ''
            
            customer = job_sheet.customer
            customer.surname = (
                request.POST.get(f'customer_title{suffix}') or 
                request.POST.get('customer_title') or 
                request.POST.get('customer_title_open') or 
                request.POST.get('customer_title_closed') or 
                request.POST.get('customer_title_delivered') or 
                customer.surname
            )
            customer.first_name = (
                request.POST.get(f'first_name{suffix}') or 
                request.POST.get('first_name') or 
                request.POST.get('first_name_open') or 
                request.POST.get('first_name_closed') or 
                request.POST.get('first_name_delivered') or 
                customer.first_name
            )
            customer.last_name = (
                request.POST.get(f'last_name{suffix}') or 
                request.POST.get('last_name') or 
                request.POST.get('last_name_open') or 
                request.POST.get('last_name_closed') or 
                request.POST.get('last_name_delivered') or 
                customer.last_name
            )
            customer.mobile_number = (
                request.POST.get(f'mobile_number{suffix}') or 
                request.POST.get('mobile_number') or 
                request.POST.get('mobile_number_open') or 
                request.POST.get('mobile_number_closed') or 
                request.POST.get('mobile_number_delivered') or 
                customer.mobile_number
            )
            customer.alternate_mobile_number = (
                request.POST.get(f'alternate_number{suffix}') or 
                request.POST.get('alternate_number') or 
                request.POST.get('alternate_number_open') or 
                request.POST.get('alternate_number_closed') or 
                request.POST.get('alternate_number_delivered') or 
                customer.alternate_mobile_number
            )
            customer.email_id = (
                request.POST.get(f'email_address{suffix}') or 
                request.POST.get('email_address') or 
                request.POST.get('email_address_open') or 
                request.POST.get('email_address_closed') or 
                request.POST.get('email_address_delivered') or 
                customer.email_id
            )
            customer.address1 = (
                request.POST.get(f'Address1{suffix}') or 
                request.POST.get('Address1') or 
                request.POST.get('Address1_open') or 
                request.POST.get('Address1_closed') or 
                request.POST.get('Address1_delivered') or 
                customer.address1
            )
            customer.address2 = (
                request.POST.get(f'Address2{suffix}') or 
                request.POST.get('Address2') or 
                request.POST.get('Address2_open') or 
                request.POST.get('Address2_closed') or 
                request.POST.get('Address2_delivered') or 
                customer.address2
            )
            customer.gstin = (
                request.POST.get(f'gstin{suffix}') or 
                request.POST.get('gstin') or 
                request.POST.get('gstin_open') or 
                request.POST.get('gstin_closed') or 
                request.POST.get('gstin_delivered') or 
                customer.gstin
            )
            customer.save()
            
            product = job_sheet.product
            product.product_type = (
                request.POST.get(f'product_types{suffix}') or 
                request.POST.get('product_types') or 
                request.POST.get('product_types_open') or 
                request.POST.get('product_types_closed') or 
                request.POST.get('product_types_delivered') or 
                product.product_type
            )
            product.brand = (
                request.POST.get(f'product_brand{suffix}') or 
                request.POST.get('product_brand') or 
                request.POST.get('product_brand_open') or 
                request.POST.get('product_brand_closed') or 
                request.POST.get('product_brand_delivered') or 
                product.brand
            )
            product.model_name = (
                request.POST.get(f'model_name{suffix}') or 
                request.POST.get('model_name') or 
                request.POST.get('model_name_open') or 
                request.POST.get('model_name_closed') or 
                request.POST.get('model_name_delivered') or 
                product.model_name
            )
            product.model_number = (
                request.POST.get(f'model_number{suffix}') or 
                request.POST.get('model_number') or 
                request.POST.get('model_number_open') or 
                request.POST.get('model_number_closed') or 
                request.POST.get('model_number_delivered') or 
                product.model_number
            )
            product.color = (
                request.POST.get(f'color_products{suffix}') or 
                request.POST.get('color_products') or 
                request.POST.get('color_products_open') or 
                request.POST.get('color_products_closed') or 
                request.POST.get('color_products_delivered') or 
                product.color
            )
            product.configuration = (
                request.POST.get(f'product_configurations{suffix}') or 
                request.POST.get('product_configurations') or 
                request.POST.get('product_configurations_open') or 
                request.POST.get('product_configurations_closed') or 
                request.POST.get('product_configurations_delivered') or 
                product.configuration
            )
            product.password_info = (
                request.POST.get(f'lock_password{suffix}') or 
                request.POST.get('lock_password') or 
                request.POST.get('lock_password_open') or 
                request.POST.get('lock_password_closed') or 
                request.POST.get('lock_password_delivered') or 
                product.password_info
            )
            product.serial_number_1 = (
                request.POST.get(f'serial_number_1{suffix}') or 
                request.POST.get('serial_number_1') or 
                request.POST.get('serial_number_1_open') or 
                request.POST.get('serial_number_1_closed') or 
                request.POST.get('serial_number_1_delivered') or 
                product.serial_number_1
            )
            product.serial_number_2 = (
                request.POST.get(f'serial_number_2{suffix}') or 
                request.POST.get('serial_number_2') or 
                request.POST.get('serial_number_2_open') or 
                request.POST.get('serial_number_2_closed') or 
                request.POST.get('serial_number_2_delivered') or 
                product.serial_number_2
            )
            product.status = (
                request.POST.get(f'status{suffix}') or 
                request.POST.get('status') or 
                product.status
            )
            product.warranty_reference = (
                request.POST.get(f'warranty_reference{suffix}') or 
                request.POST.get('warranty_reference') or 
                request.POST.get('warranty_reference_closed') or 
                request.POST.get('warranty_reference_delivered') or 
                product.warranty_reference
            )

            problem_tags_raw = request.POST.get(f'problem_reported_tags{suffix}') or request.POST.get('problem_reported_tags')
            if problem_tags_raw:
                try:
                    import json
                    import ast
                    
                    tags_array = None
                    
                    try:
                        tags_array = json.loads(problem_tags_raw)
                    except json.JSONDecodeError:
                        try:
                            tags_array = ast.literal_eval(problem_tags_raw)
                        except (ValueError, SyntaxError):
                            tags_array = [item.strip() for item in problem_tags_raw.split(',') if item.strip()]
                    
                    if not isinstance(tags_array, list):
                        tags_array = [tags_array]
                    cleaned_array = []
                    for item in tags_array:
                        if item and isinstance(item, str):
                            clean_item = item.strip().strip("'").strip('"')
                            if clean_item and clean_item != 'test':
                                cleaned_array.append(clean_item)
                        elif item and item != 'test':
                            cleaned_array.append(str(item))
                    
                    product.reported_problems = json.dumps(cleaned_array)
                    print("Saved as JSON (cleaned):", product.reported_problems)  
                    
                except Exception as e:
                    print(f"DEBUG: Error parsing problem tags: {e}")
                    tags_list = [tag.strip().strip("'").strip('"') for tag in problem_tags_raw.split(',') 
                                if tag.strip() and tag.strip() != 'test']
                    product.reported_problems = json.dumps(tags_list)
                    print("Parsed as comma-separated (cleaned):", tags_list)
            else:
                product.reported_problems = '[]'

            product_condition = (
                request.POST.get(f'product_condition{suffix}') or 
                request.POST.get('product_condition') or 
                request.POST.get('product_condition_open') or 
                request.POST.get('product_condition_closed') or 
                request.POST.get('product_condition_delivered')
            )
            if product_condition:
                product.product_condition = product_condition
            
            estimated_cost = (
                request.POST.get(f'estimated_cost{suffix}') or 
                request.POST.get('estimated_cost') or 
                request.POST.get('estimated_cost_open') or 
                request.POST.get('estimated_cost_closed') or 
                request.POST.get('estimated_cost_delivered')
            )
            if estimated_cost:
                try:
                    product.estimated_cost = float(estimated_cost) if estimated_cost else None
                except (ValueError, TypeError):
                    pass
                    
            advance_paid = (
                request.POST.get(f'advance_paid{suffix}') or 
                request.POST.get('advance_paid') or 
                request.POST.get('advance_paid_open') or 
                request.POST.get('advance_paid_closed') or 
                request.POST.get('advance_paid_delivered')
            )
            if advance_paid:
                try:
                    product.advance_paid = float(advance_paid) if advance_paid else None
                except (ValueError, TypeError):
                    pass
            
            product.save()
            
            if hasattr(job_sheet, 'initial_check') and job_sheet.initial_check:
                initial_check = job_sheet.initial_check
                int_date = (
                    request.POST.get(f'int_date{suffix}') or 
                    request.POST.get('int_date_delivered') or 
                    request.POST.get('int_date_closed') or 
                    request.POST.get('int_date_open')
                )

                if int_date:
                    date_formats = ['%m/%d/%Y', '%d-%b-%Y', '%Y-%m-%d', '%d/%m/%Y']
                    success = False
                    for fmt in date_formats:
                        try:
                            initial_check.initial_check_date = datetime.strptime(int_date, fmt).date()
                            success = True
                            break
                        except ValueError:
                            continue
                    if not success:
                        print(f"Initial Check Date Parse Failure: {int_date}")

                revised_estimate = (
                    request.POST.get(f'revised_estimate{suffix}') or 
                    request.POST.get('revised_estimate') or 
                    request.POST.get('revised_estimate_closed')
                )
                if revised_estimate is not None:
                    try:
                        initial_check.revised_estimate = float(revised_estimate) if revised_estimate else None
                    except (ValueError, TypeError):
                        initial_check.revised_estimate = revised_estimate
                
                problem_diagnosed = (
                    request.POST.get(f'problem_diagnosed{suffix}') or 
                    request.POST.get('problem_diagnosed') or 
                    request.POST.get('problem_diagnosed_closed')
                )
                if problem_diagnosed is not None:
                    initial_check.problem_diagnosed = problem_diagnosed
                
                initial_check.save()

            received_item_ids_key = f'received_item_id[]{suffix}' if suffix else 'received_item_id[]'
            received_item_names_key = f'received_item_name[]{suffix}' if suffix else 'received_item_name[]'
            received_item_refs_key = f'received_item_ref[]{suffix}' if suffix else 'received_item_ref[]'
            
            received_item_ids = request.POST.getlist(received_item_ids_key)
            received_item_names = request.POST.getlist(received_item_names_key)
            received_item_refs = request.POST.getlist(received_item_refs_key)
            

            if not received_item_names or not any(received_item_names):
                received_item_ids = request.POST.getlist('received_item_id[]')
                received_item_names = request.POST.getlist('received_item_name[]')
                received_item_refs = request.POST.getlist('received_item_ref[]')
            
            existing_item_ids = []
            for idx, name in enumerate(received_item_names):
                if name and name.strip():
                    item_id = received_item_ids[idx] if idx < len(received_item_ids) else None
                    if item_id and item_id != '':
                        try:
                            item = ReceivedItems.objects.get(id=int(item_id), job_sheet=job_sheet)
                            item.item_name = name.strip()
                            item.reference_number = received_item_refs[idx].strip() if idx < len(received_item_refs) else ''
                            item.save()
                            existing_item_ids.append(int(item_id))
                        except (ValueError, ReceivedItems.DoesNotExist):
                            new_item = ReceivedItems.objects.create(
                                job_sheet=job_sheet,
                                item_name=name.strip(),
                                reference_number=received_item_refs[idx].strip() if idx < len(received_item_refs) else ''
                            )
                            existing_item_ids.append(new_item.id)
                    else:
                        new_item = ReceivedItems.objects.create(
                            job_sheet=job_sheet,
                            item_name=name.strip(),
                            reference_number=received_item_refs[idx].strip() if idx < len(received_item_refs) else ''
                        )
                        existing_item_ids.append(new_item.id)
            
            ReceivedItems.objects.filter(job_sheet=job_sheet).exclude(id__in=existing_item_ids).delete()
            

            if job_sheet.current_status in ['CLOSED', 'DELIVERED']:
                service_date_str = request.POST.get('from_date_service_delivered') or request.POST.get('from_date_service_closed')
                internal_remarks_val = request.POST.get('internal_remarks_closed', '').strip()

                service_info, created = ServiceInformation.objects.get_or_create(job_sheet=job_sheet)

                if internal_remarks_val:
                    service_info.internal_remarks = internal_remarks_val

                if service_date_str:
                    date_parsed = False
                    for fmt in ['%d-%b-%Y', '%d/%m/%Y', '%m/%d/%Y', '%Y-%m-%d']:
                        try:
                            service_info.service_date = datetime.strptime(service_date_str, fmt).date()
                            date_parsed = True
                            break
                        except (ValueError, TypeError):
                            continue
                    
                    if not date_parsed:
                        if is_ajax:
                            return JsonResponse({'error': 'Invalid service date format'}, status=400)
                        else:
                            messages.error(request, 'Invalid service date format')
                            return redirect(f'/edit-jobsheet?branch_id={branch_id or ""}&job_sheet_id={job_sheet_id}')
                else:
                    if is_ajax:
                        return JsonResponse({'error': 'Service date is required for CLOSED/DELIVERED status'}, status=400)
                    else:
                        messages.error(request, 'Service date is required for CLOSED/DELIVERED status')
                        return redirect(f'/edit-jobsheet?branch_id={branch_id or ""}&job_sheet_id={job_sheet_id}')

                service_info.save()
                
                sp_ids = request.POST.getlist('spare_part_id[]')
                sp_names = request.POST.getlist('spare_part_name[]')
                sp_warranties = request.POST.getlist('spare_part_warranty[]')
                sp_hsns = request.POST.getlist('spare_part_hsn[]')
                sp_serials = request.POST.getlist('spare_part_serial[]')
                sp_rates = request.POST.getlist('spare_part_rate[]')
                sp_qtys = request.POST.getlist('spare_part_qty[]')

                saved_sp_ids = []
                for idx in range(len(sp_names)):
                    name = sp_names[idx].strip()
                    if not name: 
                        continue

                    try:
                        p_rate = float(sp_rates[idx]) if idx < len(sp_rates) and sp_rates[idx] else 0.0
                        p_qty = int(sp_qtys[idx]) if idx < len(sp_qtys) and sp_qtys[idx] else 1
                    except (ValueError, IndexError):
                        p_rate = 0.0
                        p_qty = 1

                    p_id = sp_ids[idx] if idx < len(sp_ids) and sp_ids[idx].isdigit() else None
                    
                    part_obj, _ = ServiceSparePart.objects.update_or_create(
                        id=p_id,
                        service_info=service_info,
                        defaults={
                            'part_name': name,
                            'warranty': sp_warranties[idx] if idx < len(sp_warranties) else 'yes',
                            'hsn_code': sp_hsns[idx] if idx < len(sp_hsns) else '',
                            'serial_no': sp_serials[idx] if idx < len(sp_serials) else '',
                            'rate': p_rate,
                            'quantity': p_qty,
                        }
                    )
                    saved_sp_ids.append(part_obj.id)
            
                if job_sheet.current_status == "DELIVERED":
                    billing_info, created = BillingInformation.objects.get_or_create(jobsheet=job_sheet)
                    billing_info.service_type = request.POST.get('service_type') or billing_info.service_type
                    billing_info.gstin = request.POST.get('gstin') or billing_info.gstin
                    billing_info.internal_remarks = request.POST.get('internal_remarks') or ""
                    billing_info.customer_remark = request.POST.get('customer_remark') or ""
                    billing_info.payment_method = request.POST.get('payment_method') or ""
                    
                    adv_amt = request.POST.get('advance_paid_amount') or request.POST.get('advance_paid')
                    if adv_amt:
                        try:
                            billing_info.advance_paid = Decimal(str(adv_amt))
                        except: 
                            pass

                    c_names = request.POST.getlist('component_name[]')
                    c_ids = request.POST.getlist('component_id[]')
                    c_warranties = request.POST.getlist('component_warranty[]')
                    c_hsns = request.POST.getlist('component_hsn[]')
                    c_qtys = request.POST.getlist('component_quantity[]')
                    c_rates = request.POST.getlist('component_rate[]')
                    c_discounts = request.POST.getlist('component_discount[]')
                    c_taxes = request.POST.getlist('component_tax[]')

                    saved_comp_ids = []
                    for idx in range(len(c_names)):
                        name = c_names[idx].strip()
                        if not name: 
                            continue

                        try:
                            qty = float(c_qtys[idx]) if idx < len(c_qtys) and c_qtys[idx] else 0
                            rate = float(c_rates[idx]) if idx < len(c_rates) and c_rates[idx] else 0
                            disc = float(c_discounts[idx]) if idx < len(c_discounts) and c_discounts[idx] else 0
                            tax_p = float(c_taxes[idx]) if idx < len(c_taxes) and c_taxes[idx] else 0
                        except (ValueError, IndexError):
                            qty = rate = disc = tax_p = 0

                        subtotal = (rate * qty) - (disc * qty)
                        tax_amt = subtotal * (tax_p / 100)
                        total_val = subtotal + tax_amt

                        comp_id = c_ids[idx] if idx < len(c_ids) and c_ids[idx] else None
                        comp_obj, _ = ComponentCharge.objects.update_or_create(
                            id=comp_id if comp_id and comp_id.isdigit() else None,
                            jobsheet=job_sheet,
                            defaults={
                                'name': name,
                                'warranty': c_warranties[idx] if idx < len(c_warranties) else '',
                                'hsn_code': c_hsns[idx] if idx < len(c_hsns) else '',
                                'unit_quantity': str(qty),
                                'rate': str(rate),
                                'discount_per_unit': str(disc),
                                'sub_total': str(subtotal),
                                'tax_percent': str(tax_p),
                                'tax_amount': str(tax_amt),
                                'total': str(total_val)
                            }
                        )
                        saved_comp_ids.append(comp_obj.id)

                    ComponentCharge.objects.filter(jobsheet=job_sheet).exclude(id__in=saved_comp_ids).delete()
                    
                    billing_info.update_totals_from_components()
                    
                    if billing_info.grand_total and billing_info.advance_paid:
                        billing_info.total_payable = billing_info.grand_total - billing_info.advance_paid
                        billing_info.balance_amount = billing_info.total_payable
                    elif billing_info.grand_total:
                        billing_info.total_payable = billing_info.grand_total
                        billing_info.balance_amount = billing_info.grand_total
                    
                    billing_info.save()
            
            job_sheet.save()

            if is_ajax:
                return JsonResponse({'success': True, 'message': 'Job sheet updated successfully!'})
            
            messages.success(request, 'Job sheet updated successfully!')
            return redirect(f'/edit-jobsheet?branch_id={branch_id or ""}&job_sheet_id={job_sheet_id}')
            
        except Exception as e:
            traceback.print_exc()
            if is_ajax:
                return JsonResponse({'error': str(e)}, status=500)
            else:
                messages.error(request, f'Error updating job sheet: {str(e)}')
                return redirect(f'/edit-jobsheet?branch_id={branch_id or ""}&job_sheet_id={job_sheet_id}')
    
    product = job_sheet.product
    customer = job_sheet.customer

    if product.reported_problems:
        try:
            import json
            import ast
            
            if isinstance(product.reported_problems, str):
                try:
                    reported_problems_list = json.loads(product.reported_problems)
                except json.JSONDecodeError:
                    try:
                        reported_problems_list = ast.literal_eval(product.reported_problems)
                    except (ValueError, SyntaxError):
                        reported_problems_list = []
            elif isinstance(product.reported_problems, list):
                reported_problems_list = product.reported_problems
            else:
                reported_problems_list = []
            
            cleaned_list = []
            for item in reported_problems_list:
                if item and isinstance(item, str):
                    clean_item = item.strip().strip("'").strip('"')
                    if clean_item and clean_item != 'test':
                        cleaned_list.append(clean_item)
                elif item and item != 'test':
                    cleaned_list.append(str(item))
            
            product.cleaned_reported_problems = ','.join(cleaned_list)
            print(f"DEBUG: Cleaned reported problems for display: {product.cleaned_reported_problems}")
        except Exception as e:
            print(f"DEBUG: Error cleaning reported problems: {e}")
            product.cleaned_reported_problems = ''
    else:
        product.cleaned_reported_problems = ''
    
    initial_check_data = None
    if hasattr(job_sheet, 'initial_check') and job_sheet.initial_check:
        initial_check = job_sheet.initial_check
        initial_check_data = {
            'initial_check_date': initial_check.initial_check_date,
            'revised_estimate': initial_check.revised_estimate,
            'problem_diagnosed': initial_check.problem_diagnosed,
        }
    
    service_info_data = None
    service_spare_parts_data = []
    if hasattr(job_sheet, 'service_info') and job_sheet.service_info:
        service_info = job_sheet.service_info
        service_info_data = {
            'service_date': service_info.service_date,
            'internal_remarks': service_info.internal_remarks,
            'customer_remarks': service_info.customer_remarks,
        }
        spare_parts = service_info.spare_parts.all()
        for part in spare_parts:
            service_spare_parts_data.append({
                'id': part.id,
                'part_name': part.part_name,
                'warranty': part.warranty,
                'hsn_code': part.hsn_code,
                'serial_no': part.serial_no,
                'new_warranty_details': part.new_warranty_details,
                'rate': part.rate,
                'quantity': part.quantity,
            })
    
    received_items_data = []
    received_items = job_sheet.received_items.all().order_by('id')
    for item in received_items:
        received_items_data.append({
            'id': item.id,
            'item_name': item.item_name,
            'reference_number': item.reference_number,
        })
    
    billing_info_data = None
    component_charges_data = []
    if job_sheet.current_status == "DELIVERED" and hasattr(job_sheet, 'billing_information') and job_sheet.billing_information:
        billing_info = job_sheet.billing_information
        billing_info_data = {
            'id': billing_info.id,
            'service_type': billing_info.service_type,
            'grand_total': billing_info.grand_total,
            'advance_paid': billing_info.advance_paid,
            'total_payable': billing_info.total_payable,
            'balance_amount': billing_info.balance_amount,  
            'gstin': billing_info.gstin,
            'internal_remarks': billing_info.internal_remarks,
            'customer_remark': billing_info.customer_remark,
            'payment_method': billing_info.payment_method,
        }
        component_charges = job_sheet.component_charges.all()
        for component in component_charges:
            component_charges_data.append({
                'id': component.id,
                'name': component.name,
                'warranty': component.warranty,
                'hsn_code': component.hsn_code,
                'unit_quantity': component.unit_quantity,
                'rate': component.rate,
                'discount_per_unit': component.discount_per_unit,
                'sub_total': component.sub_total,
                'tax_percent': component.tax_percent,
                'tax_amount': component.tax_amount,
                'total': component.total,
            })
    
    context = {
        'job_sheet': job_sheet,
        'current_status': job_sheet.current_status,
        'product': product,
        'customer': customer,
        'initial_check': initial_check_data,
        'service_info': service_info_data,
        'service_spare_parts': service_spare_parts_data,
        'received_items': received_items_data,
        'billing_info': billing_info_data,
        'component_charges': component_charges_data,
    }
    return render(request, 'edit-jobsheet.html', context)






def edit_jobsheet_update(request):
    return render(request,'edit-jobsheet-update.html')



def create_quotation_step2(request):
    return render(request,'create-quotatioButton-onmail-step2.html')


# def jobsheet_create_page_mail(request):
    # return render(request,'createjob-mail-step1.html')
    # return render(request,'createjob-jbsheetbutton-click-mail-step2.html')
    # return render(request,'jobsheet-printbutton-mail-step3.html')


def jobsheet_create_page_mail(request):
    jobsheet_id = request.GET.get('jobsheet_id')
    branch_id = request.GET.get('branch_id')
    
    context = {
        'jobsheet_id': jobsheet_id,
        'branch_id': branch_id
    }
    
    if jobsheet_id and jobsheet_id.isdigit():
        try:
            job_sheet = JobSheet.objects.select_related(
                'branch', 'created_by', 'current_assignee', 'customer', 'updated_by', 'product'
            ).get(id=jobsheet_id)
            
            context['job_sheet'] = job_sheet
            context['job_sheet_id'] = job_sheet.id
            context['service_type'] = job_sheet.service_type
            context['job_sheet_number'] = job_sheet.job_sheet_number
            context['quotation_status'] = job_sheet.quotation_status
            context['current_status'] = job_sheet.current_status
            context['job_sheet_date'] = job_sheet.job_sheet_date
            context['expected_completion_date'] = job_sheet.expected_completion_date
            context['is_active'] = job_sheet.is_active
            context['send_notifications'] = job_sheet.send_notifications
            context['created_at'] = job_sheet.created_at
            context['updated_at'] = job_sheet.updated_at
            
            if job_sheet.branch:
                branch = job_sheet.branch
                context['branch'] = branch
                context['branch_name'] = branch.name
                context['branch_address'] = branch.address
                context['branch_phone'] = branch.contact_no
                context['branch_email'] = branch.email
            
            if job_sheet.created_by:
                created_by = job_sheet.created_by
                context['created_by'] = created_by
                context['created_by_name'] = f"{created_by.first_name} {created_by.last_name}" if created_by.first_name else created_by.username
                context['created_by_email'] = created_by.email
            

            if job_sheet.current_assignee:
                assignee = job_sheet.current_assignee
                context['current_assignee'] = assignee
                context['assignee_name'] = f"{assignee.first_name} {assignee.last_name}" if assignee.first_name else assignee.username
                context['assignee_email'] = assignee.email
            

            if job_sheet.customer:
                customer = job_sheet.customer
                context['customer'] = customer
                context['customer_name'] = f"{customer.first_name} {customer.last_name}"
                context['customer_email'] = customer.email_id
                context['customer_phone'] = getattr(customer, 'mobile_number', '')
                context['customer_address'] = getattr(customer, 'address', '')
            
            if job_sheet.updated_by:
                updated_by = job_sheet.updated_by
                context['updated_by'] = updated_by
                context['updated_by_name'] = f"{updated_by.first_name} {updated_by.last_name}" if updated_by.first_name else updated_by.username
            
            if job_sheet.product:
                product = job_sheet.product
                context['product'] = product
                context['product_name'] = getattr(product, 'name', '')
                context['product_model'] = getattr(product, 'model_number', '')
                context['product_brand'] = getattr(product, 'brand', '')
                context['serial_number'] = getattr(product, 'serial_number', '')
                context['product_type'] = getattr(product, 'product_type', '')
            
        except JobSheet.DoesNotExist:
            context['error'] = f"Job Sheet with ID {jobsheet_id} not found"
        except Exception as e:
            context['error'] = f"Error fetching job sheet: {str(e)}"
    
    if branch_id and branch_id.isdigit() and 'branch' not in context:
        try:
            branch = Branch.objects.get(id=branch_id)
            context['branch'] = branch
            context['branch_name'] = branch.name
            context['branch_address'] = branch.address
            context['branch_phone'] = branch.contact_no
            context['branch_email'] = branch.email
        except Branch.DoesNotExist:
            context['branch_error'] = f"Branch with ID {branch_id} not found"
        except Exception as e:
            context['branch_error'] = f"Error fetching branch: {str(e)}"
    
    return render(request, 'createjob-jbsheetbutton-click-mail-step2.html', context)





def jobsheet_create_phase3(request):
    return render(request,'jobsheet-printbutton-mail-step3.html')





def quotation_send_email_phase1(request):
    token = request.GET.get('token')
    main_domain = "https://crm.klickitsolutions.in/"

    if not token:
        return redirect(main_domain)
    
    try:
        uuid_obj = UUID(token, version=4)
    except ValueError:
        return redirect(main_domain)

    try:
        quotation = Quotation.objects.get(uuid=token)
        
        context = {
            'quotation': quotation,
            'quotation_id': quotation.id,
            'quotation_status': quotation.status if hasattr(quotation, 'status') else None,
        }
        
        return render(request, 'create-quotatioButton-onmail-step2.html', context)
        
    except Quotation.DoesNotExist:
        return redirect(main_domain)
    except Exception as e:
        print(f"Error: {str(e)}")
        return redirect(main_domain)


def edit_quotations(request):
    return render(request,'edit-quotation.html')




def closed_jobsheet_sendmail(request):
    # return render(request,'close-jobsheet-sendmail-button-step2.html')
    return render(request,'close-jobsheet-sendmail-button-step3.html')



# def delivered_jobsheet_print(request):
#     # return render(request,'deliver-jobsheet-sendmail-button-step1.html')
#     return render(request,'deliver-jobsheet-sendmail-button-step2.html')

def delivered_jobsheet_print(request):
    jobsheet_id = request.GET.get('jobsheet_id')
    branch_id = request.GET.get('branch_id')
    
    context = {
        'jobsheet_id': jobsheet_id,
        'branch_id': branch_id
    }
    
    if jobsheet_id and jobsheet_id.isdigit():
        try:
            job_sheet = JobSheet.objects.select_related(
                'branch', 'created_by', 'current_assignee', 'customer', 'updated_by', 'product'
            ).get(id=jobsheet_id)
            
            context['job_sheet'] = job_sheet
            context['job_sheet_id'] = job_sheet.id
            context['service_type'] = job_sheet.service_type
            context['job_sheet_number'] = job_sheet.job_sheet_number
            context['quotation_status'] = job_sheet.quotation_status
            context['current_status'] = job_sheet.current_status
            context['job_sheet_date'] = job_sheet.job_sheet_date
            context['expected_completion_date'] = job_sheet.expected_completion_date
            context['is_active'] = job_sheet.is_active
            context['send_notifications'] = job_sheet.send_notifications
            context['created_at'] = job_sheet.created_at
            context['updated_at'] = job_sheet.updated_at
            
            if job_sheet.branch:
                branch = job_sheet.branch
                context['branch'] = branch
                context['branch_name'] = branch.name
                context['branch_address'] = branch.address
                context['branch_phone'] = branch.contact_no
                context['branch_email'] = branch.email
            
            if job_sheet.created_by:
                created_by = job_sheet.created_by
                context['created_by'] = created_by
                context['created_by_name'] = f"{created_by.first_name} {created_by.last_name}" if created_by.first_name else created_by.username
                context['created_by_email'] = created_by.email
            

            if job_sheet.current_assignee:
                assignee = job_sheet.current_assignee
                context['current_assignee'] = assignee
                context['assignee_name'] = f"{assignee.first_name} {assignee.last_name}" if assignee.first_name else assignee.username
                context['assignee_email'] = assignee.email
            

            if job_sheet.customer:
                customer = job_sheet.customer
                context['customer'] = customer
                context['customer_name'] = f"{customer.first_name} {customer.last_name}"
                context['customer_email'] = customer.email_id
                context['customer_phone'] = getattr(customer, 'mobile_number', '')
                context['customer_address'] = getattr(customer, 'address', '')
            
            if job_sheet.updated_by:
                updated_by = job_sheet.updated_by
                context['updated_by'] = updated_by
                context['updated_by_name'] = f"{updated_by.first_name} {updated_by.last_name}" if updated_by.first_name else updated_by.username
            
            if job_sheet.product:
                product = job_sheet.product
                context['product'] = product
                context['product_name'] = getattr(product, 'name', '')
                context['product_model'] = getattr(product, 'model_number', '')
                context['product_brand'] = getattr(product, 'brand', '')
                context['serial_number'] = getattr(product, 'serial_number', '')
                context['product_type'] = getattr(product, 'product_type', '')
            
        except JobSheet.DoesNotExist:
            context['error'] = f"Job Sheet with ID {jobsheet_id} not found"
        except Exception as e:
            context['error'] = f"Error fetching job sheet: {str(e)}"
    
    if branch_id and branch_id.isdigit() and 'branch' not in context:
        try:
            branch = Branch.objects.get(id=branch_id)
            context['branch'] = branch
            context['branch_name'] = branch.name
            context['branch_address'] = branch.address
            context['branch_phone'] = branch.contact_no
            context['branch_email'] = branch.email
        except Branch.DoesNotExist:
            context['branch_error'] = f"Branch with ID {branch_id} not found"
        except Exception as e:
            context['branch_error'] = f"Error fetching branch: {str(e)}"
    return render(request,'deliver-jobsheet-sendmail-button-step2.html',context)



def final_delivered_jobsheet_print(request):
    return render(request,'deliver-jobsheet-sendmail-button-step4.html')


def send_client_account_step2(request):
    jobsheet_id = request.GET.get('jobsheet_id')
    branch_id = request.GET.get('branch_id')
    
    context = {
        'jobsheet_id': jobsheet_id,
        'branch_id': branch_id
    }
    
    if jobsheet_id and jobsheet_id.isdigit():
        try:
            job_sheet = JobSheet.objects.select_related(
                'branch', 'created_by', 'current_assignee', 'customer', 'updated_by', 'product'
            ).get(id=jobsheet_id)
            
            context['job_sheet'] = job_sheet
            context['job_sheet_id'] = job_sheet.id
            context['service_type'] = job_sheet.service_type
            context['job_sheet_number'] = job_sheet.job_sheet_number
            context['quotation_status'] = job_sheet.quotation_status
            context['current_status'] = job_sheet.current_status
            context['job_sheet_date'] = job_sheet.job_sheet_date
            context['expected_completion_date'] = job_sheet.expected_completion_date
            context['is_active'] = job_sheet.is_active
            context['send_notifications'] = job_sheet.send_notifications
            context['created_at'] = job_sheet.created_at
            context['updated_at'] = job_sheet.updated_at
            
            if job_sheet.branch:
                branch = job_sheet.branch
                context['branch'] = branch
                context['branch_name'] = branch.name
                context['branch_address'] = branch.address
                context['branch_phone'] = branch.contact_no
                context['branch_email'] = branch.email
            
            if job_sheet.created_by:
                created_by = job_sheet.created_by
                context['created_by'] = created_by
                context['created_by_name'] = f"{created_by.first_name} {created_by.last_name}" if created_by.first_name else created_by.username
                context['created_by_email'] = created_by.email
            

            if job_sheet.current_assignee:
                assignee = job_sheet.current_assignee
                context['current_assignee'] = assignee
                context['assignee_name'] = f"{assignee.first_name} {assignee.last_name}" if assignee.first_name else assignee.username
                context['assignee_email'] = assignee.email
            

            if job_sheet.customer:
                customer = job_sheet.customer
                context['customer'] = customer
                context['customer_name'] = f"{customer.first_name} {customer.last_name}"
                context['customer_email'] = customer.email_id
                context['customer_phone'] = getattr(customer, 'mobile_number', '')
                context['customer_address'] = getattr(customer, 'address', '')
            
            if job_sheet.updated_by:
                updated_by = job_sheet.updated_by
                context['updated_by'] = updated_by
                context['updated_by_name'] = f"{updated_by.first_name} {updated_by.last_name}" if updated_by.first_name else updated_by.username
            
            if job_sheet.product:
                product = job_sheet.product
                context['product'] = product
                context['product_name'] = getattr(product, 'name', '')
                context['product_model'] = getattr(product, 'model_number', '')
                context['product_brand'] = getattr(product, 'brand', '')
                context['serial_number'] = getattr(product, 'serial_number', '')
                context['product_type'] = getattr(product, 'product_type', '')
            
        except JobSheet.DoesNotExist:
            context['error'] = f"Job Sheet with ID {jobsheet_id} not found"
        except Exception as e:
            context['error'] = f"Error fetching job sheet: {str(e)}"
    
    if branch_id and branch_id.isdigit() and 'branch' not in context:
        try:
            branch = Branch.objects.get(id=branch_id)
            context['branch'] = branch
            context['branch_name'] = branch.name
            context['branch_address'] = branch.address
            context['branch_phone'] = branch.contact_no
            context['branch_email'] = branch.email
        except Branch.DoesNotExist:
            context['branch_error'] = f"Branch with ID {branch_id} not found"
        except Exception as e:
            context['branch_error'] = f"Error fetching branch: {str(e)}"
    return render(request,'send-client-account-link-step2.html',context)






class BranchJobSheetsAPIViews(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, branch_id=None):
        request_start_time = timezone.now()

        if branch_id is None:
            branch_id = request.GET.get("branch_id")

        if not branch_id:
            return Response(
                {"status": "error", "message": "Branch ID is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            branch_id = int(branch_id)
        except ValueError:
            return Response(
                {"status": "error", "message": "Invalid Branch ID format"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            page = int(request.GET.get("page", 1))
            page_size = int(request.GET.get("page_size", 100))
        except ValueError:
            return Response(
                {"status": "error", "message": "Invalid pagination parameters"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        page = max(page, 1)
        page_size = min(max(page_size, 1), 500)

        job_sheet_id = request.GET.get("job_sheet_id", "").strip()
        assignee_id = request.GET.get("assignee_id", "").strip()
        status_filter = request.GET.get("status", "").strip()

        try:
            branch = Branch.objects.get(id=branch_id, is_active=True)
        except Branch.DoesNotExist:
            return Response(
                {"status": "error", "message": f"Branch with ID {branch_id} not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        history_qs = (
            JobSheetHistory.objects
            .select_related("action_by", "assignee")
            .order_by("-created_at")
        )

        quotation_qs = (
            Quotation.objects
            .filter(is_active=True)
            .order_by("-created_at")
        )

        queryset = (
            JobSheet.objects
            .filter(is_active=True, branch_id=branch_id)
            .select_related(
                "customer",
                "product",
                "branch",
                "current_assignee",
                "created_by",
                "updated_by",
            )
            .prefetch_related(
                Prefetch("histories", queryset=history_qs, to_attr="limited_history"),
                Prefetch("quotation", queryset=quotation_qs, to_attr="limited_quotations"),
            )
            .order_by("-created_at")
        )

        print(queryset,'deepakkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkssssssssssssssssss')


        if job_sheet_id:
            if job_sheet_id.isdigit():
                queryset = queryset.filter(id=int(job_sheet_id))
            else:
                queryset = queryset.filter(job_sheet_number__icontains=job_sheet_id)

        if assignee_id:
            if assignee_id.isdigit():
                queryset = queryset.filter(current_assignee_id=int(assignee_id))

        if status_filter:
            queryset = queryset.filter(current_status__iexact=status_filter)


        for job in queryset:
            if not hasattr(job, 'limited_history') or job.limited_history is None:
                job.limited_history = []
            if not hasattr(job, 'limited_quotations') or job.limited_quotations is None:
                job.limited_quotations = []

            elif not isinstance(job.limited_quotations, list):
                job.limited_quotations = [job.limited_quotations] if job.limited_quotations else []

        total_records = queryset.count()

        paginator = Paginator(queryset, page_size)

        try:
            current_page = paginator.page(page)
        except EmptyPage:
            return Response(
                {"status": "error", "message": f"Page {page} does not exist"},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = JobSheetSerializer(
            current_page.object_list,
            many=True,
            context={"today": timezone.now().date()},
        )

        return Response(
            {
                "status": "success",
                "branch_info": {
                    "id": branch.id,
                    "name": branch.name,
                    "code": getattr(branch, "code", ""),
                    "total_job_sheets": total_records,
                    "total_pages": paginator.num_pages,
                },
                "pagination": {
                    "current_page": page,
                    "page_size": page_size,
                    "total_pages": paginator.num_pages,
                    "total_items": total_records,
                    "has_next": current_page.has_next(),
                    "has_previous": current_page.has_previous(),
                    "start_index": current_page.start_index() if total_records else 0,
                    "end_index": current_page.end_index() if total_records else 0,
                },
                "filters": {
                    "job_sheet_id": job_sheet_id,
                    "assignee_id": assignee_id,
                    "status": status_filter,
                },
                "data": serializer.data,
                "generated_at": timezone.now().isoformat(),
                "response_time_ms": int(
                    (timezone.now() - request_start_time).total_seconds() * 1000
                ),
            },
            status=status.HTTP_200_OK,
        )


def service_base_rest_api(request):
    return render(request, 'service_base_rest_api.html', {
        'jobsheet_exists': JobSheet.objects.exists()
    })