import os
import sqlite3
from datetime import datetime
from typing import Dict, List, Optional

from langchain.chains import RetrievalQA
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import TextLoader
from langchain_community.vectorstores import FAISS
from langchain_google_genai import (
    ChatGoogleGenerativeAI,
    GoogleGenerativeAIEmbeddings,
)


class DoctorAvailabilityBot:
    """RAG bot that surfaces currently available doctors from the dataset."""

    def __init__(
        self,
        api_key: str,
        db_path: str = "medicaldb.db",
        knowledge_path: str = "medical_knowledge_base.txt",
    ):
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self.knowledge_path = knowledge_path

        self.llm = ChatGoogleGenerativeAI(
            model="gemini-1.5-flash-001",
            temperature=0,
            google_api_key=api_key,
        )
        self.embeddings = GoogleGenerativeAIEmbeddings(
            model="models/embedding-001",
            google_api_key=api_key,
        )
        self.qa_chain = self._build_rag_chain()

    def _build_rag_chain(self) -> Optional[RetrievalQA]:
        """Create RetrievalQA over the medical knowledge base."""
        if not os.path.exists(self.knowledge_path):
            print(
                f"WARNING: '{self.knowledge_path}' missing. "
                "Specialization mapping will use fallback rules."
            )
            return None

        loader = TextLoader(self.knowledge_path)
        documents = loader.load()
        splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
        chunks = splitter.split_documents(documents)

        try:
            vectorstore = FAISS.from_documents(chunks, self.embeddings)
        except Exception as exc:  # pragma: no cover - external dependency failures
            print(f"WARNING: Could not create embeddings: {exc}")
            return None

        return RetrievalQA.from_chain_type(
            llm=self.llm,
            chain_type="stuff",
            retriever=vectorstore.as_retriever(search_kwargs={"k": 3}),
            return_source_documents=False,
        )

    @staticmethod
    def _normalize_specialization(text: str) -> str:
        mapping = {
            "cardiology": "Cardiology",
            "neurology": "Neurology",
            "dermatology": "Dermatology",
            "orthopedic": "Orthopedics",
            "orthopedics": "Orthopedics",
            "general": "General Medicine",
            "primary": "General Medicine",
        }
        lower = text.lower()
        for key, value in mapping.items():
            if key in lower:
                return value
        return "General Medicine"

    def recommend_specialization(self, requirement: str) -> str:
        """Infer the best specialization for a given requirement."""
        if self.qa_chain:
            prompt = (
                "Given the following patient requirement, respond with only one "
                "specialization from [Cardiology, Neurology, Dermatology, "
                "Orthopedics, General Medicine]. Requirement:\n"
                f"{requirement}"
            )
            response = self.qa_chain.invoke({"query": prompt}) or {}
            specialization = self._normalize_specialization(
                response.get("result", "")
            )
        else:
            specialization = self._keyword_fallback(requirement)

        print(f"• Recommended specialization: {specialization}")
        return specialization

    @staticmethod
    def _keyword_fallback(requirement: str) -> str:
        req = requirement.lower()
        if any(term in req for term in ["heart", "chest pain", "palpitation"]):
            return "Cardiology"
        if any(term in req for term in ["headache", "migraine", "seizure", "dizzy"]):
            return "Neurology"
        if any(term in req for term in ["skin", "rash", "acne", "eczema"]):
            return "Dermatology"
        if any(term in req for term in ["joint", "bone", "fracture", "back pain"]):
            return "Orthopedics"
        return "General Medicine"

    def _doctor_is_available(self, doctor_id: int, date: Optional[str]) -> bool:
        if not date:
            return True

        cursor = self.conn.cursor()
        cursor.execute(
            """
            SELECT COUNT(*) AS total
            FROM appointments
            WHERE doctor_id = ?
              AND appointment_date = ?
              AND status != 'Cancelled'
            """,
            (doctor_id, date),
        )
        booked = cursor.fetchone()["total"]
        return booked < 8  # 8 hourly slots between 9 AM and 5 PM

    def fetch_available_doctors(
        self, specialization: str, date: Optional[str]
    ) -> List[Dict]:
        cursor = self.conn.cursor()
        cursor.execute(
            """
            SELECT id, name, email, phone, specialization, experience
            FROM doctors
            WHERE is_active = 1 AND LOWER(specialization) = LOWER(?)
            """,
            (specialization,),
        )

        results = []
        for row in cursor.fetchall():
            if self._doctor_is_available(row["id"], date):
                results.append(
                    {
                        "id": row["id"],
                        "name": row["name"],
                        "email": row["email"],
                        "phone": row["phone"],
                        "specialization": row["specialization"],
                        "experience": row["experience"],
                    }
                )
        return results

    def query(self, requirement: str, date: Optional[str]) -> Dict:
        specialization = self.recommend_specialization(requirement)
        doctors = self.fetch_available_doctors(specialization, date)
        return {
            "specialization": specialization,
            "date": date,
            "doctors": doctors,
        }

    def run_cli(self):
        print("=" * 60)
        print("Doctor Availability RAG Bot")
        print("=" * 60)
        print("Ask about your symptoms or needs, and I will list matching doctors.")
        print("Type 'exit' when you're done.\n")

        while True:
            requirement = input("Describe your requirement: ").strip()
            if requirement.lower() in {"exit", "quit"}:
                break
            if not requirement:
                print("Please describe what you need help with.\n")
                continue

            preferred_date = self._parse_date(
                input("Preferred date (YYYY-MM-DD) or Enter for any: ").strip()
            )
            result = self.query(requirement, preferred_date)
            self._display_result(result)

        self.conn.close()
        print("Goodbye!")

    @staticmethod
    def _parse_date(raw: str) -> Optional[str]:
        if not raw:
            return None
        try:
            datetime.strptime(raw, "%Y-%m-%d")
            return raw
        except ValueError:
            print("Invalid date format. Ignoring preferred date.")
            return None

    @staticmethod
    def _display_result(result: Dict):
        doctors = result["doctors"]
        date = result["date"]
        header = f"Available {result['specialization']} doctors"
        if date:
            header += f" on {date}"
        print(f"\n{header}:")

        if not doctors:
            print("  • No doctors currently available.\n")
            return

        for doc in doctors:
            print(
                f"  • {doc['name']} ({doc['experience']} yrs exp) | "
                f"{doc['email']} | {doc['phone']}"
            )
        print()


def main():
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise ValueError("GOOGLE_API_KEY environment variable not set.")

    bot = DoctorAvailabilityBot(api_key=api_key)
    bot.run_cli()


if __name__ == "__main__":
    main()