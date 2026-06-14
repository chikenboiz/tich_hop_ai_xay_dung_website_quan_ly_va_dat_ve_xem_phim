import docx
import sys

sys.stdout.reconfigure(encoding='utf-8')

def find_limitations(file_path):
    doc = docx.Document(file_path)
    print(f"Total paragraphs: {len(doc.paragraphs)}")
    
    # Search for terms related to limitations/future development in docx
    search_terms = ["hạn chế", "lỗi tồn tại", "chỉ mới", "chưa được", "tiếp theo", "phát triển", "chatbot"]
    
    for idx, p in enumerate(doc.paragraphs):
        text = p.text.strip()
        if not text:
            continue
        # Check if the paragraph is in Chapter 4 or 5 (usually after paragraph 800)
        if idx > 900:
            for term in search_terms:
                if term.lower() in text.lower():
                    print(f"P {idx} [{term}]: {text}")
                    print("-" * 50)
                    break

if __name__ == "__main__":
    find_limitations(r"d:\CinemaProject\BÁO CÁO ĐỒ ÁN KHÓA LUẬN TÔT NGHIỆP.docx")
