
import os
from langchain.embeddings import init_embeddings
import chromadb

emb_model = init_embeddings(
    model="google_genai:gemini-embedding-2",
    api_key=os.getenv("GEMINI_API_KEY")
)

VECDB_PATH = "./knowledge_base"
db = chromadb.PersistentClient(VECDB_PATH)
VECDB_COLLECTION = "resumes"
collection = db.get_or_create_collection(VECDB_COLLECTION)

while True:
    question = input("Enter your query/job description: ")
    if question == "exit":
        break
    question_emb_vector = emb_model.embed_query(question)
    results = collection.query(question_emb_vector, n_results=3) 
    for i in range(len(results["ids"][0])):
        print(f"Rank: {i+1}")
        print("ID: ", results["ids"][0][i])
        print("Metadata: ", results["metadatas"][0][i])
        print("\nResume: ", results["documents"][0][i])