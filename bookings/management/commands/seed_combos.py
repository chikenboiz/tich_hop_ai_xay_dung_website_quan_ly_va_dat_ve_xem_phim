from django.core.management.base import BaseCommand
from bookings.models import Service

class Command(BaseCommand):
    help = 'Seed CGV and Beta Cinema style combos'

    def handle(self, *args, **kwargs):
        combos = [
            {
                "name": "Combo Solo",
                "price": 69000,
                "description": "1 bắp lớn (ngọt/mặn) + 1 nước ngọt (Pepsi/7Up/Mirinda) cỡ vừa."
            },
            {
                "name": "Combo Couple",
                "price": 99000,
                "description": "1 bắp lớn (ngọt/mặn) + 2 nước ngọt cỡ vừa. Dành cho 2 người."
            },
            {
                "name": "Combo Party",
                "price": 189000,
                "description": "2 bắp lớn + 4 nước ngọt cỡ vừa. Phù hợp cho nhóm bạn."
            },
            {
                "name": "Combo 69k Beta",
                "price": 69000,
                "description": "Combo Tiết Kiệm: 1 bắp nhỏ + 1 nước ngọt nhỏ."
            },
            {
                "name": "Combo Family",
                "price": 249000,
                "description": "3 bắp lớn + 4 nước ngọt + 2 snack. Ưu đãi cho gia đình."
            },
            {
                "name": "Bắp Lẻ (Lớn)",
                "price": 55000,
                "description": "1 phần bắp lớn hương vị tùy chọn (Phô mai +10k, Caramel +10k)."
            },
            {
                "name": "Nước Ngọt (Vừa)",
                "price": 25000,
                "description": "1 ly nước ngọt 32oz (Pepsi, 7Up, Mirinda Cam)."
            }
        ]

        count = 0
        for combo in combos:
            obj, created = Service.objects.update_or_create(
                name=combo["name"],
                defaults={
                    "price": combo["price"],
                    "description": combo["description"]
                }
            )
            if created:
                count += 1
        
        self.stdout.write(self.style.SUCCESS(f'Successfully seeded {len(combos)} services ({count} new).'))
