import os
import shutil
import sys

# Reconfigure stdout to use utf-8
sys.stdout.reconfigure(encoding='utf-8')

def main():
    root_dir = r"d:\CinemaProject"
    docs_dir = os.path.join(root_dir, "docs")
    
    # 1. Tạo thư mục docs nếu chưa tồn tại
    if not os.path.exists(docs_dir):
        print(f"Creating directory: {docs_dir}")
        os.makedirs(docs_dir)
        
    # Danh sách các tệp cần di chuyển vào docs/
    files_to_move = [
        "3.3.3_dac_ta_uc_quan_trong.md",
        "3.5_bieu_do_hoat_dong.md",
        "3.6_thiet_ke_kien_truc_he_thong.md",
        "3.7_3.8_thiet_ke_co_so_du_lieu_va_so_do_lop.md",
        "4_trien_khai_va_kiem_thu.md",
        "5_ket_luan_va_huong_phat_trien.md",
        "Admin_Features.md",
        "BÁO CÁO ĐỒ ÁN KHÓA LUẬN TÔT NGHIỆP.docx",
        "BÁO CÁO ĐỒ ÁN KHÓA LUẬN TÔT NGHIỆP_Backup.docx",
        "Lỗi cần sửa.md",
        "Phan_Tich_Use_Case.md",
        "UC_BieuDo_CinemaPro.md",
        "UC_PlantUML_CinemaPro.md",
        "bổ sung.txt",
        "cau_truc_bao_cao.md",
        "dactausecase.md",
        "kiem_thu_he_thong.md",
        "quy_trinh_nghiep_vu.md"
    ]
    
    # 2. Di chuyển các tệp
    for file_name in files_to_move:
        src = os.path.join(root_dir, file_name)
        dst = os.path.join(docs_dir, file_name)
        if os.path.exists(src):
            print(f"Moving {file_name} to docs/...")
            # If destination already exists, remove it first to avoid copy error
            if os.path.exists(dst):
                os.remove(dst)
            shutil.move(src, dst)
            
    # 3. Cập nhật đường dẫn trong scratch/sync_report.py
    sync_script = os.path.join(root_dir, "scratch", "sync_report.py")
    if os.path.exists(sync_script):
        print("Updating paths in sync_report.py...")
        with open(sync_script, "r", encoding="utf-8") as f:
            content = f.read()
            
        # Thay đổi đường dẫn
        content = content.replace(r'report_path = r"d:\CinemaProject\4_trien_khai_va_kiem_thu.md"', r'report_path = r"d:\CinemaProject\docs\4_trien_khai_va_kiem_thu.md"')
        content = content.replace(r'source_path = r"d:\CinemaProject\kiem_thu_he_thong.md"', r'source_path = r"d:\CinemaProject\docs\kiem_thu_he_thong.md"')
        
        with open(sync_script, "w", encoding="utf-8") as f:
            f.write(content)
            
    # 4. Cập nhật đường dẫn trong scratch/append_markdown.py
    append_script = os.path.join(root_dir, "scratch", "append_markdown.py")
    if os.path.exists(append_script):
        print("Updating paths in append_markdown.py...")
        with open(append_script, "r", encoding="utf-8") as f:
            content = f.read()
            
        content = content.replace(r'docx_path = r"d:\CinemaProject\BÁO CÁO ĐỒ ÁN KHÓA LUẬN TÔT NGHIỆP.docx"', r'docx_path = r"d:\CinemaProject\docs\BÁO CÁO ĐỒ ÁN KHÓA LUẬN TÔT NGHIỆP.docx"')
        content = content.replace(r'backup_path = r"d:\CinemaProject\BÁO CÁO ĐỒ ÁN KHÓA LUẬN TÔT NGHIỆP_Backup.docx"', r'backup_path = r"d:\CinemaProject\docs\BÁO CÁO ĐỒ ÁN KHÓA LUẬN TÔT NGHIỆP_Backup.docx"')
        
        content = content.replace(r'd:\CinemaProject\3.5_bieu_do_hoat_dong.md', r'd:\CinemaProject\docs\3.5_bieu_do_hoat_dong.md')
        content = content.replace(r'd:\CinemaProject\3.6_thiet_ke_kien_truc_he_thong.md', r'd:\CinemaProject\docs\3.6_thiet_ke_kien_truc_he_thong.md')
        content = content.replace(r'd:\CinemaProject\3.7_3.8_thiet_ke_co_so_du_lieu_va_so_do_lop.md', r'd:\CinemaProject\docs\3.7_3.8_thiet_ke_co_so_du_lieu_va_so_do_lop.md')
        content = content.replace(r'd:\CinemaProject\4_trien_khai_va_kiem_thu.md', r'd:\CinemaProject\docs\4_trien_khai_va_kiem_thu.md')
        content = content.replace(r'd:\CinemaProject\5_ket_luan_va_huong_phat_trien.md', r'd:\CinemaProject\docs\5_ket_luan_va_huong_phat_trien.md')
        
        with open(append_script, "w", encoding="utf-8") as f:
            f.write(content)
            
    print("Project directory reorganized successfully!")

if __name__ == "__main__":
    main()
