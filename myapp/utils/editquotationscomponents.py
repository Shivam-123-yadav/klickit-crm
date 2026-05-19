# Updated API code without relying on the model's update_grand_total method

import json
from decimal import Decimal
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.db import transaction
from django.db.models import Sum
from django.core.exceptions import ObjectDoesNotExist
from django.utils import timezone

from ..models import *


# @csrf_exempt
# @require_http_methods(["PUT", "PATCH", "POST"])
# def update_quotation_components_json(request):
#     """
#     Update components for a specific quotation using JSON data
#     """
#     if request.method in ["PUT", "PATCH", "POST"]:
#         try:
#             try:
#                 data = json.loads(request.body)
#             except json.JSONDecodeError:
#                 return JsonResponse({
#                     'error': 'Invalid JSON data. Please check your request body.',
#                     'status': 'error'
#                 }, status=400)
            
#             quotation_id = data.get('quotation_id')
            
#             if not quotation_id:
#                 return JsonResponse({
#                     'error': 'quotation_id is required',
#                     'status': 'error'
#                 }, status=400)
            
#             try:
#                 quotation_id = int(quotation_id)
#             except (ValueError, TypeError):
#                 return JsonResponse({
#                     'error': 'quotation_id must be a valid integer',
#                     'status': 'error'
#                 }, status=400)
            
#             try:
#                 quotation = Quotation.objects.get(id=quotation_id)
#             except Quotation.DoesNotExist:
#                 return JsonResponse({
#                     'error': f'Quotation with id {quotation_id} not found',
#                     'status': 'error'
#                 }, status=404)
            
#             components_data = data.get('components', [])
            
#             if not components_data:
#                 return JsonResponse({
#                     'error': 'No components data provided. "components" array is required.',
#                     'status': 'error'
#                 }, status=400)
            
#             if not isinstance(components_data, list):
#                 return JsonResponse({
#                     'error': 'components must be an array',
#                     'status': 'error'
#                 }, status=400)
            
#             updated_components = []
#             created_components = []
#             deleted_components = []
            
#             existing_component_ids = list(quotation.component_charges.values_list('id', flat=True))
#             updated_component_ids = []
            
#             with transaction.atomic():
#                 for index, comp_data in enumerate(components_data):
#                     if not comp_data.get('id') and not comp_data.get('name'):
#                         return JsonResponse({
#                             'error': f'Component at index {index} must have a name',
#                             'status': 'error'
#                         }, status=400)
                    
#                     unit_quantity = Decimal(str(comp_data.get('unit_quantity', 1)))
#                     rate = Decimal(str(comp_data.get('rate', 0)))
#                     discount_per_unit = Decimal(str(comp_data.get('discount_per_unit', 0)))
#                     tax_percentage = Decimal(str(comp_data.get('tax_percentage', 0)))
                    
#                     if unit_quantity < 0:
#                         return JsonResponse({
#                             'error': f'unit_quantity cannot be negative for component at index {index}',
#                             'status': 'error'
#                         }, status=400)
                    
#                     if rate < 0:
#                         return JsonResponse({
#                             'error': f'rate cannot be negative for component at index {index}',
#                             'status': 'error'
#                         }, status=400)
                    
#                     sub_total = (rate - discount_per_unit) * unit_quantity
#                     tax_amount = (sub_total * tax_percentage) / 100
#                     total = sub_total + tax_amount
                    
#                     component_id = comp_data.get('id')
                    
#                     if component_id:
#                         try:
#                             component = QuotationComponentCharge.objects.get(
#                                 id=component_id, 
#                                 quotation=quotation
#                             )
                            
#                             component.name = comp_data.get('name', component.name)
#                             component.batch = comp_data.get('batch', component.batch)
#                             component.warranty = comp_data.get('warranty', component.warranty)
#                             component.hsn_code = comp_data.get('hsn_code', component.hsn_code)
#                             component.unit_quantity = unit_quantity
#                             component.rate = rate
#                             component.discount_per_unit = discount_per_unit
#                             component.sub_total = sub_total
#                             component.tax_percentage = tax_percentage
#                             component.tax_amount = tax_amount
#                             component.total = total
#                             component.save()
                            
#                             updated_components.append(component)
#                             updated_component_ids.append(component.id)
                            
#                         except QuotationComponentCharge.DoesNotExist:
#                             return JsonResponse({
#                                 'error': f'Component with id {component_id} not found for this quotation',
#                                 'status': 'error'
#                             }, status=404)
#                     else:
#                         # Create new component
#                         component = QuotationComponentCharge.objects.create(
#                             quotation=quotation,
#                             rate_including_tax=False,
#                             name=comp_data.get('name', ''),
#                             batch=comp_data.get('batch', ''),
#                             warranty=comp_data.get('warranty', ''),
#                             hsn_code=comp_data.get('hsn_code', ''),
#                             unit_quantity=unit_quantity,
#                             rate=rate,
#                             discount_per_unit=discount_per_unit,
#                             sub_total=sub_total,
#                             tax_name='GST',
#                             tax_percentage=tax_percentage,
#                             tax_amount=tax_amount,
#                             total=total
#                         )
#                         created_components.append(component)
#                         updated_component_ids.append(component.id)
                
#                 # Delete components not included in the update
#                 for comp_id in existing_component_ids:
#                     if comp_id not in updated_component_ids:
#                         try:
#                             component = QuotationComponentCharge.objects.get(id=comp_id)
#                             deleted_components.append({
#                                 'id': comp_id,
#                                 'name': component.name,
#                                 'deleted_at': timezone.now().isoformat()
#                             })
#                             component.delete()
#                         except QuotationComponentCharge.DoesNotExist:
#                             pass
                
#                 # Manually calculate and update grand total
#                 component_total = quotation.component_charges.aggregate(total=Sum('total'))['total'] or 0
#                 quotation.grand_total = component_total
#                 quotation.save(update_fields=['grand_total', 'updated_at'])
            
#             response_data = {
#                 'status': 'success',
#                 'message': 'Quotation components updated successfully',
#                 'quotation_id': quotation.id,
#                 'quotation_number': quotation.quotation_number,
#                 'grand_total': float(quotation.grand_total),
#                 'summary': {
#                     'updated_components_count': len(updated_components),
#                     'created_components_count': len(created_components),
#                     'deleted_components_count': len(deleted_components)
#                 },
#                 'updated_components': [
#                     {
#                         'id': comp.id,
#                         'name': comp.name,
#                         'unit_quantity': comp.unit_quantity,
#                         'rate': float(comp.rate),
#                         'discount_per_unit': float(comp.discount_per_unit),
#                         'sub_total': float(comp.sub_total),
#                         'tax_percentage': float(comp.tax_percentage),
#                         'tax_amount': float(comp.tax_amount),
#                         'total': float(comp.total)
#                     } for comp in updated_components
#                 ],
#                 'created_components': [
#                     {
#                         'id': comp.id,
#                         'name': comp.name,
#                         'unit_quantity': comp.unit_quantity,
#                         'rate': float(comp.rate),
#                         'discount_per_unit': float(comp.discount_per_unit),
#                         'sub_total': float(comp.sub_total),
#                         'tax_percentage': float(comp.tax_percentage),
#                         'tax_amount': float(comp.tax_amount),
#                         'total': float(comp.total)
#                     } for comp in created_components
#                 ],
#                 'deleted_components': deleted_components
#             }
            
#             return JsonResponse(response_data, status=200)
            
#         except Exception as e:
#             return JsonResponse({
#                 'error': f'An unexpected error occurred: {str(e)}',
#                 'status': 'error'
#             }, status=500)
    
#     return JsonResponse({
#         'error': 'Method not allowed. Use PUT, PATCH, or POST.',
#         'status': 'error',
#         'allowed_methods': ['PUT', 'PATCH', 'POST']
#     }, status=405)


@csrf_exempt
@require_http_methods(["PUT", "PATCH", "POST"])
def update_quotation_components_json(request):
    """
    Update components for a specific quotation using JSON data
    """
    if request.method in ["PUT", "PATCH", "POST"]:
        try:
            try:
                data = json.loads(request.body)
            except json.JSONDecodeError:
                return JsonResponse({
                    'error': 'Invalid JSON data. Please check your request body.',
                    'status': 'error'
                }, status=400)
            
            quotation_id = data.get('quotation_id')
            
            if not quotation_id:
                return JsonResponse({
                    'error': 'quotation_id is required',
                    'status': 'error'
                }, status=400)
            
            try:
                quotation_id = int(quotation_id)
            except (ValueError, TypeError):
                return JsonResponse({
                    'error': 'quotation_id must be a valid integer',
                    'status': 'error'
                }, status=400)
            
            try:
                quotation = Quotation.objects.select_related('jobsheet').get(id=quotation_id)
            except Quotation.DoesNotExist:
                return JsonResponse({
                    'error': f'Quotation with id {quotation_id} not found',
                    'status': 'error'
                }, status=404)
            
            components_data = data.get('components', [])
            
            if not components_data:
                return JsonResponse({
                    'error': 'No components data provided. "components" array is required.',
                    'status': 'error'
                }, status=400)
            
            if not isinstance(components_data, list):
                return JsonResponse({
                    'error': 'components must be an array',
                    'status': 'error'
                }, status=400)
            
            updated_components = []
            created_components = []
            deleted_components = []
            
            old_grand_total = quotation.grand_total
            old_status = quotation.status
            

            job_sheet = quotation.jobsheet if hasattr(quotation, 'jobsheet') else None
            old_jobsheet_status = job_sheet.quotation_status if job_sheet else None
            
            existing_component_ids = list(quotation.component_charges.values_list('id', flat=True))
            updated_component_ids = []
            
            with transaction.atomic():
                for index, comp_data in enumerate(components_data):
                    if not comp_data.get('id') and not comp_data.get('name'):
                        return JsonResponse({
                            'error': f'Component at index {index} must have a name',
                            'status': 'error'
                        }, status=400)
                    
                    unit_quantity = Decimal(str(comp_data.get('unit_quantity', 1)))
                    rate = Decimal(str(comp_data.get('rate', 0)))
                    discount_per_unit = Decimal(str(comp_data.get('discount_per_unit', 0)))
                    tax_percentage = Decimal(str(comp_data.get('tax_percentage', 0)))
                    
                    if unit_quantity < 0:
                        return JsonResponse({
                            'error': f'unit_quantity cannot be negative for component at index {index}',
                            'status': 'error'
                        }, status=400)
                    
                    if rate < 0:
                        return JsonResponse({
                            'error': f'rate cannot be negative for component at index {index}',
                            'status': 'error'
                        }, status=400)
                    
                    sub_total = (rate - discount_per_unit) * unit_quantity
                    tax_amount = (sub_total * tax_percentage) / 100
                    total = sub_total + tax_amount
                    
                    component_id = comp_data.get('id')
                    
                    if component_id:
                        try:
                            component = QuotationComponentCharge.objects.get(
                                id=component_id, 
                                quotation=quotation
                            )
                            
                            component.name = comp_data.get('name', component.name)
                            component.batch = comp_data.get('batch', component.batch)
                            component.warranty = comp_data.get('warranty', component.warranty)
                            component.hsn_code = comp_data.get('hsn_code', component.hsn_code)
                            component.unit_quantity = unit_quantity
                            component.rate = rate
                            component.discount_per_unit = discount_per_unit
                            component.sub_total = sub_total
                            component.tax_percentage = tax_percentage
                            component.tax_amount = tax_amount
                            component.total = total
                            component.save()
                            
                            updated_components.append(component)
                            updated_component_ids.append(component.id)
                            
                        except QuotationComponentCharge.DoesNotExist:
                            return JsonResponse({
                                'error': f'Component with id {component_id} not found for this quotation',
                                'status': 'error'
                            }, status=404)
                    else:

                        component = QuotationComponentCharge.objects.create(
                            quotation=quotation,
                            rate_including_tax=False,
                            name=comp_data.get('name', ''),
                            batch=comp_data.get('batch', ''),
                            warranty=comp_data.get('warranty', ''),
                            hsn_code=comp_data.get('hsn_code', ''),
                            unit_quantity=unit_quantity,
                            rate=rate,
                            discount_per_unit=discount_per_unit,
                            sub_total=sub_total,
                            tax_name='GST',
                            tax_percentage=tax_percentage,
                            tax_amount=tax_amount,
                            total=total
                        )
                        created_components.append(component)
                        updated_component_ids.append(component.id)
                
                for comp_id in existing_component_ids:
                    if comp_id not in updated_component_ids:
                        try:
                            component = QuotationComponentCharge.objects.get(id=comp_id)
                            deleted_components.append({
                                'id': comp_id,
                                'name': component.name,
                                'deleted_at': timezone.now().isoformat()
                            })
                            component.delete()
                        except QuotationComponentCharge.DoesNotExist:
                            pass
                
                component_total = quotation.component_charges.aggregate(total=Sum('total'))['total'] or 0
                quotation.grand_total = component_total
                quotation.status = 'EDITED'
                quotation.save(update_fields=['grand_total', 'updated_at', 'status'])
                

                if job_sheet:
                    job_sheet.quotation_status = 'EDITED'
                    job_sheet.save(update_fields=['quotation_status', 'updated_at'])
                
                action_by = None
                if request.user and request.user.is_authenticated:
                    action_by = request.user
                

                remarks_parts = []
                
                if created_components:
                    remarks_parts.append(f"Added {len(created_components)} component(s): {', '.join([c.name for c in created_components])}")
                
                if updated_components:
                    remarks_parts.append(f"Updated {len(updated_components)} component(s): {', '.join([c.name for c in updated_components])}")
                
                if deleted_components:
                    remarks_parts.append(f"Deleted {len(deleted_components)} component(s): {', '.join([d['name'] for d in deleted_components])}")
                

                if abs(quotation.grand_total - old_grand_total) > 0.01:
                    remarks_parts.append(f"Grand total changed from ₹{old_grand_total:.2f} to ₹{quotation.grand_total:.2f}")
                

                if old_status != 'EDITED':
                    remarks_parts.append(f"Status changed from {old_status} to EDITED")
                
                remarks = " | ".join(remarks_parts) if remarks_parts else "Components updated"
                
                history = QuotationHistory.objects.create(
                    quotation=quotation,
                    action_by=action_by,
                    status='EDITED',
                    remarks=remarks
                )
                

            response_data = {
                'status': 'success',
                'message': 'Quotation components updated successfully',
                'quotation_id': quotation.id,
                'quotation_number': quotation.quotation_number,
                'quotation_status': quotation.status,
                'grand_total': float(quotation.grand_total),
                'jobsheet_info': {
                    'exists': job_sheet is not None,
                    'id': job_sheet.id if job_sheet else None,
                    'quotation_status': job_sheet.quotation_status if job_sheet else None,
                    'updated': job_sheet is not None
                } if job_sheet else None,
                'summary': {
                    'updated_components_count': len(updated_components),
                    'created_components_count': len(created_components),
                    'deleted_components_count': len(deleted_components)
                },
                'updated_components': [
                    {
                        'id': comp.id,
                        'name': comp.name,
                        'unit_quantity': float(comp.unit_quantity),
                        'rate': float(comp.rate),
                        'discount_per_unit': float(comp.discount_per_unit),
                        'sub_total': float(comp.sub_total),
                        'tax_percentage': float(comp.tax_percentage),
                        'tax_amount': float(comp.tax_amount),
                        'total': float(comp.total)
                    } for comp in updated_components
                ],
                'created_components': [
                    {
                        'id': comp.id,
                        'name': comp.name,
                        'unit_quantity': float(comp.unit_quantity),
                        'rate': float(comp.rate),
                        'discount_per_unit': float(comp.discount_per_unit),
                        'sub_total': float(comp.sub_total),
                        'tax_percentage': float(comp.tax_percentage),
                        'tax_amount': float(comp.tax_amount),
                        'total': float(comp.total)
                    } for comp in created_components
                ],
                'deleted_components': deleted_components,
                'history': {
                    'id': history.id,
                    'status': history.status,
                    'remarks': history.remarks,
                    'created_at': history.created_at.isoformat(),
                    'action_by': action_by.username if action_by else None
                }
            }
            
            return JsonResponse(response_data, status=200)
            
        except Exception as e:
            return JsonResponse({
                'error': f'An unexpected error occurred: {str(e)}',
                'status': 'error'
            }, status=500)
    
    return JsonResponse({
        'error': 'Method not allowed. Use PUT, PATCH, or POST.',
        'status': 'error',
        'allowed_methods': ['PUT', 'PATCH', 'POST']
    }, status=405)





@csrf_exempt
@require_http_methods(["GET", "POST"])
def fetch_quotation_components(request):
    """
    Fetch all quotation components data by quotation ID
    
    Request body (for POST) or query params (for GET):
    {
        "quotation_id": 123
    }
    """
    try:
        if request.method == "POST":
            try:
                data = json.loads(request.body)
            except json.JSONDecodeError:
                return JsonResponse({
                    'error': 'Invalid JSON data. Please check your request body.',
                    'status': 'error'
                }, status=400)
        else:  
            quotation_id = request.GET.get('quotation_id')
            data = {'quotation_id': quotation_id}
        

        quotation_id = data.get('quotation_id')
        
        if not quotation_id:
            return JsonResponse({
                'error': 'quotation_id is required',
                'status': 'error'
            }, status=400)
        
        try:
            quotation_id = int(quotation_id)
        except (ValueError, TypeError):
            return JsonResponse({
                'error': 'quotation_id must be a valid integer',
                'status': 'error'
            }, status=400)
        
        try:
            quotation = Quotation.objects.select_related('jobsheet').get(id=quotation_id)
        except Quotation.DoesNotExist:
            return JsonResponse({
                'error': f'Quotation with id {quotation_id} not found',
                'status': 'error'
            }, status=404)
        

        components = quotation.component_charges.all().order_by('id')
        

        components_total = components.aggregate(
            sub_total_sum=Sum('sub_total'),
            tax_amount_sum=Sum('tax_amount'),
            total_sum=Sum('total')
        )
        

        components_data = []
        for comp in components:
            components_data.append({
                'id': comp.id,
                'name': comp.name,
                'batch': comp.batch,
                'warranty': comp.warranty,
                'hsn_code': comp.hsn_code,
                'unit_quantity': float(comp.unit_quantity),
                'rate': float(comp.rate),
                'discount_per_unit': float(comp.discount_per_unit),
                'sub_total': float(comp.sub_total),
                'tax_name': comp.tax_name,
                'tax_percentage': float(comp.tax_percentage),
                'tax_amount': float(comp.tax_amount),
                'total': float(comp.total),
                'rate_including_tax': comp.rate_including_tax,
                'created_at': comp.created_at.isoformat() if comp.created_at else None,
                'updated_at': comp.updated_at.isoformat() if comp.updated_at else None,
            })
        
        response_data = {
            'status': 'success',
            'quotation_id': quotation.id,
            'quotation_number': quotation.quotation_number,
            'jobsheet_id': quotation.jobsheet.id if quotation.jobsheet else None,
            'quotation_status': quotation.status,
            'grand_total': float(quotation.grand_total),
            'components_count': components.count(),
            'summary': {
                'total_sub_total': float(components_total['sub_total_sum'] or 0),
                'total_tax_amount': float(components_total['tax_amount_sum'] or 0),
                'total_components_amount': float(components_total['total_sum'] or 0),
            },
            'components': components_data
        }
        
        return JsonResponse(response_data, status=200)
        
    except Exception as e:
        return JsonResponse({
            'error': f'An unexpected error occurred: {str(e)}',
            'status': 'error'
        }, status=500)