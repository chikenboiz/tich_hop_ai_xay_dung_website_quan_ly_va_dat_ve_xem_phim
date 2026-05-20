import requests
from django.core.management.base import BaseCommand
from django.core.files.base import ContentFile
from django.utils.text import slugify
from bookings.models import Movie

# All known title → poster_url mappings consolidated from seed scripts
POSTER_MAP = {
    "Bào Thai Quỷ Quái (The Demon's Baby)": "https://phimimg.com/upload/vod/20260505-1/6ea64b8874e35175b9db14000b97145e.jpg",
    "Kinh Doanh Táo Bạo (Phần 1) (Naughty Business - Season 1)": "https://phimimg.com/upload/vod/20260505-1/5eb96fd239a40406e48ad6b9ad635e5e.jpg",
    "Tái Xuất (Phần 3) (The Comeback - Season 3)": "https://phimimg.com/upload/vod/20260422-1/3156ab3b727ceb2a0001a99c28454826.jpg",
    "Lâng Lâng (Phê Pha) (Phần 3) (Euphoria - Season 3)": "https://phimimg.com/upload/vod/20260420-1/c2a8041decf522c54931a4bb799c797e.jpg",
    "Mê Hoặc (Fascination)": "https://phimimg.com/upload/vod/20260430-1/fcc032d77f4ffb0d2c9531e60f55313c.jpg",
    "Nhà Hai Chủ (Whispering Spirit)": "https://phimimg.com/upload/vod/20260505-1/4c29c1c9b3b5d893b35719977e5d22bc.jpg",
    "Thôn Phệ Tinh Không Movie: Quyết Chiến Nguyên Thủy Tinh": "https://phimimg.com/upload/vod/20260505-1/b1c0b05eb398b839f293dccdbaabe21d.jpg",
    "Tình Yêu Như Tuyết Trên Đỉnh Thiên Sơn (Millennium Love)": "https://phimimg.com/upload/vod/20260505-1/21e684bfca16c3521b52cfcaab99d731.jpg",
    "Xưởng Phép Thuật (Witch Hat Atelier)": "https://phimimg.com/upload/vod/20260407-1/3bb5bc3b3643a8ebc77c97b3c86fdf96.jpg",
    "Dục Vọng Thầm Kín (Cánh Chim Giấu Tình) (Whisper of Desire)": "https://phimimg.com/upload/vod/20260428-1/10603d35b81405c8b633a0a1b56e7fb2.jpg",
    "Tan Vỡ Vì Tình": "https://phimimg.com/upload/vod/20260331-1/56388fa096e170dbba84cbb4ab5d3699.jpg",
    "Pháo Hoa": "https://phimimg.com/upload/vod/20260424-1/03a956be879d74945d81ce4e4606782c.jpg",
    "Phạm Vi 800m": "https://phimimg.com/upload/vod/20260423-1/321852f3607076d3381488c9735d1f56.jpg",
    "Nghịch Thiên Chí Tôn": "https://phimimg.com/upload/vod/20210720/387445c71d6438f2255776a3e20ec422.jpg",
    "Mật Ngữ Kỷ": "https://phimimg.com/upload/vod/20260330-1/e27300c14c5c7923758156db3645a272.jpg",
    "Lớp Học Của Tae Ri": "https://phimimg.com/upload/vod/20260421-1/971f114674395e86976ce73361421c7e.jpg",
    "Lật Ngược Cuộc Đời": "https://phimimg.com/upload/vod/20260420-1/ce2259a1837f23b905c9d241dc0fccf8.jpg",
    "Lão Tổ Luyện Thể Mạnh Nhất Lịch Sử": "https://phimimg.com/upload/vod/20260330-1/a24d55301889759c991e1d234a5d3f23.jpg",
    "Tình Yêu Không Có Cổ Tích": "https://phimimg.com/upload/vod/20260422-1/59435f795908b87ce381ef515db52668.jpg",
    "Hiệp Sĩ Mặt Nạ ZEZTZ": "https://phimimg.com/upload/vod/20260501-1/975d4a13511874b786c5f7823f790240.jpg",
    # Coming soon movies
    "Bù Nhìn Bóng Đêm (The Scarecrow)": "https://phimimg.com/upload/vod/20260421-1/f650d2178218b84e7277bdafbf2a95b9.jpg",
    "Trò Đùa Huyết Thống (Bloodline Game)": "https://phimimg.com/upload/vod/20260411-1/1e05fe777dd325484caeac8f4d4d972e.jpg",
    "Bóng Ma Hạnh Phúc (The Ghost Of Happiness)": "https://phimimg.com/upload/vod/20260411-1/e846238c395ac0fea302be8b608ddab0.jpg",
    "Yêu Được Chưa (Let's Begin Again)": "https://phimimg.com/upload/vod/20260428-1/d563a77898b12886e0cc5eea272f1745.jpg",
    "Thị Trấn Ác Mộng (Phần 4) (FROM (Season 4))": "https://phimimg.com/upload/vod/20260423-1/95cb687835c1321b9ebc17330ecbd20d.jpg",
}


class Command(BaseCommand):
    help = 'Download missing poster images for all movies in the database'

    def add_arguments(self, parser):
        parser.add_argument(
            '--force',
            action='store_true',
            help='Re-download poster even if one already exists',
        )

    def handle(self, *args, **options):
        force = options['force']
        movies = Movie.objects.all()
        ok = 0
        skipped = 0
        failed = 0
        unknown = 0

        self.stdout.write(f"Found {movies.count()} movies in database.\n")

        for movie in movies:
            title_safe = movie.title.encode('ascii', 'replace').decode('ascii')

            if movie.poster and not force:
                skipped += 1
                self.stdout.write(f"  [SKIP]  {title_safe} -- already has poster")
                continue

            poster_url = POSTER_MAP.get(movie.title)
            if not poster_url:
                unknown += 1
                self.stdout.write(f"WARNING:  [???]   {title_safe} -- no poster URL in map")
                continue

            try:
                self.stdout.write(f"  [DL]    {title_safe}")
                resp = requests.get(poster_url, timeout=15)
                if resp.status_code == 200:
                    slug = slugify(movie.title)[:50]
                    movie.poster.save(f"{slug}.jpg", ContentFile(resp.content), save=True)
                    ok += 1
                    self.stdout.write(f"          OK - Saved")
                else:
                    failed += 1
                    self.stdout.write(f"          FAIL - HTTP {resp.status_code}")
            except Exception as e:
                failed += 1
                self.stdout.write(f"          FAIL - Error: {e}")

        self.stdout.write("\n" + "=" * 50)
        self.stdout.write(f"Done: {ok} downloaded, {skipped} skipped, {failed} failed, {unknown} unknown.")
