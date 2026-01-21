"""Index runbook documents into pgvector"""
import json
from pathlib import Path
from typing import List, Dict
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_community.vectorstores import PGVector
from langchain_core.documents import Document
import logging
import os

logger = logging.getLogger(__name__)

class RunbookIndexer:
    """
    Indexes runbook documents into pgvector.

    Documents are embedded and stored for semantic search.
    """

    def __init__(self, connection_string: str, collection_name: str):
        self.connection_string = connection_string
        self.collection_name = collection_name

        # Initialize embeddings
        self.embeddings = GoogleGenerativeAIEmbeddings(
            model=os.getenv("EMBEDDING_MODEL", "text-embedding-004")
        )

        self.vectorstore = None

    def load_runbook_data(self, filepath: Path) -> List[Dict]:
        """Load runbook data from JSON file"""

        with open(filepath, 'r') as f:
            data = json.load(f)

        logger.info(f"Loaded {len(data)} runbook entries")
        return data

    def prepare_documents(self, runbook_data: List[Dict]) -> List[Document]:
        """
        Convert runbook data to LangChain documents.

        Each document contains:
        - page_content: The solution text
        - metadata: Issue details for filtering
        """

        documents = []

        for entry in runbook_data:
            # Create comprehensive content for embedding
            content = f"""
Issue: {entry.get('issue', 'Unknown')}

Symptoms:
{chr(10).join('- ' + s for s in entry.get('symptoms', []))}

Root Cause:
{entry.get('root_cause', 'Unknown')}

Solution:
{entry.get('solution', 'No solution provided')}

Prevention:
{entry.get('prevention', 'No prevention measures specified')}
            """.strip()

            metadata = {
                "issue": entry.get('issue', 'Unknown'),
                "symptoms": entry.get('symptoms', []),
                "root_cause": entry.get('root_cause', 'Unknown')
            }

            doc = Document(
                page_content=content,
                metadata=metadata
            )
            documents.append(doc)

        logger.info(f"Prepared {len(documents)} documents for indexing")
        return documents

    def index_documents(self, documents: List[Document]):
        """
        Index documents into pgvector.

        Creates new collection or adds to existing one.
        """

        logger.info(f"Indexing {len(documents)} documents into collection '{self.collection_name}'")

        try:
            # Create or connect to vectorstore
            self.vectorstore = PGVector.from_documents(
                documents=documents,
                embedding=self.embeddings,
                collection_name=self.collection_name,
                connection_string=self.connection_string,
                pre_delete_collection=True  # Clear existing data
            )

            logger.info("Indexing complete!")
            return True

        except Exception as e:
            logger.error(f"Indexing failed: {e}")
            return False

    def test_search(self, query: str, top_k: int = 3):
        """Test semantic search on indexed data"""

        if not self.vectorstore:
            logger.error("Vectorstore not initialized")
            return

        logger.info(f"Testing search: '{query}'")

        results = self.vectorstore.similarity_search_with_score(query, k=top_k)

        for i, (doc, score) in enumerate(results, 1):
            logger.info(f"\nResult {i} (score: {score:.4f}):")
            logger.info(f"Issue: {doc.metadata['issue']}")
            logger.info(f"Content preview: {doc.page_content[:200]}...")

    def index_from_file(self, filepath: Path):
        """
        Complete indexing workflow from file.

        Args:
            filepath: Path to runbook JSON file
        """

        # Load data
        runbook_data = self.load_runbook_data(filepath)

        # Prepare documents
        documents = self.prepare_documents(runbook_data)

        # Index
        success = self.index_documents(documents)

        if success:
            # Test search
            self.test_search("container out of memory", top_k=2)
            self.test_search("missing python package", top_k=2)

        return success

def index_runbook(
        runbook_filepath: str,
        connection_string: str = None,
        collection_name: str = None
):
    """
    Convenience function to index runbook.

    Args:
        runbook_filepath: Path to runbook JSON
        connection_string: Database connection (defaults to env)
        collection_name: Collection name (defaults to env)
    """

    if connection_string is None:
        from .setup_pgvector import get_connection_string
        connection_string = get_connection_string()

    if collection_name is None:
        collection_name = os.getenv("RUNBOOK_COLLECTION", "pipeline_runbooks")

    indexer = RunbookIndexer(connection_string, collection_name)
    return indexer.index_from_file(Path(runbook_filepath))

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    # Index default runbook
    data_dir = Path(__file__).parent.parent.parent / "data"
    runbook_path = data_dir / "runbook.json"

    if runbook_path.exists():
        index_runbook(str(runbook_path))
    else:
        logger.error(f"Runbook file not found: {runbook_path}")
        logger.info("Please run generate_data.sh first")