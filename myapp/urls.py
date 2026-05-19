from django.urls import path
from django.conf.urls.static import static
from django.conf import settings
from . views import *
from .utils.registrations_Api import *
from .utils.loginApi import *
from .utils.create_branch import *
from .utils.create_users import *
from .utils.deactivate_Api import *
from .utils.populate_customer_details import *
from .utils.jobsheet_create import *
from .utils.fetch_jobsheet_main import *
from .utils.pdf_generate_api import *

from .utils.initial_CheckInformation import *
from .utils.service_reports_populate import *

from .utils.service_spareparts_bill import *
from .utils.createquotationapi import *
from .utils.populate_quotationcomponent import *
from .utils.internal_remarks import *
from .utils.billing_Api import *
from .utils.edit_jobsheet import *
from .utils.editquotationscomponents import *
from .utils.filterations_internalremark import *




urlpatterns = [
    path('',login_credentials,name='logins'),
    path('forget_password',forget_password,name='forget_password'),
    path('registrations_page',registrations_page,name='registrations_page'),
    path('base',base,name='base'),   # base.html 
    path('jobsheet',jobsheet,name='jobsheet'),
    
    path('branch',branches,name='branch'),

    path('jobsheet_save_confirm',jobsheet_save_confirm,name='jobsheet_save_confirm'),

    # registrations api
    path('user_registration',user_registration,name='user_registration'),
    #login api
    path('login_user',login_user,name='login_user'),
    path('logout_user',logout_user,name='logout_user'),
    path('users',usersdetails,name='users'),

    #create branch
    path('create_branch_api',create_branch_api,name='create_branch_api'),
    path('get_branches_api',get_branches_api,name='get_branches_api'),
    path('update_branch_details', update_branch_details, name='update_branch_details'),

    #create user api
    path("create_user_api",create_user_api,name='create_user_api'),
    #fetch user details
    path('fetch_all_users',fetch_all_users,name='fetch_all_users'),
    # path('branchbase',branchbase,name='branchbase'),

    #activate functionality
    path('toggle_user_status/<int:user_id>/',toggle_user_status,name='toggle_user_status'),

    # populate user details for update single
    path('fetch_single_user/<int:user_id>/',fetch_single_user,name='fetch_single_user'),

    # update user details
    path('update_single_user/<int:user_id>/', update_single_user, name='update_single_user'),

    # service base
    path('service/list/',service_base,name='servicebase'),
    path('populate_branch/<int:branch_id>/',populate_branch_customer_details,name='populate_branch'),


    #create job sheet
    path('create_service_job_api',create_service_job_api,name='create_service_job_api'),
    path('jobsheetpage',jobsheetsection,name='jobsheetpage'),
    path('jobsheetpage-save',jobsheetconfirm,name='jobsheetconfirm'),
    # path('create_jobsheet_main',create_jobsheet_main,name='create_jobsheet_main'),
    path('Jobsheet-Search',create_jobsheet_main,name='Jobsheet-Search'),
    path('search_customers_api',search_customers_api,name='search_customers_api'),

    # new device
    path('add_product_api',add_product_to_existing_customer_api,name='add_product_api'),

    # fetch customer details & products

    path('get_customer_product_data_post_api',get_customer_product_data_post_api,name='get_customer_product_data_post_api'),


    path('api/branch-users/', BranchUsersAPIView.as_view(), name='branch-users-api'),


    path('get_all_products_api',get_all_products_api,name='get_all_products_api'),

    # log history 
    path('create_jobsheet_history',create_jobsheet_history,name='create_jobsheet_history'),
    # path('service_base_list',service_base_list,name='service_base_list'),

    # populate pdf details
    path('populate_details_pdf',populate_details_pdf,name='populate_details_pdf'),

    # open stage
    path('open-jobsheet',open_jobsheet,name='open-jobsheet'),
    

    # create quotations

    path('create-quotation',create_quotation,name='create_quotation'),

    # initial check
    path('update_initial_check', update_initial_check, name='update_initial_check'),
    path('open-jobsheet-update',open_jobsheet_update,name='open-jobsheet-update'),
    path('close-jobsheet-update',close_jobsheet_update,name='close-jobsheet-update'),

    # for service popup
    path('create-quotation-submit',create_quotation_submit,name='create_quotation_submit'),

    # create quotation
    path('create-quotation-confirm',create_quotation_confirm,name='create_quotation_confirm'),
    path('service-report',service_report,name='service_report'),

    # service reports populate api
    path('service_reports_populates',service_reports_populates,name='service_reports_populates'),

    # billing 
    path('open-jobsheet-billing',open_jobsheet_billing,name='open_jobsheet_billing'),
    path('api/job-sheet/<int:job_sheet_id>/spare-parts/', JobSheetSparePartsAPI.as_view(), name='job-sheet-spare-parts'),

    # quotation create api

    path('create_quotation_api',create_quotation_api,name='create_quotation_api'),

    # billing closed
    path('close-jobsheet-confirm-bill',close_jobsheet_confirm_bill,name='close_jobsheet_confirm_bill'),


    # fetch quotations details api

    path('get_quotation_api',get_quotation_api,name='get_quotation_api'),
    path('delivered-next',delivered_next,name='delivered_next'),

    # populate quotation data

    path('api/jobsheet/<int:jobsheet_id>/component-charges/', 
         JobSheetComponentChargesAPIView.as_view(), 
         name='jobsheet-component-charges'),


    # internal remarks api
    path('create_internal_remark',create_internal_remark,name='create_internal_remark'),
    path('api/job-sheet/<int:job_sheet_id>/remarks/', get_internal_remarks, name='get_internal_remarks'),

    path('edit-jobsheet',edit_jobsheet,name='edit_jobsheet'),

    # billing info
    path('create_billing',create_billing,name='create_billing'),
    path('get_branch_job_sheets_with_billing_api/', get_branch_job_sheets_with_billing_api, name='get_branch_job_sheets_with_billing_api'),
    path('quotations-history/',quotations_history,name='quotations-history'),
    path('edit_jobsheet_main',edit_jobsheet_main,name='edit_jobsheet_main'),


    path('jobsheet_printbutton_mail_step3',jobsheet_printbutton_mail_step3,name='jobsheet_printbutton_mail_step3'),
    path('edit-jobsheet-update',edit_jobsheet_update,name='edit_jobsheet_update'),
    path('create-quotatioButton-onmail-step2',create_quotation_step2,name='create-quotatioButton-onmail-step2'),
    path('jobsheet_create_page_mail',jobsheet_create_page_mail,name='jobsheet_create_page_mail'),
    path('jobsheet_create_phase3',jobsheet_create_phase3,name='jobsheet_create_phase3'),
    path('quotation_send_email_phase1',quotation_send_email_phase1,name='quotation_send_email_phase1'),
    # for send email quotation approval 
    path('quotation_for_approval', quotation_for_approval_email, name='quotation_for_approval'),
    # for approval api render data
    path('get_quotation_api_for_approval',get_quotation_api_for_approval,name='get_quotation_api_for_approval'),

    # approve quotations for customer
    path('approve_quotation',approve_quotation,name='approve_quotation'),
    path('reject_quotation',reject_quotation,name='reject_quotation'),

    path('update_quotation_components', update_quotation_components_json, name='update_quotation_components'),
    path('edit-quotation',edit_quotations,name='edit-quotation'),
    path('api/quotations/fetch-components/', fetch_quotation_components, name='fetch_quotation_components'),

    # closed jobsheet
    path('closed_jobsheet_sendmail',closed_jobsheet_sendmail,name='closed_jobsheet_sendmail'),

    # delivered jobsheet print
    path('delivered_jobsheet_print',delivered_jobsheet_print,name='delivered_jobsheet_print'),
    path('jobsheet/final-delivered/print/', final_delivered_jobsheet_print, name='final_delivered_jobsheet_print'),

    path('api/internal-remarks/', get_internal_remarks_by_jobsheet, name='internal_remarks'),

    path('trigger_client_account_email', trigger_client_account_email, name='trigger_client_account_email'),
    path('send_client_account',send_client_account_step2,name='send_client_account'),

    path(
        "branches_rest/<int:branch_id>/job-sheets/",
        BranchJobSheetsAPIViews.as_view(),
        name="branch-job-sheets_rest",
    ),
    path('service_base_rest_api',service_base_rest_api,name='service_base_rest_api')
 



    
    
    

    
]

urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)