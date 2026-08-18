from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
import datetime


# ─────────────────────────────────────────────
# PRODUCTS
# ─────────────────────────────────────────────

class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, null=True)

    class Meta:
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name


class Product(models.Model):
    GST_CHOICES = [
        (0.0, '0%'),
        (5.0, '5%'),
        (12.0, '12%'),
        (18.0, '18%'),
        (28.0, '28%'),
    ]

    name = models.CharField(max_length=200)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True, related_name='products')
    brand = models.CharField(max_length=100, blank=True, null=True)
    pack_size = models.PositiveIntegerField(default=1, verbose_name="Unit / Pack Size (e.g. 10 per strip)")
    quantity = models.PositiveIntegerField(default=0, verbose_name="Quantity (Packs)")
    mrp = models.DecimalField(max_digits=10, decimal_places=2, help_text="Maximum Retail Price")
    purchase_price = models.DecimalField(max_digits=10, decimal_places=2, default=0.0, null=True, blank=True, help_text="Supplier Purchase Price")
    selling_price = models.DecimalField(max_digits=10, decimal_places=2, help_text="Discounted Selling Price")
    current_stock = models.IntegerField(default=0, help_text="Total individual units (pack_size * quantity)")
    expiry_date = models.DateField(null=True, blank=True)
    batch_no = models.CharField(max_length=50, blank=True, default='')
    hsn_code = models.CharField(max_length=20, blank=True, null=True)
    gst_percent = models.DecimalField(max_digits=5, decimal_places=2, choices=GST_CHOICES, default=12.0, null=True, blank=True)
    low_stock_threshold = models.IntegerField(default=10, null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f"{self.name} (Batch: {self.batch_no or 'N/A'})"

    def save(self, *args, **kwargs):
        if not self.pack_size or self.pack_size <= 0:
            self.pack_size = 1
        # Sync current_stock based on pack_size * quantity
        if self.quantity is not None:
            self.current_stock = self.pack_size * self.quantity
        super().save(*args, **kwargs)

    @property
    def is_low_stock(self):
        return self.current_stock <= self.low_stock_threshold

    @property
    def is_near_expiry(self):
        if not self.expiry_date:
            return False
        days_remaining = (self.expiry_date - timezone.now().date()).days
        return 0 <= days_remaining <= 90

    @property
    def is_expired(self):
        if not self.expiry_date:
            return False
        return self.expiry_date < timezone.now().date()

    @property
    def total_stock_value(self):
        return self.current_stock * self.purchase_price

    @property
    def profit_margin_value(self):
        return self.selling_price - self.purchase_price

    @property
    def profit_margin_percent(self):
        if self.selling_price > 0:
            return (self.profit_margin_value / self.selling_price) * 100
        return 0.0



class StockAdjustment(models.Model):
    ADJUSTMENT_TYPES = [
        ('ADD', 'Add Stock'),
        ('SUBTRACT', 'Subtract Stock'),
    ]

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='adjustments')
    adjustment_type = models.CharField(max_length=10, choices=ADJUSTMENT_TYPES)
    quantity = models.PositiveIntegerField()
    reason = models.CharField(max_length=255, help_text="Reason for adjustment, e.g., Damaged, Found in Stock, Correction")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.adjustment_type} - {self.product.name} ({self.quantity} units) on {self.created_at.strftime('%Y-%m-%d')}"


# ─────────────────────────────────────────────
# PURCHASING
# ─────────────────────────────────────────────

class Supplier(models.Model):
    name = models.CharField(max_length=150)
    phone = models.CharField(max_length=15)
    email = models.EmailField(blank=True, null=True)
    address = models.TextField()
    gstin = models.CharField(max_length=15, blank=True, null=True, verbose_name="GSTIN")

    def __str__(self):
        return self.name


class Purchase(models.Model):
    PAYMENT_MODES = [
        ('CASH', 'Cash'),
        ('UPI', 'UPI'),
        ('CARD', 'Card'),
        ('NETBANKING', 'Net Banking'),
    ]

    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('COMPLETED', 'Completed'),
        ('CANCELLED', 'Cancelled'),
    ]

    supplier = models.ForeignKey(Supplier, on_delete=models.CASCADE, related_name='purchases')
    purchase_date = models.DateField()
    invoice_no = models.CharField(max_length=100, help_text="Supplier Invoice Number")
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.0)
    payment_mode = models.CharField(max_length=20, choices=PAYMENT_MODES, default='CASH')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='COMPLETED')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-purchase_date', '-created_at']

    def __str__(self):
        return f"Purchase Inv: {self.invoice_no} ({self.supplier.name})"


class PurchaseItem(models.Model):
    purchase = models.ForeignKey(Purchase, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='purchase_items')
    quantity = models.PositiveIntegerField()
    purchase_price = models.DecimalField(max_digits=10, decimal_places=2)
    gst_percent = models.DecimalField(max_digits=5, decimal_places=2, default=12.0)
    amount = models.DecimalField(max_digits=12, decimal_places=2)

    def save(self, *args, **kwargs):
        base_amt = self.quantity * self.purchase_price
        gst_amt = base_amt * (self.gst_percent / 100)
        self.amount = base_amt + gst_amt
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.product.name} ({self.quantity} units) in Purchase Inv {self.purchase.invoice_no}"


# ─────────────────────────────────────────────
# BILLING
# ─────────────────────────────────────────────

class Sale(models.Model):
    PAYMENT_MODES = [
        ('CASH', 'Cash'),
        ('UPI', 'UPI'),
        ('CARD', 'Card'),
        ('MIXED', 'Mixed Mode'),
    ]

    bill_no = models.CharField(max_length=50, unique=True)
    customer_name = models.CharField(max_length=100, default="Counter Customer")
    customer_phone = models.CharField(max_length=15, blank=True, null=True)
    doctor_name = models.CharField(max_length=150, blank=True, null=True, help_text="Doctor's Name (Optional)")
    prescription_no = models.CharField(max_length=50, blank=True, null=True, help_text="Prescription Number (Optional)")
    sale_date = models.DateTimeField(default=timezone.now)

    subtotal = models.DecimalField(max_digits=12, decimal_places=2, help_text="Sum of items selling prices before bill discount")
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0.0)
    discount_flat = models.DecimalField(max_digits=10, decimal_places=2, default=0.0)

    gst_amount = models.DecimalField(max_digits=12, decimal_places=2, help_text="Total accumulated GST amount")
    grand_total = models.DecimalField(max_digits=12, decimal_places=2, help_text="Net payable amount")

    payment_mode = models.CharField(max_length=20, choices=PAYMENT_MODES, default='CASH')
    cash_paid = models.DecimalField(max_digits=10, decimal_places=2, default=0.0)
    upi_paid = models.DecimalField(max_digits=10, decimal_places=2, default=0.0)
    card_paid = models.DecimalField(max_digits=10, decimal_places=2, default=0.0)
    change_returned = models.DecimalField(max_digits=10, decimal_places=2, default=0.0)

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sales')

    class Meta:
        ordering = ['-sale_date']

    def __str__(self):
        return f"Bill: {self.bill_no} - Total: ₹{self.grand_total}"

    @staticmethod
    def generate_bill_number():
        today_str = datetime.date.today().strftime('%Y%m%d')
        today_sales_count = Sale.objects.filter(sale_date__date=datetime.date.today()).count()
        next_serial = today_sales_count + 1
        return f"BILL-{today_str}-{next_serial:04d}"

    def save(self, *args, **kwargs):
        if not self.bill_no:
            self.bill_no = self.generate_bill_number()
        super().save(*args, **kwargs)


class SaleItem(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='sale_items')
    unit = models.DecimalField(max_digits=10, decimal_places=2, default=1.0, help_text="Total units / tablets sold")
    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=1.0, help_text="Pack qty sold (e.g. 4.5)")
    mrp = models.DecimalField(max_digits=10, decimal_places=2)
    selling_price = models.DecimalField(max_digits=10, decimal_places=2, help_text="Individual price sold at")
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.0, help_text="Total item discount")
    gst_percent = models.DecimalField(max_digits=5, decimal_places=2, default=12.0)
    gst_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.0)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)

    def save(self, *args, **kwargs):
        # Calculate discount as savings: (mrp - selling_price) * quantity
        if self.mrp and self.selling_price:
            savings = (self.mrp - self.selling_price) * self.quantity
            self.discount_amount = max(0, savings)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.product.name} ({self.quantity}) in Bill {self.sale.bill_no}"


class ShopProfile(models.Model):
    """Singleton model storing pharmacy/shop details shown on bills."""
    shop_name = models.CharField(max_length=200, default="Jan Aushadhi Medical Store")
    tagline = models.CharField(max_length=200, blank=True, null=True, help_text="e.g., Pradhanmantri Bhartiya Janaushadhi Kendra")
    address = models.TextField(blank=True, null=True)
    gst_no = models.CharField(max_length=50, blank=True, null=True, verbose_name="GST No.")
    dl_no = models.CharField(max_length=100, blank=True, null=True, verbose_name="Drug License No.")
    contact_no = models.CharField(max_length=100, blank=True, null=True, help_text="Phone number(s)")
    email = models.EmailField(blank=True, null=True)
    pharmacist_name = models.CharField(max_length=150, blank=True, null=True)
    terms_and_conditions = models.TextField(blank=True, null=True, default="Subject to local jurisdiction.")

    class Meta:
        verbose_name = "Shop Profile"

    def __str__(self):
        return self.shop_name

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)

    def __str__(self):
        return f"{self.user.username}'s Profile"


# Signals to auto-create profile
from django.db.models.signals import post_save
from django.dispatch import receiver

@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.get_or_create(user=instance)

@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    if hasattr(instance, 'profile'):
        instance.profile.save()
    else:
        UserProfile.objects.get_or_create(user=instance)


