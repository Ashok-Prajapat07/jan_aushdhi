"""
Demo data seeder for Jan Aushdhi POS.
Run: python manage.py seed_demo
"""
import random
import datetime
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone

from myapp.models import (
    Category, Product, StockAdjustment,
    Supplier, Purchase, PurchaseItem,
    Sale, SaleItem,
)


# ── Realistic Jan Aushdhi medicine data ─────────────────────────
CATEGORIES = [
    ("Tablets", "Oral solid dosage form - tablets"),
    ("Capsules", "Oral solid dosage form - capsules"),
    ("Syrups & Suspensions", "Liquid oral medicines"),
    ("Injections", "Parenteral dosage forms"),
    ("Ointments & Creams", "Topical applications"),
    ("Eye / Ear Drops", "Ophthalmic and otic preparations"),
    ("Vitamins & Supplements", "Nutritional supplements"),
]

SUPPLIERS = [
    {"name": "Bharat Pharma Distributors", "phone": "9812345678", "email": "bharat@pharma.in",
     "address": "Plot 12, Sector 5, New Delhi - 110001", "gstin": "07AABCB1234A1Z5"},
    {"name": "Janaushadhi Kendr Supplies", "phone": "9887654321", "email": "supplies@jk.co.in",
     "address": "Shop 3, Gandhi Road, Mumbai - 400001", "gstin": "27AABCJ5678B2Z1"},
    {"name": "Shree Medicals Wholesale", "phone": "9765432109", "email": "shree@medwhole.in",
     "address": "Near Civil Hospital, Jaipur - 302001", "gstin": "08AABCS9012C3Z7"},
]

# (name, category_index, brand, mrp, purchase_price, selling_price, stock, batch, hsn, gst%)
PRODUCTS = [
    # Tablets
    ("Paracetamol 500mg Strip/10", 0, "Jan Aushadhi", 11.50, 4.20, 9.00, 480, "PCT2024A", "30049099", 12.0),
    ("Metformin 500mg Strip/10", 0, "Jan Aushadhi", 18.00, 6.50, 14.00, 320, "MET2024B", "30049011", 12.0),
    ("Atorvastatin 10mg Strip/10", 0, "Jan Aushadhi", 22.00, 8.00, 18.00, 250, "ATO2024C", "30049099", 12.0),
    ("Amlodipine 5mg Strip/10", 0, "Jan Aushadhi", 15.00, 5.00, 12.00, 300, "AML2024D", "30049099", 12.0),
    ("Azithromycin 500mg Strip/3", 0, "Jan Aushadhi", 45.00, 18.00, 38.00, 180, "AZI2024E", "30041090", 12.0),
    ("Ciprofloxacin 500mg Strip/10", 0, "Jan Aushadhi", 35.00, 12.00, 28.00, 200, "CIP2024F", "30041090", 12.0),
    ("Cetirizine 10mg Strip/10", 0, "Jan Aushadhi", 12.00, 4.00, 9.50, 350, "CET2024G", "30049099", 12.0),
    ("Ibuprofen 400mg Strip/10", 0, "Jan Aushadhi", 20.00, 7.00, 16.00, 280, "IBU2024H", "30049099", 12.0),
    ("Pantoprazole 40mg Strip/10", 0, "Jan Aushadhi", 28.00, 9.50, 22.00, 260, "PAN2024I", "30049099", 12.0),
    ("Ondansetron 4mg Strip/10", 0, "Jan Aushadhi", 32.00, 11.00, 26.00, 150, "OND2024J", "30049099", 12.0),
    ("Glimepiride 1mg Strip/10", 0, "Jan Aushadhi", 25.00, 9.00, 20.00, 200, "GLI2024K", "30049011", 12.0),
    ("Losartan 50mg Strip/10", 0, "Jan Aushadhi", 30.00, 10.50, 24.00, 220, "LOS2024L", "30049099", 12.0),
    # Capsules
    ("Amoxicillin 500mg Cap/10", 1, "Jan Aushadhi", 38.00, 14.00, 30.00, 200, "AMX2024M", "30041090", 12.0),
    ("Omeprazole 20mg Cap/10", 1, "Jan Aushadhi", 24.00, 8.50, 19.00, 300, "OME2024N", "30049099", 12.0),
    ("Rabeprazole 20mg Cap/10", 1, "Jan Aushadhi", 26.00, 9.00, 21.00, 240, "RAB2024O", "30049099", 12.0),
    # Syrups
    ("Paracetamol Syrup 60ml", 2, "Jan Aushadhi", 22.00, 8.00, 18.00, 120, "PSYR2024A", "30049099", 12.0),
    ("Amoxicillin Dry Syrup 30ml", 2, "Jan Aushadhi", 55.00, 22.00, 45.00, 80, "ASYR2024B", "30041090", 12.0),
    ("Cetirizine Syrup 60ml", 2, "Jan Aushadhi", 28.00, 10.00, 23.00, 90, "CSYR2024C", "30049099", 12.0),
    # Injections
    ("Diclofenac Sodium Inj 3ml", 3, "Jan Aushadhi", 15.00, 5.50, 12.00, 60, "DCF2024A", "30049099", 5.0),
    ("Ondansetron Inj 2ml", 3, "Jan Aushadhi", 25.00, 9.00, 20.00, 50, "OINJ2024B", "30049099", 5.0),
    # Ointments
    ("Betamethasone Cream 15g", 4, "Jan Aushadhi", 35.00, 12.00, 28.00, 70, "BTM2024A", "30049099", 12.0),
    ("Clotrimazole Cream 20g", 4, "Jan Aushadhi", 28.00, 10.00, 22.00, 80, "CLO2024B", "30049099", 12.0),
    # Eye/Ear Drops
    ("Ciprofloxacin Eye Drops 5ml", 5, "Jan Aushadhi", 18.00, 6.50, 14.00, 55, "CEY2024A", "30049099", 12.0),
    ("Moxifloxacin Eye Drops 5ml", 5, "Jan Aushadhi", 65.00, 28.00, 52.00, 40, "MEY2024B", "30049099", 12.0),
    # Vitamins
    ("Multivitamin + Minerals Tab/30", 6, "Jan Aushadhi", 85.00, 32.00, 68.00, 150, "MUL2024A", "30049099", 12.0),
    ("Vitamin D3 60K IU Cap/4", 6, "Jan Aushadhi", 52.00, 20.00, 42.00, 120, "VD32024B", "30049099", 12.0),
    ("Ferrous Sulphate Tab/30", 6, "Jan Aushadhi", 38.00, 14.00, 30.00, 100, "FER2024C", "30049099", 12.0),
]

CUSTOMER_NAMES = [
    "Ramesh Kumar", "Sunita Devi", "Anil Sharma", "Priya Singh", "Counter Customer",
    "Mohan Lal", "Rekha Gupta", "Vijay Tiwari", "Savita Joshi", "Counter Customer",
    "Deepak Yadav", "Nirmala Bai", "Suresh Patel", "Geeta Kumari", "Counter Customer",
    "Rajesh Verma", "Kavita Mishra", "Ashok Dubey", "Meena Chauhan", "Counter Customer",
    "Santosh Kumar", "Lalita Sharma", "Hemant Singh", "Radha Devi", "Counter Customer",
]

PAYMENT_MODES = ['CASH', 'CASH', 'CASH', 'UPI', 'UPI', 'CARD', 'MIXED']


class Command(BaseCommand):
    help = 'Seeds the database with realistic Jan Aushdhi demo data'

    def handle(self, *args, **options):
        self.stdout.write(self.style.MIGRATE_HEADING('\n[+] Starting Jan Aushdhi Demo Data Seeder...\n'))

        # ── Get or create admin user ─────────────────────────────
        user, created = User.objects.get_or_create(username='gopal')
        if created:
            user.set_password('gopal123')
            user.is_superuser = True
            user.is_staff = True
            user.save()
            self.stdout.write(self.style.SUCCESS('Created user: gopal / gopal123'))
        else:
            self.stdout.write(self.style.WARNING('User gopal already exists'))

        # ── Categories ───────────────────────────────────────────
        self.stdout.write('\nCreating Categories...')
        cat_objs = []
        for name, desc in CATEGORIES:
            cat, _ = Category.objects.get_or_create(name=name, defaults={'description': desc})
            cat_objs.append(cat)
        self.stdout.write(self.style.SUCCESS(f'  {len(cat_objs)} categories ready'))

        # ── Suppliers ────────────────────────────────────────────
        self.stdout.write('\nCreating Suppliers...')
        sup_objs = []
        for s in SUPPLIERS:
            sup, _ = Supplier.objects.get_or_create(name=s['name'], defaults=s)
            sup_objs.append(sup)
        self.stdout.write(self.style.SUCCESS(f'  {len(sup_objs)} suppliers ready'))

        # ── Products ─────────────────────────────────────────────
        self.stdout.write('\nCreating Products...')
        prod_objs = []
        today = datetime.date.today()
        for p in PRODUCTS:
            name, cat_idx, brand, mrp, pp, sp, stock, batch, hsn, gst = p
            expiry = today + datetime.timedelta(days=random.randint(180, 730))
            prod, created = Product.objects.get_or_create(
                name=name,
                batch_no=batch,
                defaults={
                    'category': cat_objs[cat_idx],
                    'brand': brand,
                    'mrp': Decimal(str(mrp)),
                    'purchase_price': Decimal(str(pp)),
                    'selling_price': Decimal(str(sp)),
                    'current_stock': stock,
                    'expiry_date': expiry,
                    'hsn_code': hsn,
                    'gst_percent': Decimal(str(gst)),
                    'low_stock_threshold': random.randint(10, 30),
                }
            )
            prod_objs.append(prod)
        self.stdout.write(self.style.SUCCESS(f'  {len(prod_objs)} products ready'))

        # ── Purchases (last 3 months) ─────────────────────────────
        self.stdout.write('\nCreating Purchase Records...')
        purchase_count = 0
        for days_ago in [85, 78, 70, 63, 55, 48, 40, 33, 25, 18, 12, 7, 3, 1]:
            p_date = today - datetime.timedelta(days=days_ago)
            supplier = random.choice(sup_objs)
            invoice_no = f"INV-{p_date.strftime('%Y%m%d')}-{random.randint(100,999)}"

            # Skip if invoice already exists
            if Purchase.objects.filter(invoice_no=invoice_no).exists():
                continue

            purchase = Purchase.objects.create(
                supplier=supplier,
                purchase_date=p_date,
                invoice_no=invoice_no,
                payment_mode=random.choice(['CASH', 'NETBANKING', 'UPI']),
                status='COMPLETED',
                total_amount=Decimal('0'),
            )

            # 4-8 items per purchase
            total = Decimal('0')
            selected_prods = random.sample(prod_objs, k=random.randint(4, 8))
            for prod in selected_prods:
                qty = random.randint(20, 100)
                pi = PurchaseItem(
                    purchase=purchase,
                    product=prod,
                    quantity=qty,
                    purchase_price=prod.purchase_price,
                    gst_percent=prod.gst_percent,
                )
                pi.save()
                total += pi.amount

            purchase.total_amount = total
            purchase.save()
            purchase_count += 1

        self.stdout.write(self.style.SUCCESS(f'  {purchase_count} purchase records created'))

        # ── Sales (last 90 days, realistic volume) ────────────────
        self.stdout.write('\nCreating Sales Records (this may take a moment)...')
        sale_count = 0

        for days_ago in range(89, -1, -1):
            sale_date = today - datetime.timedelta(days=days_ago)

            # Weekends: higher volume (8-15 bills), weekdays: 4-9 bills
            if sale_date.weekday() >= 5:
                num_bills = random.randint(8, 15)
            else:
                num_bills = random.randint(4, 9)

            for bill_num in range(num_bills):
                # Skip if we already have enough data for this day
                existing = Sale.objects.filter(sale_date__date=sale_date).count()
                if existing >= num_bills:
                    break

                hour = random.randint(9, 20)
                minute = random.randint(0, 59)
                sale_dt = timezone.make_aware(
                    datetime.datetime.combine(sale_date, datetime.time(hour, minute))
                )

                customer_name = random.choice(CUSTOMER_NAMES)
                customer_phone = f"98{random.randint(10000000, 99999999)}" if customer_name != "Counter Customer" else ""
                payment_mode = random.choice(PAYMENT_MODES)

                # 2-6 items per bill
                cart_prods = random.sample(prod_objs, k=random.randint(2, 6))
                subtotal = Decimal('0')
                total_gst = Decimal('0')
                items_data = []

                for prod in cart_prods:
                    qty = random.randint(1, 4)
                    sp = prod.selling_price
                    gst_pct = prod.gst_percent
                    row_base = sp * qty
                    row_gst = row_base * (gst_pct / 100)
                    row_total = row_base + row_gst
                    subtotal += row_base
                    total_gst += row_gst
                    items_data.append((prod, qty, sp, gst_pct, row_gst, row_total))

                # Occasional bill-level discount
                disc_pct = Decimal('0')
                disc_flat = Decimal('0')
                if random.random() < 0.15:
                    disc_pct = Decimal(str(random.choice([2, 5, 10])))
                    temp = subtotal + total_gst
                    disc_amt = temp * disc_pct / 100
                else:
                    disc_amt = Decimal('0')

                grand_total = subtotal + total_gst - disc_amt
                if grand_total < 0:
                    grand_total = Decimal('0')

                # Payment split
                cash_paid = upi_paid = card_paid = change_returned = Decimal('0')
                if payment_mode == 'CASH':
                    cash_paid = grand_total + Decimal(str(random.choice([0, 0, 5, 10, 20])))
                    change_returned = cash_paid - grand_total
                elif payment_mode == 'UPI':
                    upi_paid = grand_total
                elif payment_mode == 'CARD':
                    card_paid = grand_total
                elif payment_mode == 'MIXED':
                    upi_paid = round(grand_total / 2, 2)
                    cash_paid = grand_total - upi_paid

                # Generate unique bill number
                day_str = sale_date.strftime('%Y%m%d')
                day_count = Sale.objects.filter(sale_date__date=sale_date).count() + 1
                bill_no = f"BILL-{day_str}-{day_count:04d}"

                # Avoid duplicate bill_no
                while Sale.objects.filter(bill_no=bill_no).exists():
                    day_count += 1
                    bill_no = f"BILL-{day_str}-{day_count:04d}"

                sale = Sale.objects.create(
                    bill_no=bill_no,
                    customer_name=customer_name,
                    customer_phone=customer_phone,
                    sale_date=sale_dt,
                    subtotal=subtotal,
                    discount_percent=disc_pct,
                    discount_flat=disc_flat,
                    gst_amount=total_gst,
                    grand_total=grand_total,
                    payment_mode=payment_mode,
                    cash_paid=cash_paid,
                    upi_paid=upi_paid,
                    card_paid=card_paid,
                    change_returned=change_returned,
                    user=user,
                )

                for prod, qty, sp, gst_pct, row_gst, row_total in items_data:
                    SaleItem.objects.create(
                        sale=sale,
                        product=prod,
                        quantity=qty,
                        mrp=prod.mrp,
                        selling_price=sp,
                        gst_percent=gst_pct,
                        gst_amount=row_gst,
                        total_amount=row_total,
                    )

                sale_count += 1

        self.stdout.write(self.style.SUCCESS(f'  {sale_count} sale bills created'))

        # ── Summary ───────────────────────────────────────────────
        total_revenue = Sale.objects.aggregate(
            total=__import__('django.db.models', fromlist=['Sum']).Sum('grand_total')
        )['total'] or 0

        self.stdout.write(self.style.MIGRATE_HEADING(f"""
==========================================
        Demo Data Created Successfully!
------------------------------------------
  Categories  : {Category.objects.count():>5}
  Products    : {Product.objects.count():>5}
  Suppliers   : {Supplier.objects.count():>5}
  Purchases   : {Purchase.objects.count():>5}
  Sale Bills  : {Sale.objects.count():>5}
  Total Rev   : Rs.{float(total_revenue):>10,.2f}
------------------------------------------
  Login: gopal  |  Password: gopal123
  URL  : http://127.0.0.1:8000
==========================================
        """))
