import os

def file_exists(file_path):
    return os.path.exists(file_path)

def save_file(file, upload_dir, doc_id):
    filename = file.filename
    path = os.path.join(upload_dir, filename)
    file.save(path)
    return filename, path