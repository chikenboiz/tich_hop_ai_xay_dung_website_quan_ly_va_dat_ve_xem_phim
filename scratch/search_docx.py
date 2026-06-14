import docx
import sys

# Reconfigure stdout to use utf-8
sys.stdout.reconfigure(encoding='utf-8')

def search_docx(file_path):
    doc = docx.Document(file_path)
    print(f"Total paragraphs: {len(doc.paragraphs)}")
    print(f"Total tables: {len(doc.tables)}")
    
    keywords = ["Gemini", "chatbot", "10 bộ", "tối ưu hóa", "hạn chế"]
    
    print("\n--- SEARCHING PARAGRAPHS ---")
    for i, p in enumerate(doc.paragraphs):
        text = p.text
        for kw in keywords:
            if kw.lower() in text.lower():
                print(f"Paragraph {i} [{kw}]: {text[:150]}...")
                break
                
    print("\n--- SEARCHING TABLES ---")
    for t_idx, table in enumerate(doc.tables):
        for r_idx, row in enumerate(table.rows):
            for c_idx, cell in enumerate(row.cells):
                text = cell.text
                for kw in keywords:
                    if kw.lower() in text.lower():
                        print(f"Table {t_idx}, Row {r_idx}, Cell {c_idx} [{kw}]: {text[:150]}...")
                        break

if __name__ == "__main__":
    search_docx(r"d:\CinemaProject\BÁO CÁO ĐỒ ÁN KHÓA LUẬN TÔT NGHIỆP.docx")
