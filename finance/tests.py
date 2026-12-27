from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.utils import timezone
from .models import Transaction
from sales.models import Sale, Customer

User = get_user_model()

class TransactionModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email='finance@test.com', password='password')
        self.customer = Customer.objects.create(name='Finance Customer')
        self.sale = Sale.objects.create(customer=self.customer, seller=self.user)
        
        self.transaction = Transaction.objects.create(
            description='Test Transaction',
            amount=100.00,
            type='INCOME',
            status='PENDING',
            due_date=timezone.now().date(),
            sale=self.sale
        )

    def test_transaction_creation(self):
        self.assertEqual(self.transaction.amount, 100.00)
        self.assertEqual(self.transaction.type, 'INCOME')
        self.assertEqual(self.transaction.sale, self.sale)
        self.assertIn('Test Transaction', str(self.transaction))

    def test_transaction_status_update(self):
        self.transaction.status = 'PAID'
        self.transaction.paid_date = timezone.now().date()
        self.transaction.save()
        self.assertEqual(self.transaction.status, 'PAID')
        self.assertIsNotNone(self.transaction.paid_date)

class FinanceTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(email='admin@example.com', password='password', role='ADMIN')
        self.seller = User.objects.create_user(email='seller@example.com', password='password', role='SELLER')
        self.client = Client()

    def test_seller_cannot_access_transaction_list(self):
        self.client.login(email='seller@example.com', password='password')
        response = self.client.get(reverse('transaction_list'))
        self.assertEqual(response.status_code, 302)

    def test_admin_can_access_transaction_list(self):
        self.client.login(email='admin@example.com', password='password')
        response = self.client.get(reverse('transaction_list'))
        self.assertEqual(response.status_code, 200)

    def test_seller_cannot_create_transaction(self):
        self.client.login(email='seller@example.com', password='password')
        get_response = self.client.get(reverse('transaction_create'))
        self.assertEqual(get_response.status_code, 302)

        post_response = self.client.post(
            reverse('transaction_create'),
            {
                'description': 'Tentativa Seller',
                'amount': '200.00',
                'type': 'EXPENSE',
                'status': 'PENDING',
                'due_date': timezone.now().date().isoformat(),
            },
        )
        self.assertEqual(post_response.status_code, 302)
        self.assertFalse(Transaction.objects.filter(description='Tentativa Seller').exists())

    def test_admin_can_create_transaction(self):
        self.client.login(email='admin@example.com', password='password')
        get_response = self.client.get(reverse('transaction_create'))
        self.assertEqual(get_response.status_code, 200)

        post_response = self.client.post(
            reverse('transaction_create'),
            {
                'description': 'Receita Admin',
                'amount': '350.00',
                'type': 'INCOME',
                'status': 'PENDING',
                'due_date': timezone.now().date().isoformat(),
            },
        )
        self.assertEqual(post_response.status_code, 302)
        self.assertTrue(Transaction.objects.filter(description='Receita Admin').exists())

    def test_seller_cannot_update_transaction(self):
        tx = Transaction.objects.create(
            description='Aluguel',
            amount=1000.00,
            type='EXPENSE',
            status='PENDING',
            due_date=timezone.now().date(),
        )
        self.client.login(email='seller@example.com', password='password')
        get_response = self.client.get(reverse('transaction_update', args=[tx.pk]))
        self.assertEqual(get_response.status_code, 302)

        post_response = self.client.post(
            reverse('transaction_update', args=[tx.pk]),
            {
                'description': 'Aluguel Alterado',
                'amount': '1200.00',
                'type': 'EXPENSE',
                'status': 'PAID',
                'due_date': timezone.now().date().isoformat(),
            },
        )
        self.assertEqual(post_response.status_code, 302)
        tx.refresh_from_db()
        self.assertEqual(tx.description, 'Aluguel')

    def test_admin_can_update_transaction(self):
        tx = Transaction.objects.create(
            description='Energia',
            amount=300.00,
            type='EXPENSE',
            status='PENDING',
            due_date=timezone.now().date(),
        )
        self.client.login(email='admin@example.com', password='password')
        get_response = self.client.get(reverse('transaction_update', args=[tx.pk]))
        self.assertEqual(get_response.status_code, 200)

        post_response = self.client.post(
            reverse('transaction_update', args=[tx.pk]),
            {
                'description': 'Energia Atualizada',
                'amount': '320.00',
                'type': 'EXPENSE',
                'status': 'PAID',
                'due_date': timezone.now().date().isoformat(),
            },
        )
        self.assertEqual(post_response.status_code, 302)
        tx.refresh_from_db()
        self.assertEqual(tx.description, 'Energia Atualizada')

    def test_seller_cannot_delete_transaction(self):
        # Transaction deletion is admin-only
        tx = Transaction.objects.create(
            description='Servidor Cloud',
            amount=150.00,
            type='EXPENSE',
            status='PENDING',
            due_date=timezone.now().date()
        )
        self.client.login(email='seller@example.com', password='password')
        response = self.client.post(reverse('transaction_delete', args=[tx.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Transaction.objects.filter(pk=tx.pk).exists())

    def test_admin_can_delete_transaction(self):
        tx = Transaction.objects.create(
            description='Material Escritório',
            amount=50.00,
            type='EXPENSE',
            status='PENDING',
            due_date=timezone.now().date()
        )
        self.client.login(email='admin@example.com', password='password')
        response = self.client.post(reverse('transaction_delete', args=[tx.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Transaction.objects.filter(pk=tx.pk).exists())

    def test_create_income_transaction(self):
        tx = Transaction.objects.create(
            description='Consultoria Avulsa',
            amount=500.00,
            type='INCOME',
            status='PAID',
            due_date=timezone.now().date(),
            paid_date=timezone.now().date()
        )
        self.assertEqual(str(tx), 'Consultoria Avulsa - 500.0')
