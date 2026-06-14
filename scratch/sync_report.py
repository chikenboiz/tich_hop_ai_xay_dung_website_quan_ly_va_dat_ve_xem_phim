import os

def main():
    report_path = r"d:\CinemaProject\docs\4_trien_khai_va_kiem_thu.md"
    source_path = r"d:\CinemaProject\docs\kiem_thu_he_thong.md"
    
    with open(source_path, "r", encoding="utf-8") as f:
        source_content = f.read()
        
    # Extract from "## 4.5 KIỂM THỬ HỆ THỐNG" to the end
    start_index = source_content.find("## 4.5 KIỂM THỬ HỆ THỐNG")
    if start_index == -1:
        print("Could not find start header in source file.")
        return
        
    testing_section = source_content[start_index:]
    # Replace the header style to match original
    testing_section = testing_section.replace("## 4.5 KIỂM THỬ HỆ THỐNG (SYSTEM TESTING & VERIFICATION)", "## 4.5 Kiểm thử hệ thống (System Testing & Verification)")
    
    with open(report_path, "r", encoding="utf-8") as f:
        report_content = f.read()
        
    target_start = report_content.find("## 4.5 Kiểm thử hệ thống")
    if target_start == -1:
        print("Could not find target header in report file.")
        return
        
    new_report_content = report_content[:target_start] + testing_section
    
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(new_report_content)
        
    print("Report synchronized successfully.")

if __name__ == "__main__":
    main()
