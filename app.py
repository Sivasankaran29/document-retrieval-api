# ----------------------------- app.py -----------------------------
from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from database.models import db, DocumentMetadata
from datetime import datetime
import os
import random
from utils.file_handler import save_file, file_exists
from utils.extractor import extract_text
from utils.chunker import chunk_text
from utils.embedder import embed_chunks
from utils.vector_db import store_embeddings, delete_vectors, search_vectors

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///metadata.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'uploads'
db.init_app(app)

from database.models import DocumentMetadata

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

def generate_unique_doc_id():
    while True:
        doc_id = str(random.randint(1000, 9999))
        exists = DocumentMetadata.query.filter_by(doc_id=doc_id).first()
        if not exists:
            return doc_id
        
@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({"error": "No file part in request"}), 400

    file = request.files.get('file')
    if file.filename == '':
        return jsonify({"error": "No selected file"}), 400

    machine_type = request.form.get('machine_type')
    overwrite = request.form.get('overwrite', 'false').lower() == 'true'

    file_path = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)

    if file_exists(file_path) and not overwrite:
        doc = DocumentMetadata.query.filter_by(filename=file.filename).first()
        if doc:
            return jsonify({"doc_id": doc.doc_id, "status": "already exists"})
        else:
            return jsonify({"status": "already exists (file on disk, not in DB)"}), 409

    # Save file
    doc_id = generate_unique_doc_id()
    filename, saved_path = save_file(file, app.config['UPLOAD_FOLDER'], doc_id)

    # Extract text
    text = extract_text(saved_path)
    if not text:
        return jsonify({"error": "Failed to extract text."}), 500

    # Chunk and embed
    chunks = chunk_text(text)
    embeddings = embed_chunks(chunks)

    # Store in vector DB
    store_embeddings(doc_id, filename, chunks, embeddings)

    # Save metadata
    if overwrite:
        DocumentMetadata.query.filter_by(filename=filename).delete()

    metadata = DocumentMetadata(
        doc_id=doc_id,
        filename=filename,
        path=saved_path,
        uploaded_at=datetime.utcnow(),
        machine_type=machine_type
    )
    db.session.add(metadata)
    db.session.commit()

    return jsonify({"doc_id": doc_id, "status": "uploaded"})

@app.route('/append', methods=['PATCH'])
def append_to_doc():
    doc_id = request.form.get('doc_id')
    file = request.files.get('file')
    text = request.form.get('text')
    machine_type = request.form.get('machine_type')

    if not doc_id:
        return jsonify({"error": "doc_id is required"}), 400

    doc = DocumentMetadata.query.filter_by(doc_id=doc_id).first()
    if not doc:
        return jsonify({"status": "doc_id does not exist"}), 404

    # Extract new text
    if file:
        filename, path, _ = save_file(file, app.config['UPLOAD_FOLDER'])
        new_text = extract_text(path)
    elif text:
        new_text = text
    else:
        return jsonify({"error": "Either file or text must be provided"}), 400

    if not new_text.strip():
        return jsonify({"error": "Empty text"}), 400

    # Chunk + Embed
    new_chunks = chunk_text(new_text)
    new_embeddings = embed_chunks(new_chunks)

    # Append to vector DB
    store_embeddings(doc_id, doc.filename, new_chunks, new_embeddings, append=True)

    # Update metadata
    if machine_type:
        doc.machine_type = machine_type
    doc.uploaded_at = datetime.utcnow()
    db.session.commit()

    return jsonify({"status": "appended", "doc_id": doc_id})

@app.route('/delete', methods=['DELETE'])
def delete_document():
    doc_id = request.args.get('doc_id')
    filename = request.args.get('filename')
    force = request.args.get('force', 'false').lower() == 'true'

    if not doc_id and not filename:
        return jsonify({"error": "doc_id or filename required"}), 400

    query = DocumentMetadata.query
    if doc_id:
        doc = query.filter_by(doc_id=doc_id).first()
    elif filename:
        doc = query.filter_by(filename=filename).first()

    if not doc and not force:
        return jsonify({"status": f"{doc_id or filename} not found"}), 404

    delete_vectors(doc_id or (doc.doc_id if doc else None))

    if doc:
        db.session.delete(doc)
        db.session.commit()

    if doc and os.path.exists(doc.path):
        os.remove(doc.path)

    return jsonify({
        "doc_id": doc_id or (doc.doc_id if doc else None),
        "status": "deleted"
    })

@app.route('/retrieve', methods=['GET'])
def retrieve_similar_chunks():
    query = request.args.get('query')
    top_k = int(request.args.get('top_k', 3))
    machine_type = request.args.get('machine_type')

    if not query:
        return jsonify({"error": "Query is required"}), 400

    results = search_vectors(query, top_k=top_k)

    response = []
    for item in results:
        doc = DocumentMetadata.query.filter_by(doc_id=item['doc_id']).first()
        if machine_type and doc and doc.machine_type != machine_type:
            continue
        result = {
            "doc_id": item['doc_id'],
            "chunk_id": item['chunk_id'],
            "text": item['text'],
            "score": item['score'],
            "metadata": doc.to_dict() if doc else None
        }
        response.append(result)

    return jsonify({"results": response})

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)


