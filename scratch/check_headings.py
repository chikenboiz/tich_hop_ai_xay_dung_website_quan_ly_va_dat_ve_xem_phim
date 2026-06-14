import docx
import sys

sys.stdout.reconfigure(encoding='utf-8')

def check_headings(file_path):
    doc = docx.Document(file_path)
    print("--- HEADINGS IN DOCX ---")
    for idx, p in enumerate(doc.paragraphs):
        style_name = p.style.name
        if style_name.startswith("Heading") or p.text.strip().isupper() or (p.text.strip().startswith("Chương") or p.text.strip().startswith("CHƯƠNG")):
            text = p.text.strip()
            if text:
                print(f"P {idx} ({style_name}): {text}")

if __name__ == "__main__":
    check_headings(r"d:\CinemaProject\BÁO CÁO ĐỒ ÁN KHÓA LUẬN TÔT NGHIỆP.docx")
