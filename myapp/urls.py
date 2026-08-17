from django.urls import path
from . import views

urlpatterns = [
    # ── Core ──────────────────────────────────
    path('', views.dashboard, name='dashboard'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('profile/', views.profile_view, name='profile'),
    path('change-password/', views.change_password_view, name='change_password'),


    # ── Products ──────────────────────────────
    path('products/', views.product_list, name='product_list'),
    path('products/add/', views.product_add, name='product_add'),
    path('products/edit/<int:pk>/', views.product_edit, name='product_edit'),
    path('products/delete/<int:pk>/', views.product_delete, name='product_delete'),
    path('products/stock-adjustment/', views.stock_adjustment, name='stock_adjustment'),
    path('products/stock-history/', views.stock_history, name='stock_history'),
    path('products/export-excel/', views.export_products_excel, name='export_products_excel'),
    path('products/import-excel/', views.import_products_excel, name='import_products_excel'),

    # ── Purchasing ────────────────────────────
    path('purchasing/suppliers/', views.supplier_list, name='supplier_list'),
    path('purchasing/suppliers/add/', views.supplier_add, name='supplier_add'),
    path('purchasing/suppliers/edit/<int:pk>/', views.supplier_edit, name='supplier_edit'),
    path('purchasing/new/', views.purchase_create, name='purchase_create'),
    path('purchasing/history/', views.purchase_list, name='purchase_list'),
    path('purchasing/details/<int:pk>/', views.purchase_detail, name='purchase_detail'),
    path('purchasing/export-excel/', views.export_purchases_excel, name='export_purchases_excel'),
    path('purchasing/import-excel/', views.import_purchases_excel, name='import_purchases_excel'),

    # ── Billing / POS ─────────────────────────
    path('billing/', views.pos_billing, name='pos_billing'),
    path('billing/checkout/', views.checkout, name='checkout'),
    path('billing/history/', views.bill_history, name='bill_history'),
    path('billing/invoice/<int:pk>/', views.invoice_detail, name='invoice_detail'),
    path('billing/invoice/<int:pk>/print/', views.invoice_print, name='invoice_print'),
    path('billing/invoice/<int:pk>/thermal/', views.invoice_thermal, name='invoice_thermal'),
    path('billing/api/product-search/', views.api_product_search, name='api_product_search'),

    # ── Reports ───────────────────────────────
    path('reports/', views.reports, name='reports'),
    path('reports/export/sales/csv/', views.export_sales_csv, name='export_sales_csv'),
    path('reports/export/sales/excel/', views.export_sales_excel, name='export_sales_excel'),

    # ── Settings ──────────────────────────────
    path('settings/shop/', views.shop_settings, name='shop_settings'),
]
