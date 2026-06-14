import docx
import sys

sys.stdout.reconfigure(encoding='utf-8')

def print_end(file_path):
    doc = docx.Document(file_path)
    print(f"Total paragraphs: {len(doc.paragraphs)}")
    for idx in range(1200, len(doc.paragraphs)):
        p = doc.paragraphs[idx]
        print(f"P {idx} ({p.style.name}): {p.text}")
        print("-" * 50)

if __name__ == "__main__":
    print_end(r"d:\CinemaProject\BÁO CÁO ĐỒ ÁN KHÓA LUẬN TÔT NGHIỆP.docx")
