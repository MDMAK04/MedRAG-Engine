import os
import time
import math

from dotenv import load_dotenv
from datasets import Dataset

from tests.eval_dataset import EVAL_DATASET
from backend.orchestration.agent_orchestrator import rag_agent
from backend.retrieval.retriever import retrieve_balanced

# RAGAS
from ragas import evaluate, RunConfig
from ragas.metrics import (
    Faithfulness,
    AnswerRelevancy,
    ContextPrecision
)

# Groq
from langchain_groq import ChatGroq
from ragas.llms import LangchainLLMWrapper
from ragas.embeddings import LangchainEmbeddingsWrapper

# Hugging Face embeddings
from langchain_huggingface import HuggingFaceEmbeddings


# =========================================================
# 1. CONFIGURATION
# =========================================================

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY introuvable dans le fichier .env")

GROQ_MODEL = "openai/gpt-oss-20b"

PDF_FILES = ["test_semantic_chunking.pdf"]

print("Configuration de RAGAS avec Groq...")

# LLM utilisé uniquement pour l'évaluation
llm = ChatGroq(
    model=GROQ_MODEL,
    temperature=0,
    n=1,
    api_key=GROQ_API_KEY,
    max_retries=2,
    timeout=120
)

ragas_llm = LangchainLLMWrapper(llm)

# Embeddings locaux
embedding_model = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)

ragas_embeddings = LangchainEmbeddingsWrapper(embedding_model)


# =========================================================
# 2. RAGAS METRICS
# =========================================================

m_faithfulness = Faithfulness(
    llm=ragas_llm
)

m_answer_relevancy = AnswerRelevancy(
    llm=ragas_llm,
    embeddings=ragas_embeddings,
    strictness=1
)

m_context_precision = ContextPrecision(
    llm=ragas_llm
)

METRICS = [
    m_faithfulness,
    m_answer_relevancy,
    m_context_precision
]


# =========================================================
# 3. HELPER FUNCTIONS
# =========================================================

def extract_context_texts(contexts):
    """Convert retrieved chunks into a list of text strings."""

    texts = []

    for context in contexts or []:

        if isinstance(context, str):
            texts.append(context)

        elif isinstance(context, dict):
            text = context.get("text", "")
            if text:
                texts.append(text)

    return texts


def format_score(value):
    """Format RAGAS scores and handle NaN values."""

    if value is None:
        return "N/A"

    if isinstance(value, (list, tuple)):
        values = [format_score(v) for v in value]
        values = [v for v in values if v is not None]

        return sum(values) / len(values) if values else None

    try:
        value = float(value)

        if math.isnan(value):
            return None

        return value

    except (TypeError, ValueError):
        return None


def print_score(name, value):

    score = format_score(value)

    if score is None:
        print(f"  {name:<22} N/A")
    else:
        print(f"  {name:<22} {score:.2%}")


# =========================================================
# 4. MAIN EVALUATION
# =========================================================

def evaluate_rag():

    results = []

    total_time = 0

    ragas_data = {
        "question": [],
        "answer": [],
        "contexts": [],
        "reference": []
    }

    print("\n" + "=" * 60)
    print("EVALUATION - MedRAG-Engine")
    print("=" * 60)

    for item in EVAL_DATASET:

        question_id = item["id"]
        question = item["question"]

        print(f"\n[{question_id}] {question}")

        # -------------------------------------------------
        # A. RAG PIPELINE
        # -------------------------------------------------

        start = time.time()

        try:
            result = rag_agent(
                question,
                PDF_FILES
            )

        except Exception as e:
            print(f"  RAG Error: {e}")

            results.append({
                "id": question_id,
                "passed": False,
                "keyword_score": 0,
                "source_ok": False,
                "time": time.time() - start
            })

            continue

        elapsed = time.time() - start
        total_time += elapsed

        answer = result.get("answer", "")
        sources = result.get("sources", [])

        # -------------------------------------------------
        # B. RETRIEVED CONTEXTS
        # -------------------------------------------------

        # Prefer the contexts actually used by rag_agent.
        contexts = result.get("contexts")

        # Fallback if rag_agent does not return contexts.
        if contexts is None:

            chunks = retrieve_balanced(
                question,
                PDF_FILES
            )

            contexts = chunks

        context_texts = extract_context_texts(contexts)

        # -------------------------------------------------
        # C. CLASSICAL EVALUATION
        # -------------------------------------------------

        answer_lower = answer.lower()

        expected_keywords = item["expected_answer_contains"]

        keywords_found = [
            kw for kw in expected_keywords
            if kw.lower() in answer_lower
        ]

        keyword_score = (
            len(keywords_found) / len(expected_keywords)
            if expected_keywords else 0
        )

        # Source verification
        expected_source = item["expected_source"]

        source_ok = False

        if expected_source is None:

            source_ok = len(sources) == 0

        else:

            for source in sources:

                if (
                    source.get("file_name") == expected_source["file"]
                    and str(source.get("page")) == str(expected_source["page"])
                ):
                    source_ok = True
                    break

        passed = keyword_score >= 0.5 and source_ok

        results.append({
            "id": question_id,
            "passed": passed,
            "keyword_score": keyword_score,
            "source_ok": source_ok,
            "time": elapsed
        })

        # -------------------------------------------------
        # D. PREPARE RAGAS DATA
        # -------------------------------------------------

        reference_answer = item.get("reference_answer")

        if not reference_answer:
            raise ValueError(
                f"Missing reference_answer for {question_id}. "
                "Add a reference answer to eval_dataset.py."
            )

        ragas_data["question"].append(question)
        ragas_data["answer"].append(answer)
        ragas_data["contexts"].append(context_texts)
        ragas_data["reference"].append(reference_answer)

        # -------------------------------------------------
        # E. DISPLAY RESULTS
        # -------------------------------------------------

        print(
            f"  Keywords: {keyword_score:.0%} | "
            f"Source: {'OK' if source_ok else 'FAIL'} | "
            f"Time: {elapsed:.2f}s"
        )

        print(f"  Retrieved contexts: {len(context_texts)}")

        print(f"  Verdict: {'PASS' if passed else 'FAIL'}")

        time.sleep(2)

    # =====================================================
    # 5. CLASSICAL GLOBAL RESULTS
    # =====================================================

    total = len(results)

    if total == 0:
        raise RuntimeError("No questions were evaluated successfully.")

    passed_count = sum(
        1 for r in results if r["passed"]
    )

    failed_count = total - passed_count

    accuracy = passed_count / total

    avg_time = total_time / total

    print("\n" + "=" * 60)
    print("CLASSICAL EVALUATION RESULTS")
    print("=" * 60)

    print(f"  Total questions: {total}")
    print(f"  Passed: {passed_count}")
    print(f"  Failed: {failed_count}")
    print(f"  Accuracy: {accuracy:.2%}")
    print(f"  Total time: {total_time:.2f}s")
    print(f"  Average time: {avg_time:.2f}s")

    # =====================================================
    # 6. RAGAS EVALUATION
    # =====================================================

    print("\n" + "=" * 60)
    print("RAGAS EVALUATION")
    print("=" * 60)

    ragas_scores = {}

    try:

        dataset = Dataset.from_dict(ragas_data)

        run_config = RunConfig(
            timeout=120,
            max_retries=2,
            max_workers=1
        )

        score = evaluate(
            dataset,
            metrics=METRICS,
            llm=ragas_llm,
            embeddings=ragas_embeddings,
            run_config=run_config,
            raise_exceptions=False
        )

        # Display scores
        for metric_name in [
            "faithfulness",
            "answer_relevancy",
            "context_precision"
        ]:

            value = score[metric_name]

            ragas_scores[metric_name] = format_score(value)

            print_score(metric_name, value)

        print("\n  Score interpretation: 0 = low, 1 = high")

    except Exception as e:

        print(f"\n  RAGAS evaluation error: {e}")

        ragas_scores = {
            "faithfulness": None,
            "answer_relevancy": None,
            "context_precision": None
        }

    # =====================================================
    # 7. FINAL REPORT
    # =====================================================

    print("\n" + "=" * 60)
    print("FINAL REPORT - MedRAG-Engine")
    print("=" * 60)

    print(f"  Accuracy: {accuracy:.2%}")
    print(f"  Faithfulness: {ragas_scores.get('faithfulness')}")
    print(f"  Answer Relevancy: {ragas_scores.get('answer_relevancy')}")
    print(f"  Context Precision: {ragas_scores.get('context_precision')}")
    print(f"  Average response time: {avg_time:.2f}s")

    return {
        "accuracy": accuracy,
        "total": total,
        "passed": passed_count,
        "failed": failed_count,
        "avg_time": avg_time,
        "ragas_scores": ragas_scores,
        "details": results
    }


# =========================================================
# 8. EXECUTION
# =========================================================

if __name__ == "__main__":

    evaluation_results = evaluate_rag()