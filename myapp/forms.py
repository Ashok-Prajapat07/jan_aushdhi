from django import forms
from .models import Category, Product, StockAdjustment, Supplier, ShopProfile


# ─────────────────────────────────────────────
# PRODUCT FORMS
# ─────────────────────────────────────────────

class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'description']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-transparent text-sm',
                'placeholder': 'e.g. Tablets, Injections, Syrup'
            }),
            'description': forms.Textarea(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-transparent text-sm',
                'rows': 3,
                'placeholder': 'Enter category description (optional)'
            }),
        }


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = [
            'name', 'pack_size', 'quantity', 'batch_no', 'expiry_date',
            'mrp', 'selling_price', 'category', 'brand', 'purchase_price',
            'hsn_code', 'gst_percent', 'low_stock_threshold'
        ]
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-transparent text-sm',
                'placeholder': 'Product / Medicine Name'
            }),
            'pack_size': forms.NumberInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-transparent text-sm',
                'placeholder': 'Pack Size / Unit (e.g. 10 per strip)',
                'min': '1',
                'id': 'id_pack_size'
            }),
            'quantity': forms.NumberInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-transparent text-sm',
                'placeholder': 'Quantity of Packs (e.g. 10)',
                'min': '0',
                'id': 'id_quantity'
            }),
            'batch_no': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-transparent text-sm',
                'placeholder': 'e.g. BATCH123'
            }),
            'expiry_date': forms.DateInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-transparent text-sm',
                'type': 'date'
            }),
            'mrp': forms.NumberInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-transparent text-sm',
                'step': '0.01',
                'placeholder': '0.00'
            }),
            'selling_price': forms.NumberInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-transparent text-sm',
                'step': '0.01',
                'placeholder': '0.00'
            }),
            'category': forms.Select(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-transparent text-sm bg-white'
            }),
            'brand': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-transparent text-sm',
                'placeholder': 'Manufacturer / Brand'
            }),
            'purchase_price': forms.NumberInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-transparent text-sm',
                'step': '0.01',
                'placeholder': '0.00'
            }),
            'hsn_code': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-transparent text-sm',
                'placeholder': 'HSN Code'
            }),
            'gst_percent': forms.Select(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-transparent text-sm bg-white'
            }),
            'low_stock_threshold': forms.NumberInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-transparent text-sm',
                'placeholder': '10'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['purchase_price'].required = False
        self.fields['gst_percent'].required = False
        self.fields['low_stock_threshold'].required = False
        self.fields['expiry_date'].required = False
        self.fields['batch_no'].required = False
        self.fields['category'].required = False
        self.fields['brand'].required = False
        self.fields['hsn_code'].required = False


class StockAdjustmentForm(forms.ModelForm):
    class Meta:
        model = StockAdjustment
        fields = ['product', 'adjustment_type', 'quantity', 'reason']
        widgets = {
            'product': forms.Select(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-transparent text-sm bg-white'
            }),
            'adjustment_type': forms.Select(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-transparent text-sm bg-white'
            }),
            'quantity': forms.NumberInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-transparent text-sm',
                'placeholder': 'Quantity to adjust'
            }),
            'reason': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-transparent text-sm',
                'placeholder': 'e.g., Damaged item, Correction, Found in rack'
            }),
        }


# ─────────────────────────────────────────────
# PURCHASING FORMS
# ─────────────────────────────────────────────

class SupplierForm(forms.ModelForm):
    class Meta:
        model = Supplier
        fields = ['name', 'phone', 'email', 'address', 'gstin']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-transparent text-sm',
                'placeholder': 'Supplier Agency Name'
            }),
            'phone': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-transparent text-sm',
                'placeholder': 'Phone Number'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-transparent text-sm',
                'placeholder': 'Email Address (optional)'
            }),
            'address': forms.Textarea(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-transparent text-sm',
                'rows': 3,
                'placeholder': 'Complete Supplier Address'
            }),
            'gstin': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-transparent text-sm',
                'placeholder': '15-digit GSTIN (optional)'
            }),
        }


# ─────────────────────────────────────────────
# USER FORMS
# ─────────────────────────────────────────────
from django.contrib.auth.models import User

class UserProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']
        widgets = {
            'first_name': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-transparent text-sm',
                'placeholder': 'First Name'
            }),
            'last_name': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-transparent text-sm',
                'placeholder': 'Last Name'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'w-full px-4 py-2.5 rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-transparent text-sm',
                'placeholder': 'Email Address'
            }),
        }


from .models import UserProfile

class UserProfileImageForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ['avatar']
        widgets = {
            'avatar': forms.FileInput(attrs={
                'class': 'block w-full text-xs text-slate-500 file:mr-4 file:py-2 file:px-4 file:rounded-xl file:border-0 file:text-xs file:font-semibold file:bg-sky-50 file:text-sky-600 hover:file:bg-sky-100 transition-all cursor-pointer',
                'accept': 'image/*'
            }),
        }


# ─────────────────────────────────────────────
# SHOP PROFILE FORM
# ─────────────────────────────────────────────

FIELD_CLASS = 'w-full px-4 py-2.5 rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-transparent text-sm'
TEXTAREA_CLASS = 'w-full px-4 py-2.5 rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-transparent text-sm'

class ShopProfileForm(forms.ModelForm):
    class Meta:
        model = ShopProfile
        fields = [
            'shop_name', 'tagline', 'address', 'gst_no', 'dl_no',
            'contact_no', 'email', 'pharmacist_name', 'terms_and_conditions'
        ]
        widgets = {
            'shop_name': forms.TextInput(attrs={'class': FIELD_CLASS, 'placeholder': 'e.g., Jan Aushadhi Medical Store'}),
            'tagline': forms.TextInput(attrs={'class': FIELD_CLASS, 'placeholder': 'e.g., Pradhanmantri Bhartiya Janaushadhi Kendra'}),
            'address': forms.Textarea(attrs={'class': TEXTAREA_CLASS, 'rows': 3, 'placeholder': 'Full shop address'}),
            'gst_no': forms.TextInput(attrs={'class': FIELD_CLASS, 'placeholder': 'GST Number'}),
            'dl_no': forms.TextInput(attrs={'class': FIELD_CLASS, 'placeholder': 'Drug License Number (DL No.)'}),
            'contact_no': forms.TextInput(attrs={'class': FIELD_CLASS, 'placeholder': 'Phone / Mobile numbers'}),
            'email': forms.EmailInput(attrs={'class': FIELD_CLASS, 'placeholder': 'Shop email address'}),
            'pharmacist_name': forms.TextInput(attrs={'class': FIELD_CLASS, 'placeholder': 'Pharmacist / Owner name for signature'}),
            'terms_and_conditions': forms.Textarea(attrs={'class': TEXTAREA_CLASS, 'rows': 3, 'placeholder': 'Terms & Conditions text'}),
        }
