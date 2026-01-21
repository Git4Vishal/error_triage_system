"""Knowledge Retriever Agent - Searches runbook for solutions"""
from typing import Dict, List
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langchain_community.vectorstores import PGVector
from langchain_core.prompts import ChatPromptTemplate
from ..graph.state import ErrorTriageState
import logging
import os

logger = logging.getLogger(__name__)

class KnowledgeRetrieverAgent:
    """
    Searches internal runbooks and knowledge base for solutions.

    Uses semantic search with pgvector to find similar past issues.
    """

    def __init__(self, llm: ChatGoogleGenerativeAI, vectorstore: PGVector):
        self.llm = llm
        self.vectorstore = vectorstore
        self._setup_prompts()

    def _setup_prompts(self):
        """Setup prompts for solution generation"""

        self.solution_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a GCP platform SRE expert. Based on the error diagnosis and similar past issues,
create a detailed remediation plan for any GCP service (Cloud Run, Cloud Functions, GKE, Vertex AI, etc.).

Your plan should include:
1. Root cause validation
2. Step-by-step solution
3. Prevention measures
4. Estimated time to fix

Be specific and actionable."""),
            ("human", """Error Category: {error_category}
Root Cause: {root_cause}

Similar Issues Found:
{similar_issues}

Create a remediation plan in this JSON format:
{{
    "solution_summary": "brief summary",
    "steps": [
        "Step 1: ...",
        "Step 2: ..."
    ],
    "prevention": "how to prevent this in future",
    "estimated_time_minutes": 15,
    "requires_manual_intervention": false
}}""")
        ])

    def search_runbook(self, query: str, top_k: int = 3) -> List[Dict]:
        """
        Search runbook for similar issues.

        Args:
            query: Search query (error description)
            top_k: Number of results to return

        Returns:
            List of similar issues with solutions
        """

        logger.info(f"Searching runbook for: {query}")

        # Semantic search using pgvector
        results = self.vectorstore.similarity_search_with_score(
            query,
            k=top_k
        )

        similar_issues = []
        for doc, score in results:
            similar_issues.append({
                "issue": doc.metadata.get("issue", "Unknown"),
                "symptoms": doc.metadata.get("symptoms", []),
                "solution": doc.page_content,
                "similarity_score": float(score)
            })

        logger.info(f"Found {len(similar_issues)} similar issues")
        return similar_issues

    def generate_remediation_plan(
            self,
            error_category: str,
            root_cause: Dict,
            similar_issues: List[Dict]
    ) -> Dict:
        """
        Generate detailed remediation plan using LLM.

        Args:
            error_category: Category of error
            root_cause: Root cause analysis
            similar_issues: Similar issues from runbook

        Returns:
            Remediation plan dict
        """

        logger.info(f"Generating remediation plan for {error_category}")

        # Format similar issues for prompt
        formatted_issues = "\n\n".join([
            f"Issue: {issue['issue']}\n"
            f"Solution: {issue['solution']}\n"
            f"Similarity: {issue['similarity_score']:.2f}"
            for issue in similar_issues
        ])

        chain = self.solution_prompt | self.llm
        response = chain.invoke({
            "error_category": error_category,
            "root_cause": root_cause.get("details", "Unknown"),
            "similar_issues": formatted_issues if formatted_issues else "No similar issues found"
        })

        # Parse response
        import json
        try:
            response_text = response.content if hasattr(response, 'content') else str(response)
            response_text = response_text.strip()

            # Clean markdown
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.startswith("```"):
                response_text = response_text[3:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]

            plan = json.loads(response_text.strip())

        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse remediation plan: {e}")
            plan = {
                "solution_summary": "Manual investigation required",
                "steps": ["Review error logs", "Consult with team"],
                "prevention": "Unknown",
                "estimated_time_minutes": 30,
                "requires_manual_intervention": True
            }

        return plan

    def retrieve(self, state: ErrorTriageState) -> Dict:
        """
        Retrieve knowledge and generate remediation plan.

        Returns:
            Dict with similar_issues and remediation_plan
        """

        # Build search query from root cause
        root_cause = state.get("root_cause", {})
        search_query = f"{state.get('error_category', 'unknown')} {root_cause.get('details', '')}"

        # Search runbook
        similar_issues = self.search_runbook(search_query, top_k=3)

        # Generate remediation plan
        remediation_plan = self.generate_remediation_plan(
            state.get("error_category", "unknown"),
            root_cause,
            similar_issues
        )

        return {
            "similar_issues": similar_issues,
            "remediation_plan": remediation_plan
        }

def knowledge_retrieval_agent(state: ErrorTriageState) -> Dict:
    """
    Agent entry point for LangGraph workflow.
    """
    from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
    from langchain_community.vectorstores import PGVector
    from ..vectorstore.setup_pgvector import get_connection_string

    llm = ChatGoogleGenerativeAI(
        model=os.getenv("GEMINI_MODEL", "gemini-2.0-flash-exp"),
        temperature=float(os.getenv("TEMPERATURE", "0.0"))
    )

    embeddings = GoogleGenerativeAIEmbeddings(
        model=os.getenv("EMBEDDING_MODEL", "text-embedding-004")
    )

    vectorstore = PGVector(
        connection_string=get_connection_string(),
        embedding_function=embeddings,
        collection_name=os.getenv("RUNBOOK_COLLECTION", "pipeline_runbooks")
    )

    retriever = KnowledgeRetrieverAgent(llm, vectorstore)
    return retriever.retrieve(state)