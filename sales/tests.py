from decimal import Decimal
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from inventory.models import Product, Service, Supplier
from sales.forms import SaleItemForm
from sales.models import Sale, SaleItem, Customer
from finance.models import Transaction

User = get_user_model()

class SaleFlowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email='test@example.com', password='password')
        self.client = Client()
        self.client.login(email='test@example.com', password='password')
        
        self.customer = Customer.objects.create(name='Test Customer')
        self.supplier = Supplier.objects.create(name='Test Supplier')
        self.product = Product.objects.create(
            name='Test Product',
            sku='TEST-SKU',
            price=100.00,
            stock=10,
            supplier=self.supplier
        )
        self.service = Service.objects.create(
            name='Test Service',
            price=150.00,
            supplier=self.supplier
        )
        self.sale = Sale.objects.create(customer=self.customer, seller=self.user)

    def test_add_item_stock_check(self):
        # Try to add more than stock
        response = self.client.post(reverse('sale_add_item', args=[self.sale.pk]), {
            'product': self.product.pk,
            'quantity': 11
        }, follow=True)
        
        messages = list(response.context['messages'])
        self.assertTrue(any('Estoque insuficiente' in str(m) for m in messages))
        self.assertEqual(self.sale.items.count(), 0)

    def test_finalize_sale(self):
        # Add item
        SaleItem.objects.create(sale=self.sale, product=self.product, quantity=5, price=100.00)
        self.sale.total = 500.00
        self.sale.save()
        
        # Finalize
        response = self.client.post(reverse('sale_finalize', args=[self.sale.pk]), follow=True)
        
        self.sale.refresh_from_db()
        self.product.refresh_from_db()
        
        self.assertEqual(self.sale.status, 'COMPLETED')
        self.assertEqual(self.product.stock, 5) # 10 - 5
        
        # Check transaction
        transaction = Transaction.objects.get(sale=self.sale)
        self.assertEqual(transaction.amount, 500.00)
        self.assertEqual(transaction.type, 'INCOME')

    def test_finalize_sale_insufficient_stock(self):
        # Add item
        SaleItem.objects.create(sale=self.sale, product=self.product, quantity=5, price=100.00)
        self.sale.total = 500.00
        self.sale.save()
        
        # Change stock to be insufficient
        self.product.stock = 4
        self.product.save()
        
        # Finalize
        response = self.client.post(reverse('sale_finalize', args=[self.sale.pk]), follow=True)
        
        self.sale.refresh_from_db()
        self.product.refresh_from_db()
        
        self.assertEqual(self.sale.status, 'PENDING')
        self.assertEqual(self.product.stock, 4) # Unchanged
        
        messages = list(response.context['messages'])
        self.assertTrue(any('Estoque insuficiente' in str(m) for m in messages))

    def test_sale_item_subtotal(self):
        item = SaleItem.objects.create(sale=self.sale, product=self.product, quantity=3, price=29.99)
        self.assertEqual(item.subtotal, 3 * 29.99)

    def test_sale_item_form_rejects_both_product_and_service(self):
        form = SaleItemForm(data={
            'product': self.product.pk,
            'service': self.service.pk,
            'quantity': 1,
        })
        self.assertFalse(form.is_valid())
        self.assertEqual(
            list(form.non_field_errors()),
            ['Selecione apenas um produto ou um serviço, não ambos.'],
        )

    def test_sale_item_form_rejects_neither_product_nor_service(self):
        form = SaleItemForm(data={
            'product': '',
            'service': '',
            'quantity': 1,
        })
        self.assertFalse(form.is_valid())
        self.assertEqual(
            list(form.non_field_errors()),
            ['Selecione um produto ou um serviço.'],
        )

    def test_sale_item_form_rejects_non_positive_quantity(self):
        for invalid_qty in (0, -3):
            form = SaleItemForm(data={
                'product': self.product.pk,
                'quantity': invalid_qty,
            })
            self.assertFalse(form.is_valid())
            self.assertIn('quantity', form.errors)
            self.assertIn('A quantidade deve ser maior ou igual a 1.', form.errors['quantity'])

    def test_sale_item_form_accepts_product_or_service(self):
        product_form = SaleItemForm(data={'product': self.product.pk, 'quantity': 2})
        service_form = SaleItemForm(data={'service': self.service.pk, 'quantity': 1})
        self.assertTrue(product_form.is_valid())
        self.assertTrue(service_form.is_valid())

    def test_add_item_both_product_and_service_returns_friendly_error(self):
        response = self.client.post(
            reverse('sale_add_item', args=[self.sale.pk]),
            {'product': self.product.pk, 'service': self.service.pk, 'quantity': 1},
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        messages = [str(m) for m in response.context['messages']]
        self.assertIn('Selecione apenas um produto ou um serviço, não ambos.', messages)
        self.assertEqual(self.sale.items.count(), 0)

    def test_add_item_both_product_and_service_htmx(self):
        response = self.client.post(
            reverse('sale_add_item', args=[self.sale.pk]),
            {'product': self.product.pk, 'service': self.service.pk, 'quantity': 1},
            HTTP_HX_REQUEST='true',
        )
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertIn('hx-swap-oob="true"', content)
        self.assertIn('Selecione apenas um produto ou um serviço, não ambos.', content)
        self.assertEqual(self.sale.items.count(), 0)

    def test_add_item_neither_product_nor_service_htmx(self):
        response = self.client.post(
            reverse('sale_add_item', args=[self.sale.pk]),
            {'product': '', 'service': '', 'quantity': 1},
            HTTP_HX_REQUEST='true',
        )
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertIn('hx-swap-oob="true"', content)
        self.assertIn('Selecione um produto ou um serviço.', content)
        self.assertEqual(self.sale.items.count(), 0)

    def test_add_item_invalid_quantity_htmx(self):
        for invalid_qty in (0, -2):
            response = self.client.post(
                reverse('sale_add_item', args=[self.sale.pk]),
                {'product': self.product.pk, 'quantity': invalid_qty},
                HTTP_HX_REQUEST='true',
            )
            self.assertEqual(response.status_code, 200)
            content = response.content.decode()
            self.assertIn('A quantidade deve ser maior ou igual a 1.', content)
        self.assertEqual(self.sale.items.count(), 0)

    def test_add_item_service_success(self):
        response = self.client.post(
            reverse('sale_add_item', args=[self.sale.pk]),
            {'service': self.service.pk, 'quantity': 2},
            HTTP_HX_REQUEST='true',
        )
        self.assertEqual(response.status_code, 200)
        self.sale.refresh_from_db()
        self.assertEqual(self.sale.items.count(), 1)
        self.assertEqual(self.sale.total, Decimal('300.00'))

    def test_add_item_cumulative_stock_check_same_sale(self):
        # Product has stock=10; add 6 units first
        first_response = self.client.post(
            reverse('sale_add_item', args=[self.sale.pk]),
            {'product': self.product.pk, 'quantity': 6},
            HTTP_HX_REQUEST='true',
        )
        self.assertEqual(first_response.status_code, 200)
        self.assertEqual(self.sale.items.count(), 1)

        # Adding 5 more would total 11 > 10 stock -> must be rejected
        second_response = self.client.post(
            reverse('sale_add_item', args=[self.sale.pk]),
            {'product': self.product.pk, 'quantity': 5},
            HTTP_HX_REQUEST='true',
        )
        self.assertEqual(second_response.status_code, 200)
        self.assertIn('Estoque insuficiente', second_response.content.decode())
        self.assertEqual(self.sale.items.count(), 1)

        # Adding 4 more totals 10 <= 10 stock -> must succeed
        third_response = self.client.post(
            reverse('sale_add_item', args=[self.sale.pk]),
            {'product': self.product.pk, 'quantity': 4},
            HTTP_HX_REQUEST='true',
        )
        self.assertEqual(third_response.status_code, 200)
        self.sale.refresh_from_db()
        self.assertEqual(self.sale.items.count(), 2)
        self.assertEqual(self.sale.total, Decimal('1000.00'))

    def test_add_item_handles_model_validation_error_without_500(self):
        with patch.object(SaleItem, 'save', side_effect=ValidationError('Erro de validação no modelo.')):
            response = self.client.post(
                reverse('sale_add_item', args=[self.sale.pk]),
                {'product': self.product.pk, 'quantity': 1},
                HTTP_HX_REQUEST='true',
            )
        self.assertEqual(response.status_code, 200)
        self.assertIn('Erro de validação no modelo.', response.content.decode())
        self.assertEqual(self.sale.items.count(), 0)

    def test_sale_item_model_clean_rejects_non_positive_quantity(self):
        item = SaleItem(sale=self.sale, product=self.product, quantity=0, price=Decimal('10.00'))
        with self.assertRaises(ValidationError):
            item.clean()
