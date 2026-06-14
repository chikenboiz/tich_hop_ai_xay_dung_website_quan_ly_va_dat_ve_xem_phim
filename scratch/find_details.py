import docx
import sys

sys.stdout.reconfigure(encoding='utf-8')

def find_details(file_path):
    doc = docx.Document(file_path)
    print(f"Searching for '10 bộ' or 'Gemini' in docx paragraphs...")
    for idx, p in enumerate(doc.paragraphs):
        text = p.text
        if "10 bộ" in text or "mới chỉ dừng lại" in text or "Gemini" in text:
            print(f"P {idx}: {text}")
            print("-" * 50)
            
    for t_idx, table in enumerate(doc.tables):
        for r_idx, row in enumerate(table.rows):
            for c_idx, cell in enumerate(row.cells):
                text = cell.text
                if "10 bộ" in text or "mới chỉ dừng lại" in text:
                    print(f"Table {t_idx}, R{r_idx}, C{c_idx}: {text}")
                    print("-" * 50)

if __name__ == "__main__":
    find_details(r"d:\CinemaProject\BÁO CÁO ĐỒ ÁN KHÓA LUẬN TÔT NGHIỆP.docx")
