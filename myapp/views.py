from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.core.paginator import Paginator
from django.contrib import messages
from django.http import FileResponse, HttpResponse, JsonResponse
from django.conf import settings
from django.db import transaction
from django.db.models import Sum, F, Count, Q
from django.utils import timezone
import os
import datetime
import json
import csv
from decimal import Decimal
from openpyxl import Workbook

from .models import (
    Category, Product, StockAdjustment,
    Supplier, Purchase, PurchaseItem,
    Sale, SaleItem, UserProfile, ShopProfile,
)
from .forms import CategoryForm, ProductForm, StockAdjustmentForm, SupplierForm, UserProfileForm, UserProfileImageForm, ShopProfileForm
from .excel_utils import (
    export_all_products_excel, export_all_purchases_excel,
    process_product_excel, process_purchase_excel
)


# ─────────────────────────────────────────────
# CORE / PWA
# ─────────────────────────────────────────────

def serve_manifest(request):
    path = os.path.join(settings.BASE_DIR, 'static', 'manifest.json')
    if os.path.exists(path):
        return FileResponse(open(path, 'rb'), content_type='application/json')
    return HttpResponse(status=404)


def serve_serviceworker(request):
    path = os.path.join(settings.BASE_DIR, 'static', 'serviceworker.js')
    if os.path.exists(path):
        return FileResponse(open(path, 'rb'), content_type='application/javascript')
    return HttpResponse(status=404)


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, f"Welcome back, {username}!")
            return redirect('dashboard')
        else:
            messages.error(request, "Invalid username or password.")

    return render(request, 'core/login.html')


def logout_view(request):
    logout(request)
    messages.info(request, "You have logged out successfully.")
    return redirect('login')


@login_required
def dashboard(request):
    today = timezone.now().date()
    start_of_month = today.replace(day=1)

    total_products = Product.objects.count()

    stock_value_query = Product.objects.aggregate(
        total_val=Sum(F('current_stock') * F('purchase_price'))
    )
    current_stock_value = stock_value_query['total_val'] or 0.0

    today_sales_query = Sale.objects.filter(sale_date__date=today).aggregate(total=Sum('grand_total'))
    today_sale = today_sales_query['total'] or 0.0

    monthly_sales_query = Sale.objects.filter(sale_date__date__gte=start_of_month).aggregate(total=Sum('grand_total'))
    monthly_sale = monthly_sales_query['total'] or 0.0

    low_stock_count = Product.objects.filter(current_stock__lte=F('low_stock_threshold')).count()

    near_expiry_count = 0
    for p in Product.objects.all():
        if p.is_near_expiry or p.is_expired:
            near_expiry_count += 1

    recent_transactions = Sale.objects.all().order_by('-sale_date')[:5]

    last_7_days = []
    daily_sales = []
    for i in range(6, -1, -1):
        day = today - datetime.timedelta(days=i)
        last_7_days.append(day.strftime('%d %b'))
        day_sales = Sale.objects.filter(sale_date__date=day).aggregate(total=Sum('grand_total'))['total'] or 0.0
        daily_sales.append(float(day_sales))

    top_selling_items = SaleItem.objects.values('product__name').annotate(
        total_qty=Sum('quantity')
    ).order_by('-total_qty')[:5]

    top_products_labels = [item['product__name'] for item in top_selling_items]
    top_products_data = [item['total_qty'] for item in top_selling_items]

    context = {
        'total_products': total_products,
        'current_stock_value': current_stock_value,
        'today_sale': today_sale,
        'monthly_sale': monthly_sale,
        'low_stock_count': low_stock_count,
        'near_expiry_count': near_expiry_count,
        'recent_transactions': recent_transactions,
        'last_7_days': last_7_days,
        'daily_sales': daily_sales,
        'top_products_labels': top_products_labels,
        'top_products_data': top_products_data,
    }
    return render(request, 'core/dashboard.html', context)


# ─────────────────────────────────────────────
# PRODUCTS
# ─────────────────────────────────────────────

@login_required
def product_list(request):
    query = request.GET.get('search', '')
    category_id = request.GET.get('category', '')
    filter_stock = request.GET.get('stock', '')
    filter_expiry = request.GET.get('expiry', '')

    products = Product.objects.all()

    if query:
        products = products.filter(
            Q(name__icontains=query) |
            Q(brand__icontains=query) |
            Q(batch_no__icontains=query) |
            Q(hsn_code__icontains=query)
        )

    if category_id:
        products = products.filter(category_id=category_id)

    if filter_stock == 'low':
        products = products.filter(current_stock__lte=F('low_stock_threshold'))

    today = timezone.now().date()
    if filter_expiry == 'near':
        products = products.filter(expiry_date__range=(today, today + datetime.timedelta(days=90)))
    elif filter_expiry == 'expired':
        products = products.filter(expiry_date__lt=today)

    categories = Category.objects.all()

    # Pagination: 10 items per page
    paginator = Paginator(products, 10)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)

    context = {
        'products': page_obj,
        'page_obj': page_obj,
        'categories': categories,
        'search_query': query,
        'selected_category': category_id,
        'selected_stock': filter_stock,
        'selected_expiry': filter_expiry,
    }

    if request.headers.get('HX-Request'):
        return render(request, 'products/partials/product_table.html', context)

    return render(request, 'products/product_list.html', context)



@login_required
def product_add(request):
    if request.method == 'POST':
        form = ProductForm(request.POST)
        if form.is_valid():
            product = form.save()
            messages.success(request, f"Product '{product.name}' added successfully.")
            return redirect('product_list')
        else:
            messages.error(request, "Failed to add product. Please correct the fields.")
    else:
        form = ProductForm()

    categories = Category.objects.all()
    category_form = CategoryForm()

    if request.method == 'POST' and request.headers.get('HX-Request') and 'inline_category' in request.POST:
        c_form = CategoryForm(request.POST)
        if c_form.is_valid():
            cat = c_form.save()
            return render(request, 'products/partials/category_option.html', {'category': cat})
        else:
            return HttpResponse(status=400)

    context = {
        'form': form,
        'category_form': category_form,
        'categories': categories,
        'title': 'Add New Medicine Product'
    }
    return render(request, 'products/product_form.html', context)


@login_required
def product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        form = ProductForm(request.POST, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, f"Product '{product.name}' updated successfully.")
            return redirect('product_list')
        else:
            messages.error(request, "Failed to update product. Please correct the fields.")
    else:
        form = ProductForm(instance=product)

    context = {
        'form': form,
        'product': product,
        'title': f'Edit Product: {product.name}'
    }
    return render(request, 'products/product_form.html', context)


@login_required
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        name = product.name
        product.delete()
        messages.warning(request, f"Product '{name}' was deleted.")
        return redirect('product_list')
    return render(request, 'products/product_confirm_delete.html', {'product': product})


@login_required
def stock_adjustment(request):
    categories = Category.objects.all()
    search_query = request.GET.get('search', '')
    category_id = request.GET.get('category', '')

    products = Product.objects.all().order_by('name')

    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(brand__icontains=search_query) |
            Q(batch_no__icontains=search_query)
        )
    if category_id:
        products = products.filter(category_id=category_id)

    if request.method == 'POST':
        product_ids = request.POST.getlist('product_ids')
        adjustments_to_apply = []
        errors = []

        for pid in product_ids:
            adj_type = request.POST.get(f'type_{pid}')
            qty_str = request.POST.get(f'qty_{pid}')
            reason = request.POST.get(f'reason_{pid}', '').strip()

            if adj_type in ['ADD', 'SUBTRACT']:
                if not qty_str:
                    continue  # Skip if quantity is empty
                try:
                    qty = int(qty_str)
                    if qty <= 0:
                        continue  # Skip invalid quantities
                except ValueError:
                    continue  # Skip non-integer values

                try:
                    product = Product.objects.get(pk=pid)
                except Product.DoesNotExist:
                    continue

                if adj_type == 'SUBTRACT' and product.current_stock < qty:
                    errors.append(f"Error for '{product.name}': Cannot subtract {qty} units from current stock of {product.current_stock}.")
                else:
                    adjustments_to_apply.append({
                        'product': product,
                        'type': adj_type,
                        'qty': qty,
                        'reason': reason or ("Bulk Correction" if adj_type == 'ADD' else "Bulk Correction/Damage")
                    })

        if errors:
            for err in errors:
                messages.error(request, err)
        elif adjustments_to_apply:
            try:
                with transaction.atomic():
                    for adj in adjustments_to_apply:
                        prod = adj['product']
                        qty = adj['qty']
                        adj_type = adj['type']
                        reason = adj['reason']

                        if adj_type == 'ADD':
                            prod.current_stock += qty
                        elif adj_type == 'SUBTRACT':
                            prod.current_stock -= qty
                        prod.save()

                        StockAdjustment.objects.create(
                            product=prod,
                            adjustment_type=adj_type,
                            quantity=qty,
                            reason=reason
                        )
                messages.success(request, f"Successfully adjusted stock for {len(adjustments_to_apply)} product(s).")
                return redirect('stock_history')
            except Exception as e:
                messages.error(request, f"Failed to apply adjustments: {str(e)}")
        else:
            messages.info(request, "No stock adjustments were made.")

    context = {
        'products': products,
        'categories': categories,
        'search_query': search_query,
        'selected_category': category_id,
    }
    return render(request, 'products/stock_adjustment.html', context)


@login_required
def stock_history(request):
    adjustments = StockAdjustment.objects.all().order_by('-created_at')
    return render(request, 'products/stock_history.html', {'adjustments': adjustments})


# ─────────────────────────────────────────────
# PURCHASING
# ─────────────────────────────────────────────

@login_required
def supplier_list(request):
    query = request.GET.get('search', '')
    if query:
        suppliers = Supplier.objects.filter(name__icontains=query) | Supplier.objects.filter(phone__icontains=query)
    else:
        suppliers = Supplier.objects.all()
    return render(request, 'purchasing/supplier_list.html', {'suppliers': suppliers, 'search_query': query})


@login_required
def supplier_add(request):
    if request.method == 'POST':
        form = SupplierForm(request.POST)
        if form.is_valid():
            supplier = form.save()
            messages.success(request, f"Supplier '{supplier.name}' registered successfully.")
            return redirect('supplier_list')
        else:
            messages.error(request, "Failed to register supplier. Check fields.")
    else:
        form = SupplierForm()
    return render(request, 'purchasing/supplier_form.html', {'form': form, 'title': 'Register Supplier'})


@login_required
def supplier_edit(request, pk):
    supplier = get_object_or_404(Supplier, pk=pk)
    if request.method == 'POST':
        form = SupplierForm(request.POST, instance=supplier)
        if form.is_valid():
            form.save()
            messages.success(request, f"Supplier '{supplier.name}' updated successfully.")
            return redirect('supplier_list')
        else:
            messages.error(request, "Failed to update supplier.")
    else:
        form = SupplierForm(instance=supplier)
    return render(request, 'purchasing/supplier_form.html', {'form': form, 'title': f'Edit Supplier: {supplier.name}'})


@login_required
def purchase_list(request):
    purchases = Purchase.objects.all().prefetch_related('supplier')
    paginator = Paginator(purchases, 15)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    return render(request, 'purchasing/purchase_list.html', {'purchases': page_obj, 'page_obj': page_obj})


@login_required
def purchase_detail(request, pk):
    purchase = get_object_or_404(Purchase, pk=pk)
    return render(request, 'purchasing/purchase_detail.html', {'purchase': purchase})


@login_required
def purchase_create(request):
    if request.method == 'POST':
        supplier_id = request.POST.get('supplier')
        purchase_date = request.POST.get('purchase_date')
        invoice_no = request.POST.get('invoice_no')
        payment_mode = request.POST.get('payment_mode')
        status = request.POST.get('status')

        product_ids = request.POST.getlist('product_id[]')
        quantities = request.POST.getlist('quantity[]')
        purchase_prices = request.POST.getlist('purchase_price[]')
        gsts = request.POST.getlist('gst[]')

        if not supplier_id or not invoice_no or not product_ids:
            messages.error(request, "Error: Supplier, Invoice Number, and at least one Product are required.")
            return redirect('purchase_create')

        try:
            with transaction.atomic():
                supplier = Supplier.objects.get(pk=supplier_id)
                purchase = Purchase.objects.create(
                    supplier=supplier,
                    purchase_date=purchase_date,
                    invoice_no=invoice_no,
                    payment_mode=payment_mode,
                    status=status,
                    total_amount=0.0
                )

                total_purchase_amount = 0.0

                for i in range(len(product_ids)):
                    prod_id = product_ids[i]
                    qty = int(quantities[i])
                    price = float(purchase_prices[i])
                    gst = float(gsts[i])

                    product = Product.objects.get(pk=prod_id)

                    item = PurchaseItem(
                        purchase=purchase,
                        product=product,
                        quantity=qty,
                        purchase_price=price,
                        gst_percent=gst
                    )
                    item.save()
                    total_purchase_amount += float(item.amount)

                    if status == 'COMPLETED':
                        product.current_stock += qty
                        product.purchase_price = price
                        product.save()

                purchase.total_amount = total_purchase_amount
                purchase.save()

            messages.success(request, f"Purchase Invoice '{invoice_no}' registered successfully.")
            return redirect('purchase_list')

        except Exception as e:
            messages.error(request, f"Failed to register purchase: {str(e)}")
            return redirect('purchase_create')

    suppliers = Supplier.objects.all()
    products = Product.objects.all()
    today = timezone.now().date().strftime('%Y-%m-%d')

    context = {
        'suppliers': suppliers,
        'products': products,
        'today': today,
    }
    return render(request, 'purchasing/purchase_form.html', context)


# ─────────────────────────────────────────────
# BILLING / POS
# ─────────────────────────────────────────────

@login_required
def pos_billing(request):
    products = Product.objects.filter(current_stock__gt=0)
    categories = Category.objects.all()

    context = {
        'products': products[:12],
        'categories': categories,
    }
    return render(request, 'billing/pos.html', context)


@login_required
def api_product_search(request):
    query = request.GET.get('query', '')
    category_id = request.GET.get('category', '')

    products = Product.objects.filter(current_stock__gt=0)

    if category_id:
        products = products.filter(category_id=category_id)

    if query:
        products = products.filter(
            Q(name__icontains=query) |
            Q(batch_no__icontains=query) |
            Q(brand__icontains=query) |
            Q(hsn_code__icontains=query)
        )

    return render(request, 'billing/partials/pos_product_grid.html', {'products': products[:20]})


@login_required
def checkout(request):
    if request.method == 'POST':
        customer_name = request.POST.get('customer_name', 'Counter Customer')
        customer_phone = request.POST.get('customer_phone', '')
        doctor_name = request.POST.get('doctor_name', '').strip() or None
        prescription_no = request.POST.get('prescription_no', '').strip() or None
        payment_mode = request.POST.get('payment_mode', 'CASH')

        discount_percent = Decimal(request.POST.get('discount_percent', '0.0') or '0.0')
        discount_flat = Decimal(request.POST.get('discount_flat', '0.0') or '0.0')

        cash_paid = Decimal(request.POST.get('cash_paid', '0.0') or '0.0')
        upi_paid = Decimal(request.POST.get('upi_paid', '0.0') or '0.0')
        card_paid = Decimal(request.POST.get('card_paid', '0.0') or '0.0')
        change_returned = Decimal(request.POST.get('change_returned', '0.0') or '0.0')

        cart_data_raw = request.POST.get('cart_data')

        if not cart_data_raw:
            messages.error(request, "Cart is empty.")
            return redirect('pos_billing')

        try:
            cart_items = json.loads(cart_data_raw)
            if not cart_items:
                messages.error(request, "Cart is empty.")
                return redirect('pos_billing')

            with transaction.atomic():
                subtotal = Decimal('0.00')
                total_gst = Decimal('0.00')
                items_to_save = []

                for item in cart_items:
                    prod_id = item['id']
                    qty = int(item['qty'])

                    product = Product.objects.select_for_update().get(pk=prod_id)

                    if product.current_stock < qty:
                        raise ValueError(f"Insufficient stock for '{product.name}'. Available: {product.current_stock}, Requested: {qty}")

                    mrp = product.mrp
                    selling_price = product.selling_price
                    gst_percent = product.gst_percent

                    row_base = selling_price * qty
                    row_gst = row_base * (gst_percent / 100)
                    row_total = row_base + row_gst

                    subtotal += row_base
                    total_gst += row_gst

                    product.current_stock -= qty
                    product.save()

                    sale_item = SaleItem(
                        product=product,
                        quantity=qty,
                        mrp=mrp,
                        selling_price=selling_price,
                        gst_percent=gst_percent,
                        gst_amount=row_gst,
                        total_amount=row_total
                    )
                    items_to_save.append(sale_item)

                temp_total = subtotal + total_gst
                disc_amt = Decimal('0.00')
                if discount_percent > 0:
                    disc_amt += temp_total * (discount_percent / 100)
                if discount_flat > 0:
                    disc_amt += discount_flat

                grand_total = temp_total - disc_amt
                if grand_total < 0:
                    grand_total = Decimal('0.00')

                sale = Sale.objects.create(
                    customer_name=customer_name,
                    customer_phone=customer_phone,
                    doctor_name=doctor_name,
                    prescription_no=prescription_no,
                    subtotal=subtotal,
                    discount_percent=discount_percent,
                    discount_flat=discount_flat,
                    gst_amount=total_gst,
                    grand_total=grand_total,
                    payment_mode=payment_mode,
                    cash_paid=cash_paid,
                    upi_paid=upi_paid,
                    card_paid=card_paid,
                    change_returned=change_returned,
                    user=request.user
                )

                for sale_item in items_to_save:
                    sale_item.sale = sale
                    sale_item.save()

            messages.success(request, f"Bill #{sale.bill_no} generated successfully.")
            return redirect('invoice_detail', pk=sale.pk)

        except ValueError as ve:
            messages.error(request, str(ve))
            return redirect('pos_billing')
        except Exception as e:
            messages.error(request, f"Checkout failed: {str(e)}")
            return redirect('pos_billing')

    return redirect('pos_billing')


@login_required
def bill_history(request):
    sales = Sale.objects.all().order_by('-sale_date')
    paginator = Paginator(sales, 15)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    return render(request, 'billing/bill_history.html', {'sales': page_obj, 'page_obj': page_obj})


@login_required
def invoice_detail(request, pk):
    sale = get_object_or_404(Sale, pk=pk)
    return render(request, 'billing/invoice_detail.html', {'sale': sale})


@login_required
def invoice_print(request, pk):
    sale = get_object_or_404(Sale, pk=pk)
    shop = ShopProfile.get_solo()
    return render(request, 'billing/invoice_print.html', {'sale': sale, 'shop': shop})


@login_required
def invoice_thermal(request, pk):
    sale = get_object_or_404(Sale, pk=pk)
    return render(request, 'billing/invoice_thermal.html', {'sale': sale})


# ─────────────────────────────────────────────
# REPORTS
# ─────────────────────────────────────────────

def get_filtered_sales(start_date, end_date):
    sales = Sale.objects.all()
    if start_date:
        sales = sales.filter(sale_date__date__gte=start_date)
    if end_date:
        sales = sales.filter(sale_date__date__lte=end_date)
    return sales


@login_required
def reports(request):
    filter_range = request.GET.get('range', 'this_month')
    start_date_str = request.GET.get('start_date', '')
    end_date_str = request.GET.get('end_date', '')

    today = timezone.now().date()
    start_date = None
    end_date = today

    if filter_range == 'today':
        start_date = today
    elif filter_range == 'yesterday':
        start_date = today - datetime.timedelta(days=1)
        end_date = start_date
    elif filter_range == 'this_week':
        start_date = today - datetime.timedelta(days=today.weekday())
    elif filter_range == 'last_week':
        start_date = today - datetime.timedelta(days=today.weekday() + 7)
        end_date = start_date + datetime.timedelta(days=6)
    elif filter_range == 'this_month':
        start_date = today.replace(day=1)
    elif filter_range == 'last_6_months':
        start_date = today - datetime.timedelta(days=180)
    elif filter_range == 'this_year':
        start_date = today.replace(month=1, day=1)
    elif filter_range == 'custom':
        if start_date_str:
            start_date = datetime.datetime.strptime(start_date_str, '%Y-%m-%d').date()
        if end_date_str:
            end_date = datetime.datetime.strptime(end_date_str, '%Y-%m-%d').date()

    sales = get_filtered_sales(start_date, end_date)

    total_sales_count = sales.count()
    overall_revenue = sales.aggregate(total=Sum('grand_total'))['total'] or Decimal('0.00')
    overall_gst = sales.aggregate(total=Sum('gst_amount'))['total'] or Decimal('0.00')
    overall_discount = sales.aggregate(
        total_percent=Sum(F('subtotal') * F('discount_percent') / 100),
        total_flat=Sum('discount_flat')
    )
    total_discount = (overall_discount['total_percent'] or Decimal('0.00')) + (overall_discount['total_flat'] or Decimal('0.00'))

    sale_ids = sales.values_list('id', flat=True)
    sold_items = SaleItem.objects.filter(sale_id__in=sale_ids)

    cogs_query = sold_items.aggregate(
        total_cost=Sum(F('quantity') * F('product__purchase_price'))
    )
    total_cogs = cogs_query['total_cost'] or Decimal('0.00')

    net_profit = overall_revenue - total_cogs

    top_selling_products = sold_items.values('product__name', 'product__batch_no').annotate(
        total_qty=Sum('quantity'),
        total_revenue=Sum('total_amount')
    ).order_by('-total_qty')[:10]

    slow_selling_products = sold_items.values('product__name', 'product__batch_no').annotate(
        total_qty=Sum('quantity'),
        total_revenue=Sum('total_amount')
    ).order_by('total_qty')[:10]

    payment_mode_distribution = sales.values('payment_mode').annotate(
        count=Count('id'),
        total=Sum('grand_total')
    )
    payment_labels = [item['payment_mode'] for item in payment_mode_distribution]
    payment_totals = [float(item['total']) for item in payment_mode_distribution]

    context = {
        'filter_range': filter_range,
        'start_date': start_date.strftime('%Y-%m-%d') if start_date else '',
        'end_date': end_date.strftime('%Y-%m-%d') if end_date else '',
        'total_sales_count': total_sales_count,
        'overall_revenue': overall_revenue,
        'overall_gst': overall_gst,
        'total_discount': total_discount,
        'total_cogs': total_cogs,
        'net_profit': net_profit,
        'top_selling_products': top_selling_products,
        'slow_selling_products': slow_selling_products,
        'payment_labels': payment_labels,
        'payment_totals': payment_totals,
    }
    return render(request, 'reports/reports.html', context)


@login_required
def export_sales_csv(request):
    start_date_str = request.GET.get('start_date', '')
    end_date_str = request.GET.get('end_date', '')

    start_date = None
    end_date = None

    if start_date_str:
        start_date = datetime.datetime.strptime(start_date_str, '%Y-%m-%d').date()
    if end_date_str:
        end_date = datetime.datetime.strptime(end_date_str, '%Y-%m-%d').date()

    sales = get_filtered_sales(start_date, end_date)

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="sales_report_{timezone.now().date()}.csv"'

    writer = csv.writer(response)
    writer.writerow(['Bill No', 'Date', 'Customer Name', 'Customer Phone', 'Subtotal', 'GST Amount', 'Discount Flat', 'Discount %', 'Grand Total', 'Payment Mode', 'User'])

    for s in sales:
        writer.writerow([
            s.bill_no,
            s.sale_date.strftime('%Y-%m-%d %H:%M'),
            s.customer_name,
            s.customer_phone or 'N/A',
            s.subtotal,
            s.gst_amount,
            s.discount_flat,
            s.discount_percent,
            s.grand_total,
            s.get_payment_mode_display(),
            s.user.username
        ])

    return response


@login_required
def export_sales_excel(request):
    start_date_str = request.GET.get('start_date', '')
    end_date_str = request.GET.get('end_date', '')

    start_date = None
    end_date = None

    if start_date_str:
        start_date = datetime.datetime.strptime(start_date_str, '%Y-%m-%d').date()
    if end_date_str:
        end_date = datetime.datetime.strptime(end_date_str, '%Y-%m-%d').date()

    sales = get_filtered_sales(start_date, end_date)

    wb = Workbook()
    ws = wb.active
    ws.title = "Sales Report"

    headers = ['Bill No', 'Date', 'Customer Name', 'Customer Phone', 'Subtotal', 'GST Amount', 'Discount Flat', 'Discount %', 'Grand Total', 'Payment Mode', 'User']
    ws.append(headers)

    for s in sales:
        ws.append([
            s.bill_no,
            s.sale_date.strftime('%Y-%m-%d %H:%M'),
            s.customer_name,
            s.customer_phone or 'N/A',
            float(s.subtotal),
            float(s.gst_amount),
            float(s.discount_flat),
            float(s.discount_percent),
            float(s.grand_total),
            s.get_payment_mode_display(),
            s.user.username
        ])

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="sales_report_{timezone.now().date()}.xlsx"'

    wb.save(response)
    return response


# ─────────────────────────────────────────────
# USER / PROFILE VIEWS
# ─────────────────────────────────────────────

@login_required
def profile_view(request):
    profile, created = UserProfile.objects.get_or_create(user=request.user)
    
    # Handle avatar removal
    if request.GET.get('remove_avatar') == '1':
        if profile.avatar:
            profile.avatar.delete(save=True)
            messages.success(request, "Your profile picture has been removed.")
        return redirect('profile')
    
    if request.method == 'POST':
        if 'avatar' in request.FILES:
            img_form = UserProfileImageForm(request.POST, request.FILES, instance=profile)
            if img_form.is_valid():
                img_form.save()
                messages.success(request, "Your profile picture has been updated.")
                return redirect('profile')
            else:
                messages.error(request, "Failed to update profile picture.")
        else:
            form = UserProfileForm(request.POST, instance=request.user)
            if form.is_valid():
                form.save()
                messages.success(request, "Your profile details have been updated successfully.")
                return redirect('profile')
            else:
                messages.error(request, "Failed to update profile. Please check the fields.")
    else:
        form = UserProfileForm(instance=request.user)
    
    img_form = UserProfileImageForm(instance=profile)
    
    return render(request, 'core/profile.html', {
        'form': form,
        'img_form': img_form,
        'profile': profile
    })



@login_required
def change_password_view(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, "Your password was successfully updated!")
            return redirect('dashboard')
        else:
            messages.error(request, "Please correct the error below.")
    else:
        form = PasswordChangeForm(request.user)
    
    for field in form.fields.values():
        field.widget.attrs.update({'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-transparent text-sm'})
        
    return render(request, 'core/change_password.html', {'form': form})


@login_required
def shop_settings(request):
    shop = ShopProfile.get_solo()
    if request.method == 'POST':
        form = ShopProfileForm(request.POST, instance=shop)
        if form.is_valid():
            form.save()
            messages.success(request, "Shop profile updated successfully.")
            return redirect('shop_settings')
        else:
            messages.error(request, "Failed to update. Please check fields.")
    else:
        form = ShopProfileForm(instance=shop)
    return render(request, 'core/shop_settings.html', {'form': form, 'shop': shop})


# ─────────────────────────────────────────────
# EXCEL TEMPLATE DOWNLOAD & BULK IMPORT VIEWS
# ─────────────────────────────────────────────

@login_required
def export_products_excel(request):
    """HttpResponse serving Excel export of all Products."""
    wb = export_all_products_excel()
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="Products_Export.xlsx"'
    wb.save(response)
    return response


@login_required
def import_products_excel(request):
    """Handles POST upload of Product Excel file."""
    if request.method == 'POST':
        excel_file = request.FILES.get('excel_file')
        if not excel_file:
            messages.error(request, "Please select an Excel file (.xlsx) to upload.")
            return redirect('product_list')

        if not excel_file.name.endswith(('.xlsx', '.xls')):
            messages.error(request, "Invalid file format. Please upload a valid .xlsx Excel file.")
            return redirect('product_list')

        try:
            created, updated, errors = process_product_excel(excel_file)
            if created > 0 or updated > 0:
                messages.success(
                    request,
                    f"Excel Import Successful! {created} new products created, {updated} existing products updated."
                )
            if errors:
                for err in errors[:5]:
                    messages.warning(request, err)
                if len(errors) > 5:
                    messages.warning(request, f"And {len(errors) - 5} more row warnings.")
        except Exception as e:
            messages.error(request, f"Failed to process Excel file: {str(e)}")

    return redirect('product_list')


@login_required
def export_purchases_excel(request):
    """HttpResponse serving Excel export of all Purchase Orders."""
    wb = export_all_purchases_excel()
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="Purchases_Export.xlsx"'
    wb.save(response)
    return response


@login_required
def import_purchases_excel(request):
    """Handles POST upload of Purchase Order Excel file."""
    if request.method == 'POST':
        excel_file = request.FILES.get('excel_file')
        if not excel_file:
            messages.error(request, "Please select an Excel file (.xlsx) to upload.")
            return redirect('purchase_list')

        if not excel_file.name.endswith(('.xlsx', '.xls')):
            messages.error(request, "Invalid file format. Please upload a valid .xlsx Excel file.")
            return redirect('purchase_list')

        try:
            p_created, items_created, errors = process_purchase_excel(excel_file)
            if p_created > 0:
                messages.success(
                    request,
                    f"Excel Import Successful! {p_created} Purchase Invoices created with {items_created} items added to stock."
                )
            if errors:
                for err in errors[:5]:
                    messages.warning(request, err)
                if len(errors) > 5:
                    messages.warning(request, f"And {len(errors) - 5} more row warnings.")
        except Exception as e:
            messages.error(request, f"Failed to process Excel file: {str(e)}")

    return redirect('purchase_list')
