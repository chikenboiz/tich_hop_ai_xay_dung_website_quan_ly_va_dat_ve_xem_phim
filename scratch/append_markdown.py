import os
import shutil
import re
import docx
import sys
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

# Reconfigure stdout to use utf-8
sys.stdout.reconfigure(encoding='utf-8')

def create_backup(src_path, backup_path):
    print(f"Creating backup of {src_path} to {backup_path}...")
    shutil.copy(src_path, backup_path)

def parse_markdown_table(lines):
    """
    Parses a markdown table block into a list of rows, where each row is a list of cell texts.
    """
    rows = []
    for line in lines:
        line_str = line.strip()
        if not line_str.startswith('|'):
            continue
        # Split by '|' and strip cells, remove first and last empty elements
        cells = [c.strip() for c in line_str.split('|')]
        if len(cells) >= 2:
            # If the line starts with | and ends with | (common), cells[0] and cells[-1] are empty
            if cells[0] == '':
                cells = cells[1:]
            if len(cells) > 0 and cells[-1] == '':
                cells = cells[:-1]
            
            # Check if this is a separator line like |:---|:---|
            is_separator = all(re.match(r'^[\s:-]+$', c) for c in cells)
            if not is_separator:
                rows.append(cells)
    return rows

def format_cell_text(text):
    """
    Cleans up basic markdown in cells (like `<br>`, `**bold**`, `*italic*`, ```code```).
    """
    # Replace <br> or <br/> with newline
    text = re.sub(r'<br\s*/?>', '\n', text)
    # Remove **bold** markdown tags inside cell
    text = re.sub(r'\*\*(.*?)\*\*', r'\1', text)
    # Remove *italic* markdown tags
    text = re.sub(r'\*(.*?)\*', r'\1', text)
    # Remove `code` tags
    text = re.sub(r'`(.*?)`', r'\1', text)
    return text

def append_md_to_docx(doc, md_path, heading_shift):
    print(f"Processing {md_path}...")
    if not os.path.exists(md_path):
        print(f"Warning: File {md_path} does not exist!")
        return

    with open(md_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Split content into paragraphs/blocks
    # We will process line by line to handle headers, lists, code blocks, and tables.
    lines = content.split('\n')
    
    in_code_block = False
    code_block_lines = []
    
    in_table = False
    table_lines = []
    
    i = 0
    while i < len(lines):
        line = lines[i]
        line_strip = line.strip()
        
        # 1. Handle code blocks
        if line_strip.startswith('```'):
            if in_code_block:
                # End of code block
                in_code_block = False
                # Add code block to document
                p = doc.add_paragraph()
                p.paragraph_format.left_indent = Pt(20)
                p.paragraph_format.space_before = Pt(6)
                p.paragraph_format.space_after = Pt(6)
                
                run = p.add_run('\n'.join(code_block_lines))
                run.font.name = 'Courier New'
                run.font.size = Pt(9.5)
                run.font.color.rgb = RGBColor(80, 80, 80)
                
                code_block_lines = []
            else:
                # Start of code block
                in_code_block = True
            i += 1
            continue
            
        if in_code_block:
            code_block_lines.append(line)
            i += 1
            continue
            
        # 2. Handle tables
        if line_strip.startswith('|'):
            if not in_table:
                in_table = True
                table_lines = [line]
            else:
                table_lines.append(line)
            i += 1
            continue
        else:
            if in_table:
                in_table = False
                # Parse and add the table to docx
                table_rows = parse_markdown_table(table_lines)
                if table_rows:
                    num_rows = len(table_rows)
                    num_cols = max(len(r) for r in table_rows)
                    
                    # Add table
                    t = doc.add_table(rows=num_rows, cols=num_cols)
                    t.style = 'Table Grid'
                    
                    for r_idx, row_data in enumerate(table_rows):
                        row = t.rows[r_idx]
                        for c_idx, cell_data in enumerate(row_data):
                            if c_idx < len(row.cells):
                                cell = row.cells[c_idx]
                                cell.text = format_cell_text(cell_data)
                                
                                # Format header row
                                if r_idx == 0:
                                    for paragraph in cell.paragraphs:
                                        for run in paragraph.runs:
                                            run.bold = True
                                            run.font.size = Pt(10)
                                else:
                                    for paragraph in cell.paragraphs:
                                        for run in paragraph.runs:
                                            run.font.size = Pt(9.5)
                                            
                    doc.add_paragraph() # Spacing after table
                table_lines = []
        
        # 3. Handle headings
        heading_match = re.match(r'^(#{1,6})\s+(.*)$', line_strip)
        if heading_match:
            hashes = heading_match.group(1)
            title = heading_match.group(2).strip()
            
            # Remove basic markdown formatting in headings (like bold, links)
            title = re.sub(r'\*\*(.*?)\*\*', r'\1', title)
            title = re.sub(r'\[(.*?)\]\(.*?\)', r'\1', title)
            
            level = len(hashes) + heading_shift
            # Clamp level to Word limits (1 to 9)
            level = max(1, min(9, level))
            
            doc.add_heading(title, level=level)
            i += 1
            continue
            
        # 4. Handle lists (bullet lists)
        list_match = re.match(r'^([\s]*)[-\*+]\s+(.*)$', line)
        if list_match:
            indent = len(list_match.group(1))
            text = list_match.group(2).strip()
            text = format_cell_text(text)
            
            try:
                p = doc.add_paragraph(style='List Bullet')
                run_text = text
            except KeyError:
                p = doc.add_paragraph()
                run_text = "• " + text
                
            p.paragraph_format.left_indent = Pt(15 * (indent // 2 + 1))
            p.paragraph_format.space_after = Pt(3)
            
            run = p.add_run(run_text)
            run.font.size = Pt(11)
            i += 1
            continue
            
        # 5. Handle numbered lists
        num_list_match = re.match(r'^([\s]*)(\d+)\.\s+(.*)$', line)
        if num_list_match:
            indent = len(num_list_match.group(1))
            num_prefix = num_list_match.group(2)
            text = num_list_match.group(3).strip()
            text = format_cell_text(text)
            
            try:
                p = doc.add_paragraph(style='List Number')
                run_text = text
            except KeyError:
                p = doc.add_paragraph()
                run_text = f"{num_prefix}. {text}"
                
            p.paragraph_format.left_indent = Pt(15 * (indent // 2 + 1))
            p.paragraph_format.space_after = Pt(3)
            
            run = p.add_run(run_text)
            run.font.size = Pt(11)
            i += 1
            continue
            
        # 6. Handle standard paragraphs
        if line_strip:
            # Clean up line markdown
            clean_line = format_cell_text(line_strip)
            
            # Check if this is an image placeholder e.g. ![caption](/path/to/img)
            img_match = re.match(r'^!\[(.*?)\]\((.*?)\)$', line_strip)
            if img_match:
                caption = img_match.group(1)
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = p.add_run(f"[Hình ảnh: {caption}]")
                run.bold = True
                run.font.size = Pt(10.5)
                run.font.color.rgb = RGBColor(128, 128, 128)
            else:
                p = doc.add_paragraph()
                p.paragraph_format.space_after = Pt(6)
                p.paragraph_format.line_spacing = 1.2
                
                # Check for blockquotes
                if line_strip.startswith('>'):
                    p.paragraph_format.left_indent = Pt(20)
                    clean_line = clean_line.lstrip('>').strip()
                    run = p.add_run(clean_line)
                    run.italic = True
                    run.font.color.rgb = RGBColor(100, 100, 100)
                else:
                    run = p.add_run(clean_line)
                
                run.font.size = Pt(11)
                
        i += 1

def main():
    docx_path = r"d:\CinemaProject\docs\BÁO CÁO ĐỒ ÁN KHÓA LUẬN TÔT NGHIỆP.docx"
    backup_path = r"d:\CinemaProject\docs\BÁO CÁO ĐỒ ÁN KHÓA LUẬN TÔT NGHIỆP_Backup.docx"

    # 1. Khôi phục từ backup nếu tồn tại để tránh ghi đè lặp lại, ngược lại tạo backup mới
    if os.path.exists(backup_path):
        print(f"Restoring clean document from backup: {backup_path}")
        shutil.copy(backup_path, docx_path)
    else:
        create_backup(docx_path, backup_path)
    
    # 2. Mở file Word
    print("Opening Word document...")
    doc = docx.Document(docx_path)
    
    # 3. Loại bỏ sạch sẽ tất cả các phần tử (đoạn văn, bảng) từ mục 3.5 trở đi để ghi đè mới
    body = doc.element.body
    start_deleting = False
    elements_to_remove = []
    
    for child in body:
        if child.tag.endswith('p'):
            p = docx.text.paragraph.Paragraph(child, doc)
            if "3.5" in p.text and "hoạt động" in p.text.lower():
                start_deleting = True
        if start_deleting:
            elements_to_remove.append(child)
            
    print(f"Removing {len(elements_to_remove)} old elements from section 3.5 onwards...")
    for elem in elements_to_remove:
        body.remove(elem)
    
    # 4. Danh sách các file markdown cần chèn theo thứ tự
    md_files = [
        (r"d:\CinemaProject\docs\3.5_bieu_do_hoat_dong.md", 1), # dịch heading: Markdown Heading 1 (#) -> Word Heading 2
        (r"d:\CinemaProject\docs\3.6_thiet_ke_kien_truc_he_thong.md", 1),
        (r"d:\CinemaProject\docs\3.7_3.8_thiet_ke_co_so_du_lieu_va_so_do_lop.md", 1),
        (r"d:\CinemaProject\docs\4_trien_khai_va_kiem_thu.md", 0), # dịch heading: Markdown Heading 1 (#) -> Word Heading 1
        (r"d:\CinemaProject\docs\5_ket_luan_va_huong_phat_trien.md", 0)
    ]
    
    # 5. Chèn nội dung của từng file
    for md_path, shift in md_files:
        append_md_to_docx(doc, md_path, shift)
        
    # 6. Lưu file Word hoàn thiện
    print("Saving completed Word document...")
    doc.save(docx_path)
    print("Process finished successfully!")

if __name__ == "__main__":
    main()
