from sentence_transformers import SentenceTransformer

model = SentenceTransformer('intfloat/multilingual-e5-base')

def embed_chunks(chunks):
    # Prefix each chunk with "passage:"
    return model.encode([f"passage: {chunk}" for chunk in chunks])

def embed_query(text):
    # Prefix query with "query:"
    return model.encode(f"query: {text}")