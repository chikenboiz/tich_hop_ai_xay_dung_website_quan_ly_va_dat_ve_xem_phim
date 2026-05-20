from django.core.management.base import BaseCommand
from bookings.models import TicketPriceConfig

class Command(BaseCommand):
    help = 'Thiết lập bảng giá vé cơ sở cho rạp phim'

    def handle(self, *args, **kwargs):
        pricing_data = [
            # 2D
            {'format_type': '2D', 'seat_type': 'REGULAR', 'price': 50000},
            {'format_type': '2D', 'seat_type': 'VIP', 'price': 65000},
            {'format_type': '2D', 'seat_type': 'COUPLE', 'price': 120000},
            # 3D
            {'format_type': '3D', 'seat_type': 'REGULAR', 'price': 70000},
            {'format_type': '3D', 'seat_type': 'VIP', 'price': 90000},
            {'format_type': '3D', 'seat_type': 'COUPLE', 'price': 160000},
            # IMAX
            {'format_type': 'IMAX', 'seat_type': 'REGULAR', 'price': 100000},
            {'format_type': 'IMAX', 'seat_type': 'VIP', 'price': 130000},
            {'format_type': 'IMAX', 'seat_type': 'COUPLE', 'price': 250000},
        ]

        for item in pricing_data:
            obj, created = TicketPriceConfig.objects.update_or_create(
                format_type=item['format_type'],
                seat_type=item['seat_type'],
                defaults={'price': item['price']}
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f"Created: {obj}"))
            else:
                self.stdout.write(f"Updated: {obj}")

        self.stdout.write(self.style.SUCCESS('--- Finished setting up TicketPriceConfig ---'))
