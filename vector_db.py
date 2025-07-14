import chromadb
from chromadb.config import Settings
from utils.embedder import model, embed_query

client = chromadb.HttpClient(host="localhost", port=8000)
collection = client.get_or_create_collection("documents")

def store_embeddings(doc_id, filename, chunks, embeddings, append=False):
    for i, (chunk, embed) in enumerate(zip(chunks, embeddings)):
        collection.add(
            ids=[f"{doc_id}_{i}"],
            documents=[chunk],
            embeddings=[embed],
            metadatas=[{
                "doc_id": doc_id,
                "chunk_id": i,
                "filename": filename
            }]
        )

def delete_vectors(doc_id):
    results = collection.get(where={"doc_id": doc_id})
    ids_to_delete = results['ids'] if 'ids' in results else []
    if ids_to_delete:
        collection.delete(ids=ids_to_delete)

def search_vectors(query_text, top_k=3):
    # Use the updated embed_query method for correct formatting
    query_embed = embed_query(query_text).tolist()

    results = collection.query(
        query_embeddings=[query_embed],
        n_results=top_k
    )

    matches = []
    for i in range(len(results['ids'][0])):
        matches.append({
            "doc_id": results['metadatas'][0][i]['doc_id'],
            "chunk_id": results['metadatas'][0][i]['chunk_id'],
            "text": results['documents'][0][i],
            "score": results['distances'][0][i]
        })

    # Sort by ascending distance (higher similarity = lower distance)
    return sorted(matches, key=lambda x: x['score'])
