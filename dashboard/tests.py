import datetime
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from inventory.models import Product, Service
from sales.models import Customer, Sale, SaleItem

from .models import Organization

User = get_user_model()

class DashboardViewTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email='dashboard@test.com', password='password')
        self.client = Client()

    def test_dashboard_redirects_anonymous(self):
        response = self.client.get(reverse('index'))
        self.assertNotEqual(response.status_code, 200)
        # Should redirect to login
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)

    def test_dashboard_access_authenticated(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('index'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'dashboard/index.html')

class DashboardTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(email='admin@example.com', password='password')
        self.seller = User.objects.create_user(email='seller@example.com', password='password', role='SELLER')
        self.client = Client()

    def test_organization_singleton(self):
        org1 = Organization.load()
        org1.name = "Atena Comércio"
        org1.save()

        org2 = Organization.load()
        self.assertEqual(org2.name, "Atena Comércio")
        self.assertEqual(org1.pk, 1)
        self.assertEqual(org2.pk, 1)

    def test_superuser_creation(self):
        self.assertTrue(self.admin.is_staff)
        self.assertTrue(self.admin.is_superuser)
        self.assertEqual(self.admin.role, 'ADMIN')

    def test_seller_cannot_access_user_list(self):
        self.client.login(email='seller@example.com', password='password')
        response = self.client.get(reverse('user_list'))
        self.assertEqual(response.status_code, 302)

    def test_admin_can_access_user_list(self):
        self.client.login(email='admin@example.com', password='password')
        response = self.client.get(reverse('user_list'))
        self.assertEqual(response.status_code, 200)

    def test_dashboard_charts_endpoint(self):
        self.client.login(email='admin@example.com', password='password')
        response = self.client.get(reverse('dashboard_charts_data'))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn('sales_chart', data)
        self.assertIn('cash_flow_chart', data)
        self.assertIn('top_products_chart', data)
        self.assertIn('mix_chart', data)


class DashboardCompletedSalesFilterTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_superuser(email='metrics@example.com', password='password')
        self.client = Client()
        self.client.force_login(self.user)
        self.customer = Customer.objects.create(name='Cliente Teste')
        self.product_completed = Product.objects.create(
            name='Produto Finalizado',
            sku='PROD-COMP',
            price=Decimal('50.00'),
            stock=20,
        )
        self.product_pending = Product.objects.create(
            name='Produto Pendente',
            sku='PROD-PEND',
            price=Decimal('80.00'),
            stock=20,
        )
        self.product_canceled = Product.objects.create(
            name='Produto Cancelado',
            sku='PROD-CANC',
            price=Decimal('90.00'),
            stock=20,
        )
        self.service = Service.objects.create(
            name='Servico Teste',
            price=Decimal('100.00'),
        )
        self.today_dt = timezone.make_aware(
            datetime.datetime.combine(timezone.now().date(), datetime.time(12, 0))
        )

    def _create_sale(self, status, total):
        sale = Sale.objects.create(
            customer=self.customer,
            seller=self.user,
            status=status,
            total=Decimal(total),
        )
        Sale.objects.filter(pk=sale.pk).update(created_at=self.today_dt)
        sale.refresh_from_db()
        return sale

    def test_index_kpis_only_include_completed_sales(self):
        self._create_sale('COMPLETED', '100.00')
        self._create_sale('COMPLETED', '200.00')
        self._create_sale('PENDING', '500.00')
        self._create_sale('CANCELED', '800.00')

        response = self.client.get(reverse('index'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['sales_today_amount'], Decimal('300.00'))
        self.assertEqual(response.context['average_ticket'], Decimal('150.00'))
        self.assertEqual(response.context['pending_orders_count'], 1)

    def test_index_kpis_ignore_pending_and_canceled_when_no_completed_sales(self):
        self._create_sale('PENDING', '500.00')
        self._create_sale('CANCELED', '800.00')

        response = self.client.get(reverse('index'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['sales_today_amount'], 0)
        self.assertEqual(response.context['average_ticket'], 0)
        self.assertEqual(response.context['pending_orders_count'], 1)

    def test_charts_data_only_includes_completed_sales(self):
        completed_sale = self._create_sale('COMPLETED', '300.00')
        pending_sale = self._create_sale('PENDING', '500.00')
        canceled_sale = self._create_sale('CANCELED', '800.00')

        SaleItem.objects.create(
            sale=completed_sale,
            product=self.product_completed,
            quantity=3,
            price=Decimal('50.00'),
        )
        SaleItem.objects.create(
            sale=completed_sale,
            service=self.service,
            quantity=2,
            price=Decimal('75.00'),
        )
        SaleItem.objects.create(
            sale=pending_sale,
            product=self.product_pending,
            quantity=10,
            price=Decimal('80.00'),
        )
        SaleItem.objects.create(
            sale=pending_sale,
            product=self.product_completed,
            quantity=5,
            price=Decimal('50.00'),
        )
        SaleItem.objects.create(
            sale=pending_sale,
            service=self.service,
            quantity=4,
            price=Decimal('100.00'),
        )
        SaleItem.objects.create(
            sale=canceled_sale,
            product=self.product_canceled,
            quantity=20,
            price=Decimal('90.00'),
        )
        SaleItem.objects.create(
            sale=canceled_sale,
            service=self.service,
            quantity=6,
            price=Decimal('100.00'),
        )

        response = self.client.get(reverse('dashboard_charts_data'))
        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertEqual(data['sales_chart']['data'], [300.0])
        self.assertEqual(data['top_products_chart']['labels'], ['Produto Finalizado'])
        self.assertEqual(data['top_products_chart']['data'], [3])
        self.assertEqual(data['mix_chart']['labels'], ['Produtos', 'Serviços'])
        self.assertEqual(data['mix_chart']['data'], [3, 2])

    def test_charts_data_empty_when_only_pending_and_canceled_sales(self):
        pending_sale = self._create_sale('PENDING', '500.00')
        canceled_sale = self._create_sale('CANCELED', '800.00')

        SaleItem.objects.create(
            sale=pending_sale,
            product=self.product_pending,
            quantity=4,
            price=Decimal('80.00'),
        )
        SaleItem.objects.create(
            sale=canceled_sale,
            service=self.service,
            quantity=2,
            price=Decimal('100.00'),
        )

        response = self.client.get(reverse('dashboard_charts_data'))
        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertEqual(data['sales_chart']['labels'], [])
        self.assertEqual(data['sales_chart']['data'], [])
        self.assertEqual(data['top_products_chart']['labels'], [])
        self.assertEqual(data['top_products_chart']['data'], [])
        self.assertEqual(data['mix_chart']['data'], [0, 0])
