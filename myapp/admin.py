from django.contrib import admin
from .models import (
    Category, Product, StockAdjustment,
    Supplier, Purchase, PurchaseItem,
    Sale, SaleItem, UserProfile,
)


# ─────────────────────────────────────────────
# PRODUCTS ADMIN
# ─────────────────────────────────────────────

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'description')
    search_fields = ('name',)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'batch_no', 'mrp', 'purchase_price', 'selling_price', 'current_stock', 'expiry_date')
    list_filter = ('category', 'expiry_date')
    search_fields = ('name', 'batch_no', 'brand')


@admin.register(StockAdjustment)
class StockAdjustmentAdmin(admin.ModelAdmin):
    list_display = ('product', 'adjustment_type', 'quantity', 'reason', 'created_at')
    list_filter = ('adjustment_type', 'created_at')


# ─────────────────────────────────────────────
# PURCHASING ADMIN
# ─────────────────────────────────────────────

@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ('name', 'phone', 'email', 'gstin')
    search_fields = ('name', 'phone', 'gstin')


class PurchaseItemInline(admin.TabularInline):
    model = PurchaseItem
    extra = 0


@admin.register(Purchase)
class PurchaseAdmin(admin.ModelAdmin):
    list_display = ('invoice_no', 'supplier', 'purchase_date', 'total_amount', 'payment_mode', 'status')
    list_filter = ('status', 'payment_mode', 'purchase_date')
    search_fields = ('invoice_no', 'supplier__name')
    inlines = [PurchaseItemInline]


# ─────────────────────────────────────────────
# BILLING ADMIN
# ─────────────────────────────────────────────

class SaleItemInline(admin.TabularInline):
    model = SaleItem
    extra = 0


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ('bill_no', 'customer_name', 'customer_phone', 'sale_date', 'grand_total', 'payment_mode', 'user')
    list_filter = ('payment_mode', 'sale_date')
    search_fields = ('bill_no', 'customer_name', 'customer_phone')
    inlines = [SaleItemInline]


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'avatar')

