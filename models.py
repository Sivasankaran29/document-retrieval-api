from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class DocumentMetadata(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    doc_id = db.Column(db.String(10), unique=True, nullable=False)
    filename = db.Column(db.String(200), nullable=False)
    path = db.Column(db.String(300), nullable=False)
    uploaded_at = db.Column(db.DateTime, nullable=False)
    machine_type = db.Column(db.String(100))

    def to_dict(self):
        return {
            "doc_id": self.doc_id,
            "filename": self.filename,
            "path": self.path,
            "uploaded_at": self.uploaded_at.isoformat(),
            "machine_type": self.machine_type
        }
