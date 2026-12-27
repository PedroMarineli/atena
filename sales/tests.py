from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from inventory.models import Product, Supplier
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

    def test_finalize_canceled_sale_is_blocked(self):
        SaleItem.objects.create(sale=self.sale, product=self.product, quantity=2, price=100.00)
        self.sale.total = 200.00
        self.sale.status = 'CANCELED'
        self.sale.save()

        response = self.client.post(reverse('sale_finalize', args=[self.sale.pk]), follow=True)

        self.sale.refresh_from_db()
        self.product.refresh_from_db()

        self.assertEqual(self.sale.status, 'CANCELED')
        self.assertEqual(self.product.stock, 10)
        self.assertFalse(Transaction.objects.filter(sale=self.sale).exists())
        messages = list(response.context['messages'])
        self.assertTrue(any('venda cancelada' in str(m) for m in messages))

    def test_finalize_completed_sale_is_blocked(self):
        SaleItem.objects.create(sale=self.sale, product=self.product, quantity=2, price=100.00)
        self.sale.total = 200.00
        self.sale.status = 'COMPLETED'
        self.sale.save()

        response = self.client.post(reverse('sale_finalize', args=[self.sale.pk]), follow=True)

        self.sale.refresh_from_db()
        self.product.refresh_from_db()

        self.assertEqual(self.sale.status, 'COMPLETED')
        self.assertEqual(self.product.stock, 10)
        self.assertFalse(Transaction.objects.filter(sale=self.sale).exists())
        messages = list(response.context['messages'])
        self.assertTrue(any('já foi finalizada' in str(m) for m in messages))

    def test_add_item_to_canceled_sale_is_blocked(self):
        self.sale.status = 'CANCELED'
        self.sale.save()

        response = self.client.post(
            reverse('sale_add_item', args=[self.sale.pk]),
            {'product': self.product.pk, 'quantity': 1},
            follow=True,
        )

        self.assertEqual(self.sale.items.count(), 0)
        messages = list(response.context['messages'])
        self.assertTrue(any('venda cancelada' in str(m) for m in messages))

    def test_add_item_to_canceled_sale_htmx_is_blocked(self):
        self.sale.status = 'CANCELED'
        self.sale.save()

        response = self.client.post(
            reverse('sale_add_item', args=[self.sale.pk]),
            {'product': self.product.pk, 'quantity': 1},
            HTTP_HX_REQUEST='true',
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.sale.items.count(), 0)
        self.assertIn('venda cancelada', response.content.decode())

    def test_add_item_to_completed_sale_is_blocked(self):
        self.sale.status = 'COMPLETED'
        self.sale.save()

        response = self.client.post(
            reverse('sale_add_item', args=[self.sale.pk]),
            {'product': self.product.pk, 'quantity': 1},
            follow=True,
        )

        self.assertEqual(self.sale.items.count(), 0)
        messages = list(response.context['messages'])
        self.assertTrue(any('venda finalizada' in str(m) for m in messages))

    def test_remove_item_from_canceled_sale_is_blocked(self):
        item = SaleItem.objects.create(sale=self.sale, product=self.product, quantity=2, price=100.00)
        self.sale.total = 200.00
        self.sale.status = 'CANCELED'
        self.sale.save()

        response = self.client.post(
            reverse('sale_remove_item', args=[self.sale.pk, item.pk]),
            follow=True,
        )

        self.assertTrue(SaleItem.objects.filter(pk=item.pk).exists())
        self.sale.refresh_from_db()
        self.assertEqual(self.sale.total, 200.00)
        messages = list(response.context['messages'])
        self.assertTrue(any('venda cancelada' in str(m) for m in messages))

    def test_remove_item_from_canceled_sale_htmx_is_blocked(self):
        item = SaleItem.objects.create(sale=self.sale, product=self.product, quantity=2, price=100.00)
        self.sale.total = 200.00
        self.sale.status = 'CANCELED'
        self.sale.save()

        response = self.client.delete(
            reverse('sale_remove_item', args=[self.sale.pk, item.pk]),
            HTTP_HX_REQUEST='true',
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(SaleItem.objects.filter(pk=item.pk).exists())
        self.assertIn('venda cancelada', response.content.decode())

    def test_remove_item_from_completed_sale_is_blocked(self):
        item = SaleItem.objects.create(sale=self.sale, product=self.product, quantity=2, price=100.00)
        self.sale.total = 200.00
        self.sale.status = 'COMPLETED'
        self.sale.save()

        response = self.client.post(
            reverse('sale_remove_item', args=[self.sale.pk, item.pk]),
            follow=True,
        )

        self.assertTrue(SaleItem.objects.filter(pk=item.pk).exists())
        messages = list(response.context['messages'])
        self.assertTrue(any('venda finalizada' in str(m) for m in messages))

    def test_cancel_pending_sale(self):
        SaleItem.objects.create(sale=self.sale, product=self.product, quantity=2, price=100.00)
        self.sale.total = 200.00
        self.sale.save()

        response = self.client.post(reverse('sale_cancel', args=[self.sale.pk]), follow=True)

        self.sale.refresh_from_db()
        self.product.refresh_from_db()

        self.assertEqual(self.sale.status, 'CANCELED')
        self.assertEqual(self.product.stock, 10)
        self.assertFalse(Transaction.objects.filter(sale=self.sale).exists())
        messages = list(response.context['messages'])
        self.assertTrue(any('Venda cancelada com sucesso' in str(m) for m in messages))

    def test_cancel_completed_sale_is_blocked(self):
        SaleItem.objects.create(sale=self.sale, product=self.product, quantity=2, price=100.00)
        self.sale.total = 200.00
        self.sale.save()
        self.client.post(reverse('sale_finalize', args=[self.sale.pk]))

        response = self.client.post(reverse('sale_cancel', args=[self.sale.pk]), follow=True)

        self.sale.refresh_from_db()
        self.product.refresh_from_db()

        self.assertEqual(self.sale.status, 'COMPLETED')
        self.assertEqual(self.product.stock, 8)
        self.assertEqual(Transaction.objects.filter(sale=self.sale).count(), 1)
        messages = list(response.context['messages'])
        self.assertTrue(any('Apenas vendas pendentes podem ser canceladas' in str(m) for m in messages))

    def test_cancel_already_canceled_sale(self):
        self.sale.status = 'CANCELED'
        self.sale.save()

        response = self.client.post(reverse('sale_cancel', args=[self.sale.pk]), follow=True)

        self.sale.refresh_from_db()
        self.assertEqual(self.sale.status, 'CANCELED')
        messages = list(response.context['messages'])
        self.assertTrue(any('já está cancelada' in str(m) for m in messages))

    def test_cancel_sale_requires_post_and_login(self):
        response = self.client.get(reverse('sale_cancel', args=[self.sale.pk]))
        self.assertEqual(response.status_code, 405)

        self.client.logout()
        response = self.client.post(reverse('sale_cancel', args=[self.sale.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)

    def test_sale_detail_shows_cancel_button_only_for_pending(self):
        cancel_url = reverse('sale_cancel', args=[self.sale.pk])

        response = self.client.get(reverse('sale_detail', args=[self.sale.pk]))
        self.assertContains(response, cancel_url)
        self.assertContains(response, 'Cancelar Venda')

        self.sale.status = 'CANCELED'
        self.sale.save()
        response = self.client.get(reverse('sale_detail', args=[self.sale.pk]))
        self.assertNotContains(response, cancel_url)

        self.sale.status = 'COMPLETED'
        self.sale.save()
        response = self.client.get(reverse('sale_detail', args=[self.sale.pk]))
        self.assertNotContains(response, cancel_url)
