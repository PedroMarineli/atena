from django.shortcuts import render, get_object_or_404, redirect
from django.http import HttpResponse
from django.template.loader import render_to_string
from django.contrib import messages
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db import models
from django.utils import timezone
from .models import Transaction
from .forms import TransactionForm
from dashboard.views import is_admin

@login_required
def transaction_list(request):
    today = timezone.now().date()
    transactions = Transaction.objects.select_related('sale').order_by('-due_date', '-id')
    q = (request.GET.get('q') or '').strip()
    status_filter = (request.GET.get('status') or '').strip()
    type_filter = (request.GET.get('type') or '').strip()

    if q:
        transactions = transactions.filter(description__icontains=q)
    if type_filter in ('INCOME', 'EXPENSE'):
        transactions = transactions.filter(type=type_filter)
    if status_filter == 'PAID':
        transactions = transactions.filter(status='PAID')
    elif status_filter == 'PENDING':
        transactions = transactions.filter(status='PENDING', due_date__gte=today)
    elif status_filter == 'OVERDUE':
        transactions = transactions.filter(status='PENDING', due_date__lt=today)

    context = {
        'transactions': transactions,
        'today': today,
        'current_q': q,
        'current_status': status_filter,
        'current_type': type_filter,
    }
    if request.htmx and request.headers.get('HX-Target') == 'transaction-table-body':
        return render(request, 'finance/partials/transaction_list_rows.html', context)
    return render(request, 'finance/transaction_list.html', context)

@login_required
def transaction_create(request):
    if request.method == 'POST':
        form = TransactionForm(request.POST)
        if form.is_valid():
            form.save()
            if request.htmx:
                transactions = Transaction.objects.select_related('sale').order_by('-due_date', '-id')
                response = render(request, 'finance/partials/transaction_list_rows.html', {'transactions': transactions, 'today': timezone.now().date()})
                response['HX-Trigger'] = 'close-modal'
                return response
            return redirect('transaction_list')
    else:
        form = TransactionForm()
    
    if request.htmx:
        return render(request, 'finance/partials/transaction_form.html', {'form': form})
    return render(request, 'finance/transaction_form.html', {'form': form})

@login_required
def transaction_update(request, pk):
    transaction = get_object_or_404(Transaction, pk=pk)
    if request.method == 'POST':
        form = TransactionForm(request.POST, instance=transaction)
        if form.is_valid():
            form.save()
            if request.htmx:
                transactions = Transaction.objects.select_related('sale').order_by('-due_date', '-id')
                response = render(request, 'finance/partials/transaction_list_rows.html', {'transactions': transactions, 'today': timezone.now().date()})
                response['HX-Trigger'] = 'close-modal'
                return response
            return redirect('transaction_list')
    else:
        form = TransactionForm(instance=transaction)
    
    if request.htmx:
        return render(request, 'finance/partials/transaction_form.html', {'form': form, 'transaction': transaction})
    return render(request, 'finance/transaction_form.html', {'form': form, 'transaction': transaction})

@login_required
@user_passes_test(is_admin)
@require_http_methods(["DELETE", "POST"])
def transaction_delete(request, pk):
    transaction = get_object_or_404(Transaction, pk=pk)
    transaction.delete()
    messages.success(request, 'Transação excluída com sucesso.')
    if request.htmx:
        transactions = Transaction.objects.select_related('sale').order_by('-due_date', '-id')
        rows_html = render_to_string('finance/partials/transaction_list_rows.html', {'transactions': transactions, 'today': timezone.now().date()}, request=request)
        messages_html = render_to_string('partials/messages.html', {}, request=request)
        final_html = rows_html + f'<tr style="display:none"><td>{messages_html}</td></tr>'
        return HttpResponse(final_html)
    return redirect('transaction_list')
