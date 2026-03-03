from django.shortcuts import render , redirect
from django.views import View
from .models import *
from django.contrib import messages
from django.db.models import Sum, Count
from django.db import transaction
from .utils import pagination, get_invoice
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
import pdfkit
from django.utils import timezone
from django.db.models.functions import TruncMonth
from .decorators import*
from django.http import HttpResponse
from django.template.loader import get_template
from django.template.loader import render_to_string
from django.conf import settings
import json
import datetime
# Create your views here.



class HomeView(LoginRequiredMixin, View):
    """
    Vue d'acceuil
    """
    template_name= "index.html"
    invoices= Invoice.objects.select_related('customer','save_by').all().order_by('-invoice_date_time')
    context= {
        'invoices': invoices
    }
    def get(self, request, *args, **kwargs):

        items= pagination(request, self.invoices)

        self.context ['invoices'] = items

        return render(request, self.template_name, self.context)
    
    def post(self, request, *args, **kwargs):
        #Gestion de la modification d'une facture

        if request.POST.get('id_modified'):
            paid = request.POST.get('modified')

            try:
                obj = Invoice.objects.get(id=request.POST.get('id_modified'))
                if paid == 'True':
                    obj.paid = True

                else:

                    obj.paid = False

                obj.save()
                messages.success(request, 'Change made successfuly')

                return redirect('home')
            except Exception as e:
                messages.error(request, f"Sorry the following error has occured {e}.")
                return redirect('home')
        #Gestion suppression d'une facture
        if request.POST.get('id_supprimer'):

            try:
                obj = Invoice.objects.get(pk=request.POST.get('id_supprimer'))
                obj.delete()

                messages.success(request, 'The deletion was successful.')
                return redirect('home')
            except Exception as e:
                messages.error(request, f"Sorry the following error has occured {e}.")
                return redirect('home')


        items= pagination(request, self.invoices)

        self.context ['invoices'] = items

        return render(request, self.template_name, self.context)
    
class AddCustomerView(LoginRequiredMixin,View):
    """
    Definition de la vue client
    """
    template_name = 'add_customer.html'

    def get(self, request, *args, **kwargs):
        return render(request, self.template_name)

    def post(self, request, *args, **kwargs):

        data = {
            'name': request.POST.get('name'),
            'email': request.POST.get('email'),
            'phone': request.POST.get('phone'),
            'address': request.POST.get('address'),
            'sex': request.POST.get('sex'),
            'city': request.POST.get('city'),
            'zip_code': request.POST.get('zip'),
            'save_by': request.user
        }

        # ✅ sécurité minimale pour éviter NOT NULL
        if not data['name']:
            messages.error(request, "Customer name is required.")
            return render(request, self.template_name)

        try:
            created = Customer.objects.create(**data)

            if created:
                messages.success(request, "Customer registered successfully.")
            else:
                messages.error(request, "Sorry, please try again the sent data is corrupt.")

        except Exception as e:
            messages.error(request, f"Sorry our system is detecting the following issues {e}.")

        return render(request, self.template_name)
    

class AddInvoiceView(LoginRequiredMixin,View):
    """
    Vue de la facture
    """
    template_name = 'add_invoice.html'
    customers = Customer.objects.select_related('save_by').all()
    context = {
        'customers': customers
    }

    def get(self, request, *args, **kwargs):
        return render(request, self.template_name, self.context)
    @transaction.atomic()
    def post(self, request, *args, **kwargs):

        items = []

        try: 
            customer = request.POST.get('customer')
            type = request.POST.get('invoice_type')
            articles = request.POST.getlist('article')
            qties = request.POST.getlist('qty')
            units = request.POST.getlist('unit')
            total_a = request.POST.getlist('total-a')
            total = request.POST.get('total')
            comment = request.POST.get('comment')

            invoice_object = {
                'customer_id': customer,
                'save_by': request.user,
                'total': total,
                'invoice_type': type,
                'comments': comment
            }

            invoice = Invoice.objects.create(**invoice_object)

            for index, article in enumerate(articles):
                data = Article(
                    invoice_id=invoice.id,
                    name=article,
                    quantity=qties[index],
                    unit_price=units[index],
                    total=total_a[index],
                )
                items.append(data)

            created = Article.objects.bulk_create(items)   

            if created:
                messages.success(request, "Data saved successfully.") 
            else:
                messages.error(request, "Sorry, please try again the sent data is corrupt.")    

        except Exception as e:
            messages.error(request, f"Sorry the following error has occured {e}.")

        return render(request, self.template_name, self.context)
    

class InvoiceVizualisationView(LoginRequiredMixin,View):
    """
    la vue pour la facture
    """
    template_name = 'invoice.html'

    def get(self, request, *args,**kwargs):
        pk = kwargs.get('pk')

        obj= Invoice.objects.get(pk=pk)

        articles = obj.article_set.all()

        context = {
            'obj': obj,
            'articles': articles

        }
        return render(request, self.template_name, context)
@superuser_required
def get_invoice_pdf(request, *args, **kwargs):
    """ generate pdf file from html file """

    pk = kwargs.get('pk')

    context = get_invoice(pk)

    context['date'] = datetime.datetime.today()

    # get html file
    template = get_template('invoice-pdf.html')

    # render html with context variables

    html = template.render(context)

    # options of pdf format 

    options = {
        'page-size': 'Letter',
        'encoding': 'UTF-8',
        "enable-local-file-access": ""
    }

    # generate pdf 

    pdf = pdfkit.from_string(html, False, options)

    response = HttpResponse(pdf, content_type='application/pdf')

    response['Content-Disposition'] = "attachement"

    return response


def dashboard(request):

    # ================= STATISTIQUES GENERALES =================

    total_customers = Customer.objects.count()
    total_invoices = Invoice.objects.count()

    total_revenue = Invoice.objects.aggregate(
        total=Sum('total')
    )['total'] or 0

    paid_invoices = Invoice.objects.filter(paid=True)
    unpaid_invoices = Invoice.objects.filter(paid=False)

    paid_count = paid_invoices.count()
    unpaid_count = unpaid_invoices.count()

    payment_rate = 0
    if total_invoices > 0:
        payment_rate = round((paid_count / total_invoices) * 100, 2)

    # ================= EVOLUTION MENSUELLE =================

    monthly_stats = (
        Invoice.objects
        .annotate(month=TruncMonth('invoice_date_time'))
        .values('month')
        .annotate(total=Sum('total'))
        .order_by('month')
    )

    months = []
    totals = []

    for stat in monthly_stats:
        months.append(stat['month'].strftime('%b %Y'))
        totals.append(float(stat['total']))

    # ================= REPARTITION PAR TYPE =================

    type_data = Invoice.objects.values('invoice_type').annotate(count=Count('id'))

    type_labels = []
    type_counts = []

    for t in type_data:
        type_labels.append(t['invoice_type'])
        type_counts.append(t['count'])

    context = {
        # Cards
        'total_customers': total_customers,
        'total_invoices': total_invoices,
        'total_revenue': total_revenue,
        'payment_rate': payment_rate,

        # Graphiques
        'months': json.dumps(months),
        'totals': json.dumps(totals),
        'paid_count': paid_count,
        'unpaid_count': unpaid_count,
        'type_labels': json.dumps(type_labels),
        'type_counts': json.dumps(type_counts),
    }

    return render(request, 'dashboard.html', context)