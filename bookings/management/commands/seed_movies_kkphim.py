import os
import requests
import re
from django.core.management.base import BaseCommand
from django.core.files.base import ContentFile
from django.utils.text import slugify
from bookings.models import Movie
from django.utils import timezone

class Command(BaseCommand):
    help = 'Seed 20 movies from kkphim.com'

    def handle(self, *args, **kwargs):
        movies_data = [
            {
                "title": "Bào Thai Quỷ Quái (The Demon's Baby)",
                "description": "Vào đời cổ Trung Quốc có rất nhiều đạo giáo bí mật, nhất là vào đời Mãn Thanh. Một nhóm tà giáo dùng ma thuật để hồi sinh các linh hồn quỷ dữ. Rất may họ đã bị quan phủ bao vây, mời đại sư Long Thiện bắt 5 con ma nhốt vào 5 cái bình cổ và dùng tượng Phật vàng trấn áp. Tuy nhiên, nếu có cơ hội, những tà linh này sẽ tìm cách sống lại để tàn hại nhân gian.",
                "poster_url": "https://phimimg.com/upload/vod/20260505-1/6ea64b8874e35175b9db14000b97145e.jpg",
                "trailer_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                "director": "Kant Leung Wang-Fat",
                "cast": "Annie Wu, Anthony Wong Chau-Sang, Chu Ben-Ke, Elvis Tsui Kam-Kong, Emotion Cheung Kam-Ching",
                "duration": 85,
                "release_date": "1998-01-01",
                "age_limit": "C18",
                "rating": 2.7
            },
            {
                "title": "Kinh Doanh Táo Bạo (Phần 1) (Naughty Business - Season 1)",
                "description": "Khi chồng mình rơi vào trạng thái hôn mê, Nines — một bà nội trợ truyền thống — đã biến công việc kinh doanh của gia đình thành cửa hàng video dành cho người lớn đầu tiên tại Valladolid để cứu vãn kinh tế gia đình.",
                "poster_url": "https://phimimg.com/upload/vod/20260505-1/5eb96fd239a40406e48ad6b9ad635e5e.jpg",
                "trailer_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                "director": "Andrea Jaurrieta, Laura M. Campos, Núria Gago",
                "cast": "Malena Alterio, Álvaro Mel, Celia Morán, Aina Picarolo, Chani Martín, David Castillo",
                "duration": 34,
                "release_date": "2026-01-01",
                "age_limit": "C18",
                "rating": 3.7
            },
            {
                "title": "Tái Xuất (Phần 3) (The Comeback - Season 3)",
                "description": "Đối với Valerie Cherish, không có cái giá nào là quá đắt để có thể níu giữ ánh hào quang sân khấu. Tuyệt vọng trong việc hồi sinh sự nghiệp đang lụi tàn, cô đồng ý trở thành ngôi sao trong một chương trình truyền hình thực tế.",
                "poster_url": "https://phimimg.com/upload/vod/20260422-1/3156ab3b727ceb2a0001a99c28454826.jpg",
                "trailer_url": "https://www.youtube.com/watch?v=p1rVpVCNBgE",
                "director": "Michael Patrick King",
                "cast": "Lisa Kudrow, Laura Silverman, Damian Young",
                "duration": 30,
                "release_date": "2026-01-01",
                "age_limit": "P",
                "rating": 3.6
            },
            {
                "title": "Lâng Lâng (Phê Pha) (Phần 3) (Euphoria - Season 3)",
                "description": "Một nhóm học sinh trung học đang lần tìm hướng đi trong tình yêu và tình bạn giữa một thế giới tràn đầy ma túy, tình dục, đau khổ và truyền thông xã hội hỗn loạn.",
                "poster_url": "https://phimimg.com/upload/vod/20260420-1/c2a8041decf522c54931a4bb799c797e.jpg",
                "trailer_url": "https://www.youtube.com/watch?v=I1wmAQN_caY",
                "director": "Sam Levinson",
                "cast": "Zendaya, Hunter Schafer, Sydney Sweeney, Jacob Elordi, Alexa Demie, Maude Apatow",
                "duration": 56,
                "release_date": "2026-01-01",
                "age_limit": "C18",
                "rating": 4.1
            },
            {
                "title": "Mê Hoặc (Fascination)",
                "description": "Lin Moqing giả mạo danh tính để thao túng và huấn luyện Lan Hewei như một phần trong kế hoạch tính toán nhằm chống lại gia tộc quyền lực của anh ta. Nhưng Lan Hewei chứng tỏ mình mạnh mẽ hơn nhiều so với dự đoán.",
                "poster_url": "https://phimimg.com/upload/vod/20260430-1/fcc032d77f4ffb0d2c9531e60f55313c.jpg",
                "trailer_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                "director": "Zhang Ao",
                "cast": "Ren Yunjie, Qi Yandi, Gao Tianni, Liu Yanqiao, Wu Shengqi",
                "duration": 18,
                "release_date": "2026-01-01",
                "age_limit": "C16",
                "rating": 0
            },
            {
                "title": "Nhà Hai Chủ (Whispering Spirit)",
                "description": "Một gia đình nhỏ vì không đủ điều kiện đã phải mua một căn nhà mà người dân xung quanh đồn đoán rằng có nhiều điều kỳ lạ tâm linh. Liệu gia đình sẽ đối mặt với ngôi nhà nhiều 'chủ' này như thế nào?",
                "poster_url": "https://phimimg.com/upload/vod/20260505-1/4c29c1c9b3b5d893b35719977e5d22bc.jpg",
                "trailer_url": "https://www.youtube.com/watch?v=DBJcGuXXVOE",
                "director": "Trần Duy Linh, Phạm Trung Hiếu",
                "cast": "Kim Phương, Trâm Anh, Kim Hải, Tạ Lâm, Thụy Mười, Mộc Trà",
                "duration": 102,
                "release_date": "2025-01-01",
                "age_limit": "C18",
                "rating": 0
            },
            {
                "title": "Thôn Phệ Tinh Không Movie: Quyết Chiến Nguyên Thủy Tinh",
                "description": "La Phong đối mặt với các thế lực dị tộc mạnh mẽ như Cơ Giới tộc, Yêu tộc, Côn trùng tộc trong trận chiến long trời lở đất trên Nguyên Thủy Tinh để bảo vệ danh dự nhân loại.",
                "poster_url": "https://phimimg.com/upload/vod/20260505-1/b1c0b05eb398b839f293dccdbaabe21d.jpg",
                "trailer_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                "director": "邵官华 (Shao Guan Hua)",
                "cast": "Zhao Qianjing, Wen Liu, Lei Wu, Chang Xu, Zhang Lei",
                "duration": 91,
                "release_date": "2026-01-01",
                "age_limit": "P",
                "rating": 3.5
            },
            {
                "title": "Tình Yêu Như Tuyết Trên Đỉnh Thiên Sơn (Millennium Love)",
                "description": "Sau một hành động cấm kỵ để cứu tiên nữ Yuyao, quan lại thiên đình Lu Siyuan bị đày đọa luân hồi nhiều lần, gắn kết số phận của họ qua nhiều kiếp sống trước các thế lực thù hận.",
                "poster_url": "https://phimimg.com/upload/vod/20260505-1/21e684bfca16c3521b52cfcaab99d731.jpg",
                "trailer_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                "director": "Đang cập nhật",
                "cast": "Kan Linna, Xing Ze, Zu Kaer",
                "duration": 14,
                "release_date": "2026-01-01",
                "age_limit": "P",
                "rating": 0
            },
            {
                "title": "Xưởng Phép Thuật (Witch Hat Atelier)",
                "description": "Trong một thế giới nơi phép thuật là đặc quyền bẩm sinh, Coco khám phá ra cách khác để trở thành phù thủy – để rồi bị cuốn vào trung tâm của cuộc chiến có thể định hình lại xã hội.",
                "poster_url": "https://phimimg.com/upload/vod/20260407-1/3bb5bc3b3643a8ebc77c97b3c86fdf96.jpg",
                "trailer_url": "https://www.youtube.com/watch?v=mYsEtZGnxzI",
                "director": "Đang cập nhật",
                "cast": "Rena Motomura, Natsuki Hanae, Hibiku Yamamura, Kurumi Haruki, Hika Tsukishiro",
                "duration": 24,
                "release_date": "2026-01-01",
                "age_limit": "P",
                "rating": 5.0
            },
            {
                "title": "Dục Vọng Thầm Kín (Cánh Chim Giấu Tình) (Whisper of Desire)",
                "description": "Shen, con gái của một gia đình thương gia giàu có, bị ép gả cho Phoem – một người đàn ông toan tính. Cuộc sống của cô sụp đổ khi Phoem trở nên xa cách. Liệu cô có thể chạy trốn để bắt đầu lại?",
                "poster_url": "https://phimimg.com/upload/vod/20260428-1/10603d35b81405c8b633a0a1b56e7fb2.jpg",
                "trailer_url": "https://www.youtube.com/watch?v=VPBoHUtxtvY",
                "director": "Đang cập nhật",
                "cast": "Henry Myron, Veerinsara Tangkitsuvanich, Thanapat Kawila, Akaravin Nanthipat, Sinjai Plengpanich",
                "duration": 60,
                "release_date": "2026-01-01",
                "age_limit": "C16",
                "rating": 0
            },
            # New Batch
            {
                "title": "Tan Vỡ Vì Tình",
                "description": "Alisa lên kế hoạch trả thù một nhà tư bản mà cô tin là kẻ đứng sau cái chết của mẹ mình. Tuy nhiên, trong quá trình thực hiện kế hoạch, cô lại đem lòng yêu chính con gái của kẻ thù, khiến cô rơi vào giằng xé giữa tình yêu và sự trả thù.",
                "poster_url": "https://phimimg.com/upload/vod/20260331-1/56388fa096e170dbba84cbb4ab5d3699.jpg",
                "trailer_url": "https://www.youtube.com/watch?v=ILVAJdF1gVU",
                "director": "Đang cập nhật",
                "cast": "Supaporn Malisorn, Pariya Piyapanopas, Yarinda Bunnag, Gandhi Wasuvitchayagit, Peerapol Kijreunpiromsuk, Supoj Janjareonborn",
                "duration": 66,
                "release_date": "2026-01-01",
                "age_limit": "P",
                "rating": 0
            },
            {
                "title": "Pháo Hoa",
                "description": "Những bông pháo hoa rực rỡ bùng nổ trên bầu trời đêm, cũng là lúc câu chuyện tình yêu của họ bắt đầu với những cung bậc cảm xúc đan xen giữa hy vọng và tiếc nuối.",
                "poster_url": "https://phimimg.com/upload/vod/20260424-1/03a956be879d74945d81ce4e4606782c.jpg",
                "trailer_url": "https://www.youtube.com/watch?v=A_0uV5iG5l0",
                "director": "Đang cập nhật",
                "cast": "Đang cập nhật",
                "duration": 30,
                "release_date": "2026-01-01",
                "age_limit": "P",
                "rating": 0
            },
            {
                "title": "Phạm Vi 800m",
                "description": "Câu chuyện về những nỗ lực vượt qua giới hạn bản thân và khát vọng chinh phục vinh quang của các vận động viên điền kinh trên đường chạy 800m đầy thử thách.",
                "poster_url": "https://phimimg.com/upload/vod/20260423-1/321852f3607076d3381488c9735d1f56.jpg",
                "trailer_url": "https://www.youtube.com/watch?v=YpX-V6lUu2I",
                "director": "Đang cập nhật",
                "cast": "Đang cập nhật",
                "duration": 115,
                "release_date": "2026-01-01",
                "age_limit": "P",
                "rating": 0
            },
            {
                "title": "Nghịch Thiên Chí Tôn",
                "description": "Một thiếu niên bị hãm hại, gia tộc bị diệt môn, sau khi trọng sinh đã quyết tâm tu luyện để báo thù và trở thành vị chí tôn mạnh nhất thiên hạ.",
                "poster_url": "https://phimimg.com/upload/vod/20210720/387445c71d6438f2255776a3e20ec422.jpg",
                "trailer_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                "director": "Đang cập nhật",
                "cast": "Đang cập nhật",
                "duration": 20,
                "release_date": "2021-01-01",
                "age_limit": "P",
                "rating": 0
            },
            {
                "title": "Mật Ngữ Kỷ",
                "description": "Trong một thế giới huyền bí, những mật ngữ cổ xưa nắm giữ sức mạnh vô hạn. Cuộc hành trình khám phá những bí ẩn đằng sau các mật ngữ này bắt đầu khi những thế lực tà ác trỗi dậy.",
                "poster_url": "https://phimimg.com/upload/vod/20260330-1/e27300c14c5c7923758156db3645a272.jpg",
                "trailer_url": "https://www.youtube.com/watch?v=8p_hS2_N6-U",
                "director": "Đang cập nhật",
                "cast": "Đang cập nhật",
                "duration": 15,
                "release_date": "2026-01-01",
                "age_limit": "P",
                "rating": 0
            },
            {
                "title": "Lớp Học Của Tae Ri",
                "description": "Một giáo viên trẻ đầy nhiệt huyết đến nhận công tác tại một ngôi trường vùng sâu vùng xa, nơi cô phải đối mặt với nhiều khó khăn nhưng cũng nhận được những bài học quý giá về tình người.",
                "poster_url": "https://phimimg.com/upload/vod/20260421-1/971f114674395e86976ce73361421c7e.jpg",
                "trailer_url": "https://www.youtube.com/watch?v=FmS3u7S4v_M",
                "director": "Đang cập nhật",
                "cast": "Đang cập nhật",
                "duration": 120,
                "release_date": "2026-01-01",
                "age_limit": "P",
                "rating": 0
            },
            {
                "title": "Lật Ngược Cuộc Đời",
                "description": "Chàng trai trẻ Trương Tiểu Bắc rơi vào bước đường cùng, nhưng bất ngờ có được chiếc chìa khóa thay đổi số phận khi hoán đổi cuộc đời với Thịnh Nguyên Châu, từ đó mở ra những tình huống dở khóc dở cười.",
                "poster_url": "https://phimimg.com/upload/vod/20260420-1/ce2259a1837f23b905c9d241dc0fccf8.jpg",
                "trailer_url": "https://www.youtube.com/watch?v=GkBWLvblxGg",
                "director": "Tiết Miêu",
                "cast": "Vương Thụy Xương, Tào Ân Tề, Thích Nghiễn Địch",
                "duration": 15,
                "release_date": "2026-01-01",
                "age_limit": "P",
                "rating": 0
            },
            {
                "title": "Lão Tổ Luyện Thể Mạnh Nhất Lịch Sử",
                "description": "Một vị lão tổ tu luyện nhục thân đến mức cực hạn, bất tử bất diệt, sau hàng vạn năm bế quan đã trở lại để chấn hưng tông môn và dạy bảo những hậu bối kiêu ngạo.",
                "poster_url": "https://phimimg.com/upload/vod/20260330-1/a24d55301889759c991e1d234a5d3f23.jpg",
                "trailer_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                "director": "Đang cập nhật",
                "cast": "Đang cập nhật",
                "duration": 15,
                "release_date": "2026-01-01",
                "age_limit": "P",
                "rating": 0
            },
            {
                "title": "Tình Yêu Không Có Cổ Tích",
                "description": "Phim phản ánh những hiện thực khốc liệt và những góc khuất của tình yêu trong thế giới hiện đại, nơi mà những cái kết có hậu không phải lúc nào cũng tồn tại.",
                "poster_url": "https://phimimg.com/upload/vod/20260422-1/59435f795908b87ce381ef515db52668.jpg",
                "trailer_url": "https://www.youtube.com/watch?v=Jm-G9N-Zf0M",
                "director": "Đang cập nhật",
                "cast": "Đang cập nhật",
                "duration": 120,
                "release_date": "2026-01-01",
                "age_limit": "P",
                "rating": 0
            },
            {
                "title": "Hiệp Sĩ Mặt Nạ ZEZTZ",
                "description": "Kamen Rider Zeztz xoay quanh một người hùng có năng lực điều khiển giấc mơ. Baku chính là người duy nhất có thể chiến đấu trong mơ để bảo vệ nhân loại và giấc ngủ của họ khỏi thế lực đen tối.",
                "poster_url": "https://phimimg.com/upload/vod/20260501-1/975d4a13511874b786c5f7823f790240.jpg",
                "trailer_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                "director": "Kazuya Kamihoriuchi",
                "cast": "Jay Kabira, Kenta Mishima, Koichi Yamadera, Maho Horiguchi, Miki Yagi, Rina Onuki, Ryutaro Imai, Yuki Furukawa",
                "duration": 22,
                "release_date": "2025-01-01",
                "age_limit": "P",
                "rating": 0
            }
        ]

        count = 0
        for data in movies_data:
            slug = slugify(data['title'])[:50]
            movie, created = Movie.objects.update_or_create(
                title=data['title'],
                defaults={
                    'slug': slug,
                    'description': data['description'],
                    'trailer_url': data['trailer_url'],
                    'director': data['director'],
                    'cast': data['cast'],
                    'duration': data['duration'],
                    'release_date': data['release_date'],
                    'age_limit': data['age_limit'],
                    'vote_average': data['rating'],
                }
            )

            if created or not movie.poster:
                try:
                    self.stdout.write(f"Processing movie {count+1}...")
                    response = requests.get(data['poster_url'])
                    if response.status_code == 200:
                        file_name = f"{slug}.jpg"
                        movie.poster.save(file_name, ContentFile(response.content), save=True)
                except Exception as e:
                    self.stdout.write(self.style.WARNING(f"Failed to download poster for movie {count+1}"))

            if created:
                count += 1
                self.stdout.write(self.style.SUCCESS(f"Created movie {count}"))
            else:
                self.stdout.write(self.style.SUCCESS(f"Updated a movie"))

        self.stdout.write(self.style.SUCCESS(f'Successfully seeded {len(movies_data)} movies ({count} new).'))
