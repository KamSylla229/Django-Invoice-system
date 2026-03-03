from django.contrib import admin
from .models import *

# Register your models here.


class AdminCustomer(admin.ModelAdmin):
    list_display=('name','email','phone','address','sex','city','zip_code',)


class AdminInvoice(admin.ModelAdmin):
    list_display=('customer','save_by','invoice_date_time','total','last_updated_date','paid','invoice_type')


admin.site.register(Customer,AdminCustomer),
admin.site.register(Invoice, AdminInvoice ),
admin.site.register(Article)


admin.site.site_title = ("Systeme de Facturation")
admin.site.site_header = ("Systeme de Facturation")
admin.site.index_title = ("Systeme de Facturation")
