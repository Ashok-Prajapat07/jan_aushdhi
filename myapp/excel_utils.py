import datetime
from decimal import Decimal
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from django.utils import timezone
from .models import Product, Category, Supplier, Purchase, PurchaseItem


def export_all_products_excel():
    """Generates an openpyxl Workbook exporting ALL products from the database in importable format."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Products_Export"

    headers = [
        "Product Name*",
        "Category*",
        "Brand",
        "MRP*",
        "Purchase Price*",
        "Selling Price*",
        "Current Stock*",
        "Expiry Date (YYYY-MM-DD)*",
        "Batch No*",
        "HSN Code",
        "GST %",
        "Low Stock Threshold"
    ]

    ws.append(headers)

    products = Product.objects.all().select_related('category').order_by('name')

    if products.exists():
        for p in products:
            ws.append([
                p.name,
                p.category.name if p.category else "General",
                p.brand or "",
                float(p.mrp),
                float(p.purchase_price),
                float(p.selling_price),
                p.current_stock,
                p.expiry_date.strftime("%Y-%m-%d") if p.expiry_date else "",
                p.batch_no,
                p.hsn_code or "",
                float(p.gst_percent),
                p.low_stock_threshold
            ])
    else:
        sample_rows = [
            ["Paracetamol 650mg", "Tablet", "Jan Aushadhi", 20.00, 10.00, 15.00, 100, "2027-12-31", "BATCH101", "3004", 12.0, 10],
            ["Amoxicillin 500mg", "Capsule", "Cipla", 45.00, 25.00, 35.00, 50, "2026-11-20", "BATCH102", "3004", 12.0, 5],
        ]
        for row in sample_rows:
            ws.append(row)

    # Style Header Row
    header_fill = PatternFill(start_color="1E40AF", end_color="1E40AF", fill_type="solid")
    header_font = Font(name="Arial", size=11, bold=True, color="FFFFFF")

    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_num)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    ws.row_dimensions[1].height = 28

    # Auto-fit columns
    for col in ws.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        col_letter = get_column_letter(col[0].column)
        ws.column_dimensions[col_letter].width = max(max_len + 4, 15)

    return wb


def export_all_purchases_excel():
    """Generates an openpyxl Workbook exporting ALL purchase orders & items from database."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Purchases_Export"

    headers = [
        "Supplier Name*",
        "Supplier Phone",
        "Invoice No*",
        "Purchase Date (YYYY-MM-DD)*",
        "Payment Mode (CASH/UPI/CARD/NETBANKING)",
        "Product Name*",
        "Category*",
        "Brand",
        "Batch No*",
        "Expiry Date (YYYY-MM-DD)*",
        "Quantity*",
        "Purchase Price*",
        "MRP*",
        "Selling Price*",
        "HSN Code",
        "GST %"
    ]

    ws.append(headers)

    items = PurchaseItem.objects.all().select_related('purchase', 'purchase__supplier', 'product', 'product__category').order_by('-purchase__purchase_date')

    if items.exists():
        for item in items:
            p = item.purchase
            prod = item.product
            ws.append([
                p.supplier.name if p.supplier else "Supplier",
                p.supplier.phone if p.supplier else "",
                p.invoice_no,
                p.purchase_date.strftime("%Y-%m-%d") if p.purchase_date else "",
                p.payment_mode,
                prod.name if prod else "",
                prod.category.name if (prod and prod.category) else "General",
                prod.brand or "" if prod else "",
                prod.batch_no if prod else "",
                prod.expiry_date.strftime("%Y-%m-%d") if (prod and prod.expiry_date) else "",
                item.quantity,
                float(item.purchase_price),
                float(prod.mrp) if prod else float(item.purchase_price),
                float(prod.selling_price) if prod else float(item.purchase_price),
                prod.hsn_code or "" if prod else "",
                float(item.gst_percent)
            ])
    else:
        sample_rows = [
            ["MedLife Wholesale", "9876543210", "INV-2026-001", "2026-08-15", "CASH", "Paracetamol 650mg", "Tablet", "Jan Aushadhi", "B2026-A", "2028-06-30", 200, 8.50, 20.00, 15.00, "3004", 12.0],
            ["MedLife Wholesale", "9876543210", "INV-2026-001", "2026-08-15", "CASH", "Azithromycin 500mg", "Tablet", "Sun Pharma", "B2026-B", "2027-10-15", 50, 60.00, 120.00, 95.00, "3004", 12.0],
        ]
        for row in sample_rows:
            ws.append(row)

    # Style Header Row
    header_fill = PatternFill(start_color="0D9488", end_color="0D9488", fill_type="solid")
    header_font = Font(name="Arial", size=11, bold=True, color="FFFFFF")

    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_num)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    ws.row_dimensions[1].height = 28

    # Auto-fit columns
    for col in ws.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        col_letter = get_column_letter(col[0].column)
        ws.column_dimensions[col_letter].width = max(max_len + 4, 15)

    return wb


def parse_date(val):
    """Helper to parse dates from Excel (datetime, date, or string)."""
    if isinstance(val, (datetime.date, datetime.datetime)):
        return val if isinstance(val, datetime.date) else val.date()
    if not val:
        return timezone.now().date()
    val_str = str(val).strip()
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d", "%d.%m.%Y"):
        try:
            return datetime.datetime.strptime(val_str, fmt).date()
        except ValueError:
            pass
    return timezone.now().date()


def process_product_excel(uploaded_file):
    """Processes an uploaded Excel file to bulk create/update Products."""
    wb = openpyxl.load_workbook(uploaded_file, data_only=True)
    ws = wb.active

    created_count = 0
    updated_count = 0
    errors = []

    rows = list(ws.iter_rows(values_only=True))
    if not rows or len(rows) < 2:
        return 0, 0, ["The uploaded Excel file is empty or missing data rows."]

    header = [str(c or '').strip().lower() for c in rows[0]]

    def get_val(row_vals, possible_names, default=None):
        for name in possible_names:
            for idx, h in enumerate(header):
                if name in h:
                    val = row_vals[idx]
                    return val if val is not None else default
        return default

    for row_idx, row_vals in enumerate(rows[1:], start=2):
        if not any(row_vals):
            continue

        try:
            name = str(get_val(row_vals, ["product name", "name"], "")).strip()
            cat_name = str(get_val(row_vals, ["category"], "General")).strip()
            brand = str(get_val(row_vals, ["brand"], "")).strip()
            mrp = Decimal(str(get_val(row_vals, ["mrp"], 0)))
            purchase_price = Decimal(str(get_val(row_vals, ["purchase price"], 0)))
            selling_price = Decimal(str(get_val(row_vals, ["selling price"], 0)))
            current_stock = int(get_val(row_vals, ["current stock", "stock"], 0))
            expiry_val = get_val(row_vals, ["expiry date", "expiry"], None)
            expiry_date = parse_date(expiry_val)
            batch_no = str(get_val(row_vals, ["batch no", "batch"], "BATCH1")).strip()
            hsn_code = str(get_val(row_vals, ["hsn code", "hsn"], "")).strip()
            gst_percent = Decimal(str(get_val(row_vals, ["gst %", "gst"], 12.0)))
            low_stock_threshold = int(get_val(row_vals, ["low stock threshold", "threshold"], 10))

            if not name:
                errors.append(f"Row {row_idx}: Product Name is missing.")
                continue

            category, _ = Category.objects.get_or_create(name=cat_name or "General")

            product, created = Product.objects.get_or_create(
                name=name,
                batch_no=batch_no,
                defaults={
                    'category': category,
                    'brand': brand or None,
                    'mrp': mrp,
                    'purchase_price': purchase_price,
                    'selling_price': selling_price if selling_price > 0 else mrp,
                    'current_stock': current_stock,
                    'expiry_date': expiry_date,
                    'hsn_code': hsn_code or None,
                    'gst_percent': gst_percent,
                    'low_stock_threshold': low_stock_threshold,
                }
            )

            if created:
                created_count += 1
            else:
                product.category = category
                if brand:
                    product.brand = brand
                product.mrp = mrp
                product.purchase_price = purchase_price
                product.selling_price = selling_price if selling_price > 0 else mrp
                product.current_stock += current_stock
                product.expiry_date = expiry_date
                if hsn_code:
                    product.hsn_code = hsn_code
                product.gst_percent = gst_percent
                product.low_stock_threshold = low_stock_threshold
                product.save()
                updated_count += 1

        except Exception as e:
            errors.append(f"Row {row_idx}: Error processing row - {str(e)}")

    return created_count, updated_count, errors


def process_purchase_excel(uploaded_file):
    """Processes an uploaded Excel file to bulk create Purchase Orders and Purchase Items."""
    wb = openpyxl.load_workbook(uploaded_file, data_only=True)
    ws = wb.active

    purchases_created = 0
    items_created = 0
    errors = []

    rows = list(ws.iter_rows(values_only=True))
    if not rows or len(rows) < 2:
        return 0, 0, ["The uploaded Excel file is empty or missing data rows."]

    header = [str(c or '').strip().lower() for c in rows[0]]

    def get_val(row_vals, possible_names, default=None):
        for name in possible_names:
            for idx, h in enumerate(header):
                if name in h:
                    val = row_vals[idx]
                    return val if val is not None else default
        return default

    purchases_map = {}

    for row_idx, row_vals in enumerate(rows[1:], start=2):
        if not any(row_vals):
            continue

        try:
            supplier_name = str(get_val(row_vals, ["supplier name", "supplier"], "Default Supplier")).strip()
            supplier_phone = str(get_val(row_vals, ["supplier phone", "phone"], "0000000000")).strip()
            invoice_no = str(get_val(row_vals, ["invoice no", "invoice"], f"INV-{timezone.now().strftime('%Y%m%d%H%M%S')}")).strip()
            p_date_val = get_val(row_vals, ["purchase date", "date"], None)
            purchase_date = parse_date(p_date_val)
            pay_mode = str(get_val(row_vals, ["payment mode", "mode"], "CASH")).strip().upper()
            if pay_mode not in ['CASH', 'UPI', 'CARD', 'NETBANKING']:
                pay_mode = 'CASH'

            product_name = str(get_val(row_vals, ["product name", "product"], "")).strip()
            cat_name = str(get_val(row_vals, ["category"], "General")).strip()
            brand = str(get_val(row_vals, ["brand"], "")).strip()
            batch_no = str(get_val(row_vals, ["batch no", "batch"], "BATCH1")).strip()
            exp_val = get_val(row_vals, ["expiry date", "expiry"], None)
            expiry_date = parse_date(exp_val)
            quantity = int(get_val(row_vals, ["quantity", "qty"], 0))
            purchase_price = Decimal(str(get_val(row_vals, ["purchase price"], 0)))
            mrp = Decimal(str(get_val(row_vals, ["mrp"], 0)))
            selling_price = Decimal(str(get_val(row_vals, ["selling price"], 0)))
            hsn_code = str(get_val(row_vals, ["hsn code", "hsn"], "")).strip()
            gst_percent = Decimal(str(get_val(row_vals, ["gst %", "gst"], 12.0)))

            if not product_name:
                errors.append(f"Row {row_idx}: Product Name is required.")
                continue
            if quantity <= 0:
                errors.append(f"Row {row_idx}: Quantity must be greater than 0.")
                continue

            key = (supplier_name.lower(), invoice_no.lower())
            if key not in purchases_map:
                purchases_map[key] = {
                    'supplier_name': supplier_name,
                    'supplier_phone': supplier_phone,
                    'invoice_no': invoice_no,
                    'purchase_date': purchase_date,
                    'payment_mode': pay_mode,
                    'items': []
                }

            purchases_map[key]['items'].append({
                'row_idx': row_idx,
                'product_name': product_name,
                'category_name': cat_name,
                'brand': brand,
                'batch_no': batch_no,
                'expiry_date': expiry_date,
                'quantity': quantity,
                'purchase_price': purchase_price,
                'mrp': mrp,
                'selling_price': selling_price,
                'hsn_code': hsn_code,
                'gst_percent': gst_percent,
            })

        except Exception as e:
            errors.append(f"Row {row_idx}: Error parsing line - {str(e)}")

    for key, p_data in purchases_map.items():
        try:
            supplier, _ = Supplier.objects.get_or_create(
                name=p_data['supplier_name'],
                defaults={'phone': p_data['supplier_phone'], 'address': 'Imported via Excel'}
            )

            purchase = Purchase.objects.create(
                supplier=supplier,
                purchase_date=p_data['purchase_date'],
                invoice_no=p_data['invoice_no'],
                payment_mode=p_data['payment_mode'],
                status='COMPLETED',
                total_amount=Decimal(0)
            )

            total_inv_val = Decimal(0)

            for item_info in p_data['items']:
                cat, _ = Category.objects.get_or_create(name=item_info['category_name'] or "General")

                product, _ = Product.objects.get_or_create(
                    name=item_info['product_name'],
                    batch_no=item_info['batch_no'],
                    defaults={
                        'category': cat,
                        'brand': item_info['brand'] or None,
                        'mrp': item_info['mrp'],
                        'purchase_price': item_info['purchase_price'],
                        'selling_price': item_info['selling_price'] if item_info['selling_price'] > 0 else item_info['mrp'],
                        'current_stock': 0,
                        'expiry_date': item_info['expiry_date'],
                        'hsn_code': item_info['hsn_code'] or None,
                        'gst_percent': item_info['gst_percent'],
                    }
                )

                product.current_stock += item_info['quantity']
                product.purchase_price = item_info['purchase_price']
                if item_info['mrp'] > 0:
                    product.mrp = item_info['mrp']
                if item_info['selling_price'] > 0:
                    product.selling_price = item_info['selling_price']
                product.save()

                p_item = PurchaseItem.objects.create(
                    purchase=purchase,
                    product=product,
                    quantity=item_info['quantity'],
                    purchase_price=item_info['purchase_price'],
                    gst_percent=item_info['gst_percent']
                )

                total_inv_val += p_item.amount
                items_created += 1

            purchase.total_amount = total_inv_val
            purchase.save()
            purchases_created += 1

        except Exception as e:
            errors.append(f"Purchase Invoice {p_data['invoice_no']}: {str(e)}")

    return purchases_created, items_created, errors
