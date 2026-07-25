from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import UserProfile
from catalog.models import Category, Product, UnitOfMeasure
from inventory.models import MovementType, StockTransfer, StockTransferLine, apply_stock_change
from partners.models import Customer, Supplier
from purchasing.models import PurchaseOrder, PurchaseOrderLine
from sales.models import SalesOrder, SalesOrderLine
from warehouses.models import BinLocation, Warehouse, Zone


class Command(BaseCommand):
    help = 'Load sample warehouses, products, partners, and open orders.'

    def handle(self, *args, **options):
        if Product.objects.exists():
            self.stdout.write(self.style.WARNING('Catalog already has products. Skipping.'))
            return

        admin, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'ops@dockline.local',
                'first_name': 'Maya',
                'last_name': 'Hassan',
                'is_staff': True,
                'is_superuser': True,
            },
        )
        if created:
            admin.set_password('admin123')
            admin.save()
        UserProfile.objects.get_or_create(
            user=admin,
            defaults={'role': UserProfile.Role.ADMIN, 'display_name': 'Maya Hassan'},
        )

        clerk, created = User.objects.get_or_create(
            username='clerk',
            defaults={
                'email': 'clerk@dockline.local',
                'first_name': 'Omar',
                'last_name': 'Farid',
                'is_staff': True,
            },
        )
        if created:
            clerk.set_password('clerk123')
            clerk.save()
        UserProfile.objects.get_or_create(
            user=clerk,
            defaults={'role': UserProfile.Role.CLERK, 'display_name': 'Omar Farid'},
        )

        cairo = Warehouse.objects.create(
            code='CAI-01',
            name='Cairo Central DC',
            address_line='14 Industrial Zone, Ring Road',
            city='Cairo',
            phone='+20 2 5550 2100',
            notes='Main inbound dock.',
        )
        alex = Warehouse.objects.create(
            code='ALX-01',
            name='Alexandria Branch',
            address_line='Warehouse 3, El-Max Port Road',
            city='Alexandria',
            phone='+20 3 4441 8800',
        )
        for wh, zones in (
            (cairo, [('recv', 'Receiving'), ('bulk', 'Bulk'), ('pick', 'Pick face')]),
            (alex, [('recv', 'Receiving'), ('pick', 'Pick face')]),
        ):
            for code, name in zones:
                zone = Zone.objects.create(warehouse=wh, code=code, name=name)
                BinLocation.objects.create(zone=zone, code=f'{code.upper()}-A01')
                BinLocation.objects.create(zone=zone, code=f'{code.upper()}-A02')

        each = UnitOfMeasure.objects.create(code='EA', name='Each')
        box = UnitOfMeasure.objects.create(code='BOX', name='Box')
        roll = UnitOfMeasure.objects.create(code='ROLL', name='Roll')

        fasteners = Category.objects.create(name='Fasteners', description='Bolts, nuts, washers')
        elect = Category.objects.create(name='Electrical', description='Cable and fittings')
        safety = Category.objects.create(name='Safety', description='PPE and site protection')
        tools = Category.objects.create(name='Hand tools', description='Trade tools')

        products = [
            Product(
                sku='FST-M8-50',
                name='Hex bolt M8 x 50mm',
                category=fasteners,
                unit=box,
                barcode='6281001000011',
                cost_price=Decimal('18.50'),
                sell_price=Decimal('27.00'),
                reorder_level=Decimal('40'),
                reorder_qty=Decimal('120'),
                description='Grade 8.8 zinc plated, 100 pcs/box.',
            ),
            Product(
                sku='FST-W8',
                name='Flat washer M8',
                category=fasteners,
                unit=box,
                barcode='6281001000028',
                cost_price=Decimal('6.25'),
                sell_price=Decimal('9.80'),
                reorder_level=Decimal('50'),
                reorder_qty=Decimal('200'),
            ),
            Product(
                sku='EL-NYM-2.5',
                name='NYM cable 3x2.5mm',
                category=elect,
                unit=roll,
                barcode='6281002000117',
                cost_price=Decimal('420.00'),
                sell_price=Decimal('560.00'),
                reorder_level=Decimal('15'),
                reorder_qty=Decimal('40'),
                description='100m drum, indoor fixed wiring.',
            ),
            Product(
                sku='EL-MCB-16A',
                name='MCB 16A single pole',
                category=elect,
                unit=each,
                barcode='6281002000223',
                cost_price=Decimal('45.00'),
                sell_price=Decimal('68.00'),
                reorder_level=Decimal('80'),
                reorder_qty=Decimal('200'),
            ),
            Product(
                sku='SF-HLMT-Y',
                name='Safety helmet yellow',
                category=safety,
                unit=each,
                barcode='6281003000314',
                cost_price=Decimal('55.00'),
                sell_price=Decimal('89.00'),
                reorder_level=Decimal('25'),
                reorder_qty=Decimal('60'),
            ),
            Product(
                sku='SF-GLV-L',
                name='Leather work gloves L',
                category=safety,
                unit=box,
                barcode='6281003000420',
                cost_price=Decimal('95.00'),
                sell_price=Decimal('140.00'),
                reorder_level=Decimal('20'),
                reorder_qty=Decimal('50'),
                description='12 pairs per box.',
            ),
            Product(
                sku='TL-ADJ-10',
                name='Adjustable wrench 10 inch',
                category=tools,
                unit=each,
                barcode='6281004000518',
                cost_price=Decimal('110.00'),
                sell_price=Decimal('165.00'),
                reorder_level=Decimal('12'),
                reorder_qty=Decimal('30'),
            ),
            Product(
                sku='TL-TAPEMEAS',
                name='Tape measure 5m',
                category=tools,
                unit=each,
                barcode='6281004000624',
                cost_price=Decimal('28.00'),
                sell_price=Decimal('45.00'),
                reorder_level=Decimal('30'),
                reorder_qty=Decimal('100'),
            ),
        ]
        Product.objects.bulk_create(products)
        products = list(Product.objects.order_by('sku'))
        by_sku = {p.sku: p for p in products}

        Supplier.objects.bulk_create([
            Supplier(
                code='SUP-RMD',
                name='Ramadan Fastener Trading',
                contact_name='Hana Selim',
                email='orders@ramadanfasteners.eg',
                phone='+20 2 3331 0900',
                payment_terms='Net 30',
                address='10th of Ramadan City',
            ),
            Supplier(
                code='SUP-DELTA-CBL',
                name='Delta Cable Industries',
                contact_name='Karim Nabil',
                email='sales@deltacable.eg',
                phone='+20 2 3377 4411',
                payment_terms='Net 45',
            ),
            Supplier(
                code='SUP-GUARD',
                name='GuardTech Safety Supply',
                contact_name='Lina Adel',
                email='buy@guardtech.eg',
                phone='+20 100 555 2211',
                payment_terms='Net 15',
            ),
        ])
        suppliers = {s.code: s for s in Supplier.objects.all()}

        Customer.objects.bulk_create([
            Customer(
                code='CUS-NILE',
                name='Nile Build Contractors',
                contact_name='Youssef Kamal',
                email='procurement@nilebuild.eg',
                phone='+20 100 222 8899',
                credit_limit=Decimal('250000'),
                billing_address='New Cairo',
                shipping_address='Site office, New Administrative Capital',
            ),
            Customer(
                code='CUS-DELTA',
                name='Delta Marine Services',
                contact_name='Sara Lotfy',
                email='stores@deltamarine.eg',
                phone='+20 3 4800 1122',
                credit_limit=Decimal('120000'),
                shipping_address='Alexandria shipyard stores',
            ),
            Customer(
                code='CUS-URBAN',
                name='Urban Fit-Out Co.',
                contact_name='Tarek Younis',
                email='buy@urbanfit.eg',
                phone='+20 122 777 3344',
                credit_limit=Decimal('80000'),
            ),
        ])
        customers = {c.code: c for c in Customer.objects.all()}

        cairo_stock = {
            'FST-M8-50': Decimal('160'),
            'FST-W8': Decimal('220'),
            'EL-NYM-2.5': Decimal('48'),
            'EL-MCB-16A': Decimal('210'),
            'SF-HLMT-Y': Decimal('18'),
            'SF-GLV-L': Decimal('35'),
            'TL-ADJ-10': Decimal('22'),
            'TL-TAPEMEAS': Decimal('70'),
        }
        alex_stock = {
            'EL-MCB-16A': Decimal('55'),
            'SF-HLMT-Y': Decimal('12'),
            'TL-TAPEMEAS': Decimal('25'),
            'FST-M8-50': Decimal('40'),
        }
        for sku, qty in cairo_stock.items():
            apply_stock_change(
                product=by_sku[sku],
                warehouse=cairo,
                quantity_delta=qty,
                movement_type=MovementType.ADJUSTMENT,
                reference='OPENING',
                notes='Opening balance',
                user=admin,
            )
        for sku, qty in alex_stock.items():
            apply_stock_change(
                product=by_sku[sku],
                warehouse=alex,
                quantity_delta=qty,
                movement_type=MovementType.ADJUSTMENT,
                reference='OPENING',
                notes='Opening balance',
                user=admin,
            )

        po = PurchaseOrder.objects.create(
            number='PO-2024-0142',
            supplier=suppliers['SUP-GUARD'],
            warehouse=cairo,
            status=PurchaseOrder.Status.ORDERED,
            order_date=timezone.localdate(),
            expected_date=timezone.localdate(),
            notes='PPE top-up for Nile Build sites.',
            created_by=admin,
        )
        PurchaseOrderLine.objects.create(
            purchase_order=po,
            product=by_sku['SF-HLMT-Y'],
            quantity_ordered=Decimal('60'),
            unit_cost=Decimal('55.00'),
        )
        PurchaseOrderLine.objects.create(
            purchase_order=po,
            product=by_sku['SF-GLV-L'],
            quantity_ordered=Decimal('40'),
            unit_cost=Decimal('95.00'),
        )

        so = SalesOrder.objects.create(
            number='SO-2024-0881',
            customer=customers['CUS-NILE'],
            warehouse=cairo,
            status=SalesOrder.Status.CONFIRMED,
            order_date=timezone.localdate(),
            notes='Stage-1 materials for tower core.',
            created_by=admin,
        )
        SalesOrderLine.objects.create(
            sales_order=so,
            product=by_sku['FST-M8-50'],
            quantity_ordered=Decimal('20'),
            unit_price=Decimal('27.00'),
        )
        SalesOrderLine.objects.create(
            sales_order=so,
            product=by_sku['EL-NYM-2.5'],
            quantity_ordered=Decimal('8'),
            unit_price=Decimal('560.00'),
        )
        SalesOrderLine.objects.create(
            sales_order=so,
            product=by_sku['TL-ADJ-10'],
            quantity_ordered=Decimal('4'),
            unit_price=Decimal('165.00'),
        )

        transfer = StockTransfer.objects.create(
            number='TR-2024-0037',
            source=cairo,
            destination=alex,
            status=StockTransfer.Status.DRAFT,
            notes='Rebalance Alexandria pick face for Delta Marine.',
            created_by=admin,
        )
        StockTransferLine.objects.create(
            transfer=transfer,
            product=by_sku['EL-NYM-2.5'],
            quantity=Decimal('6'),
        )
        StockTransferLine.objects.create(
            transfer=transfer,
            product=by_sku['SF-GLV-L'],
            quantity=Decimal('8'),
        )

        self.stdout.write(self.style.SUCCESS('Sample data loaded.'))
        self.stdout.write('Default users: admin / admin123, clerk / clerk123')
