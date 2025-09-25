# ingest.py
import pandas as pd
import ast
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_qdrant import QdrantVectorStore
from qdrant_client.models import Distance

# Load and preprocess SNOMED data
df = pd.read_csv("data/snomed_final.txt", sep="\t")
df['term'] = df['term'].apply(ast.literal_eval)    # Convert string representation of list to actual list
df['Description'] = df['Description'].apply(ast.literal_eval)
df['content'] = df.apply(
    lambda row: f"{row['PreferredName']}. {'; '.join(row['term'])}. {' '.join(row['Description'])}",
    axis=1
)

# Convert to LangChain Documents
documents = [
    Document(
        page_content=row['content'],
        metadata={"conceptId": row['conceptId'], "PreferredName": row['PreferredName']}
    )
    for _, row in df.iterrows()
]

# Set up embedding model (BAAI/bge-large-en)
embedding_model = HuggingFaceEmbeddings(
    model_name="BAAI/bge-large-en",
    model_kwargs={"device": "cpu"},  # Use 'cuda' for GPU
    encode_kwargs={"normalize_embeddings": True}
)

# Create vector store directly with URL
vector_store = QdrantVectorStore.from_documents(
    documents=documents,
    embedding=embedding_model,
    url="http://localhost:6333",
    collection_name="snomed-medical",
    distance=Distance.COSINE
)

print("✅ Qdrant vector store created successfully.")