# app.py
import os
from dotenv import load_dotenv
from langchain_qdrant import QdrantVectorStore
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_anthropic import ChatAnthropic
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser
from qdrant_client import QdrantClient

# Load environment variables
load_dotenv()

# Verify API key is loaded
if not os.getenv("ANTHROPIC_API_KEY"):
    raise ValueError("ANTHROPIC_API_KEY not found in environment variables. Please check your .env file.")

# Set up retriever from Qdrant
embedding_model = HuggingFaceEmbeddings(
    model_name="BAAI/bge-large-en",
    model_kwargs={"device": "cpu"},
    encode_kwargs={"normalize_embeddings": True}
)

# Initialize vector store with direct URL connection
qdrant_client = QdrantClient(url="http://localhost:6333")

vector_store = QdrantVectorStore(
    collection_name="snomed-medical",
    embedding=embedding_model,
    client=qdrant_client,
)

retriever = vector_store.as_retriever(search_kwargs={"k": 5})

# Initialize Claude with current model
llm = ChatAnthropic(
    model="claude-3-5-sonnet-20241022",
    api_key=os.getenv("ANTHROPIC_API_KEY")
)

# Create a RAG prompt template
prompt = ChatPromptTemplate.from_template(
    """
You are a medical assistant that helps identify potential medical conditions based on symptoms.
Use the provided SNOMED CT medical concepts to give accurate information.

Context from SNOMED CT database:
{context}

User Query: {question}

Please provide a helpful response based on the medical concepts above. Include relevant SNOMED concept IDs when applicable.
Always remind users to consult healthcare professionals for proper diagnosis.

Respond ONLY in the following JSON format:
{{
    "description": "<your response here>",
    "snomed_concepts": ["<conceptId1>", "<conceptId2>"]
}}
"""
)

# prompt = ChatPromptTemplate.from_template("""You are computer assitanat""")


# Format retrieved documents
def format_docs(docs):
    return "\n\n".join([
        f"Concept ID: {doc.metadata['conceptId']}\n"
        f"Preferred Name: {doc.metadata['PreferredName']}\n"
        f"Content: {doc.page_content}"
        for doc in docs
    ])

# Build RAG Chain using LCEL
rag_chain = (
    {
        "context": retriever | format_docs,
        "question": RunnablePassthrough()
    }
    | prompt
    | llm
    | StrOutputParser()
)

# Sample user query
query = "There is a  ?"

# Get response from RAG chain
response = rag_chain.invoke(query)

# Get source documents separately for display
retrieved_docs = retriever.invoke(query)

# Output
print("\n📌 AI Response:")
print(response)
print("\n🔍 Top Retrieved SNOMED Concepts:")
for doc in retrieved_docs:
    print(f"→ {doc.metadata['conceptId']} - {doc.metadata['PreferredName']}")