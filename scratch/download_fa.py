import os
import urllib.request
import zipfile
import shutil

def download_and_extract():
    url = "https://github.com/FortAwesome/Font-Awesome/releases/download/6.5.1/fontawesome-free-6.5.1-web.zip"
    zip_path = "fa.zip"
    dest_dir = "d:/CinemaProject/bookings/static/bookings/fontawesome"
    
    print("Downloading FontAwesome...")
    urllib.request.urlretrieve(url, zip_path)
    print("Downloaded successfully. Extracting...")
    
    # Extract
    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
        zip_ref.extractall("fa_temp")
        
    # Move files
    # Inside fa_temp, there is fontawesome-free-6.5.1-web
    src_dir = "fa_temp/fontawesome-free-6.5.1-web"
    
    if os.path.exists(dest_dir):
        shutil.rmtree(dest_dir)
    os.makedirs(dest_dir, exist_ok=True)
    
    # Copy css/all.min.css and webfonts folder
    os.makedirs(os.path.join(dest_dir, "css"), exist_ok=True)
    shutil.copy(os.path.join(src_dir, "css/all.min.css"), os.path.join(dest_dir, "css/all.min.css"))
    shutil.copytree(os.path.join(src_dir, "webfonts"), os.path.join(dest_dir, "webfonts"))
    
    print("Clean up temp files...")
    os.remove(zip_path)
    shutil.rmtree("fa_temp")
    print("FontAwesome installed successfully at bookings/static/bookings/fontawesome!")

if __name__ == "__main__":
    download_and_extract()
