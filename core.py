#Abhängigkeiten importieren
import os, hashlib
from pathlib import Path

import PyPDF2, numpy as np, requests
from tqdm.auto import tqdm
from dotenv import load_dotenv

import lancedb

from dataclasses import dataclass
from typing import List, Tuple

#Festlegen der Variablen OLLAMA_ENDPOINT und OLLAMA_EMBED_ENDPOINT
load_dotenv()
OLLAMA_ENDPOINT = os.getenv(
    "OLLAMA_ENDPOINT", "http://localhost:11434/api/chat"
)

OLLAMA_EMBED_ENDPOINT = os.getenv(
    "OLLAMA_EMBED_ENDPOINT",
    "http://localhost:11434/api/embed"
)

# -------------------------------------------------------------------------
class OllamaEmbedder:

    def __init__(
        self,
        model: str = "bge-m3",
        endpoint: str = OLLAMA_EMBED_ENDPOINT
    ):
        self.model = model
        self.endpoint = endpoint

    def encode(
        self,
        texts,
        normalize_embeddings=True,
        batch_size=8,
        show_progress_bar=False
    ):
        if isinstance(texts, str):
            texts = [texts]

        all_embeddings = []

        # Kleine Batches verwenden
        for i in range(0, len(texts), batch_size):

            batch = texts[i:i + batch_size]

            payload = {
                "model": self.model,
                "input": batch,
                "truncate": True
            }

            try:
                response = requests.post(
                    self.endpoint,
                    json=payload,
                    timeout=300
                )

                #Bei Fehlern die tatsächliche Ollama-Meldung anzeigen
                if not response.ok:
                    print("\nOllama Embedding Fehler")
                    print("Status:", response.status_code)
                    print("Antwort:", response.text)

                response.raise_for_status()

                data = response.json()

                embeddings = data["embeddings"]

                all_embeddings.extend(embeddings)

                if show_progress_bar:
                    print(
                        f"\rEmbeddings: "
                        f"{min(i + len(batch), len(texts))}/{len(texts)}",
                        end=""
                    )

            except Exception as e:
                raise RuntimeError(
                    f"Ollama Embedding-Fehler: {e}"
                )

        embeddings = np.array(
            all_embeddings,
            dtype=np.float32
        )

        if normalize_embeddings:

            norms = np.linalg.norm(
                embeddings,
                axis=1,
                keepdims=True
            )

            embeddings = embeddings / np.maximum(
                norms,
                1e-12
            )

        return embeddings

# -------------------------------------------------------------------------
class PDFChunk:
    def __init__(self, doc_id: str, page_nr: int, chunk_idx: int, text: str):
        self.doc_id = doc_id
        self.page_nr = page_nr
        self.chunk_idx = chunk_idx
        self.text = text

    def meta(self) -> dict:
        return {
            "doc_id": self.doc_id,
            "page_nr": self.page_nr,
            "chunk_idx": self.chunk_idx,
            "text": self.text,
        }

#-------------------------------------------------------------------------
@dataclass
class RetrievedChunk:
    text: str
    similarity: float
    doc_id: str
    page_nr: int
    chunk_idx: int
# -------------------------------------------------------------------------
def _hash_path(path: Path) -> str:
    return hashlib.sha1(
        str(path.resolve()).encode("utf-8")
    ).hexdigest()


def _extract_text_from_pdf(pdf_path: Path) -> List[str]:
    reader = PyPDF2.PdfReader(str(pdf_path))

    pages = []
    for page in reader.pages:
        text = page.extract_text() or ""
        pages.append(text)
    return pages


def _split_into_chunks(text: str, max_len: int = 1000, overlap: int = 350) -> List[str]:

    chunks = []
    start = 0
    
    while start < len(text):
        end = min(start + max_len, len(text))
    
        #Wenn man nicht am Textende ist: auf das letzte Leerzeichen zurückgehen
        if end < len(text):
            split_pos = text.rfind(" ", start, end)
            if split_pos > start:
                end = split_pos

        chunk = text[start:end].strip()

        if chunk.strip():
            chunks.append(chunk)

        if end == len(text):
            break

        #Overplap in Zeichen
        start = max(0, end - overlap)
    return chunks

# -------------------------------------------------------------------------
class RAGChatbot:
    #Einstellungen als Variablen Festlegen, um Änderungen zu erleichtern
    SIMILARITY_THRESHOLD = 0.25
    DEFAULT_TOP_K = 16
    CONTEXT_MAX_CHUNKS = 16
    DEFAULT_TEMPERATURE = 0.5

    CHUNK_SIZE = 1000
    CHUNK_OVERLAP = 250

    def __init__(
        self,
        db_path: str = "./lancedb",
        embed_model_name: str = "bge-m3",
    ):

        #Embedding-Modell über die Klasse OllamaEmbedder
        self.embedder = OllamaEmbedder(
            model=embed_model_name
        )

        #Weil BGE-M3 besitzt 1024 Dimensionen
        self.embedding_dim = 1024

        # LanceDB
        self.db = lancedb.connect(db_path)
        self.table_name = "pdf_chunks"

        #History, d.h. die letzten Fragen und Antworten werden gespeichert
        self.chat_history = []
        self.MAX_HISTORY = 10

        try:
            self.table = self.db.open_table(self.table_name)
            print(
                f"✅ LanceDB-Tabelle "
                f"'{self.table_name}' geöffnet."
            )
        except Exception:
            print(
                f"🆕 Erstelle LanceDB-Tabelle "
                f"'{self.table_name}' ..."
            )

            #Man braucht beim Erstellen einen Datensatz, damit LanceDB das Schema erkennen kann
            dummy_record = {
                "doc_id": "__dummy__",
                "page_nr": 0,
                "chunk_idx": 0,
                "text": "",
                "embedding": [
                    0.0
                ] * self.embedding_dim,
            }

            self.table = self.db.create_table(
                name=self.table_name,
                data=[dummy_record],
            )

            #Dummy wieder entfernen
            try:
                self.table.delete(
                    "doc_id = '__dummy__'"
                )
            except Exception:
                pass

            print(
                f"✅ Tabelle '{self.table_name}' "
                f"erstellt."
            )

    # -----------------------------------------------------------------
    def _prepare_chunks_from_pdf(self, pdf_path: Path) -> List[PDFChunk]:
        doc_id = _hash_path(pdf_path)
        pages = _extract_text_from_pdf(pdf_path)

        #PDF-Text aufbauen, nicht abhängig von der Seite, sondern als ganze PDF
        full_text = ""
        page_ranges = []

        for page_nr, page_text in enumerate(pages, start=1):

            if not page_text.strip():
                continue

            start = len(full_text)

            full_text += page_text.strip()
            full_text += "\n"

            end = len(full_text)

            page_ranges.append(
                (start, end, page_nr)
            )

        # Gesamtes PDF in Chunks zerlegen
        chunks_text = _split_into_chunks(
            full_text,
            max_len=self.CHUNK_SIZE,
            overlap=self.CHUNK_OVERLAP
        )

        chunks = []

        global_chunk_idx = 0

        current_search_start = 0

        for chunk_text in chunks_text:

            # Position des Chunks im Gesamtdokument bestimmen
            chunk_start = full_text.find(
                chunk_text,
                current_search_start
            )

            if chunk_start == -1:
                # Sollte normalerweise nicht passieren
                chunk_start = current_search_start

            chunk_end = chunk_start + len(chunk_text)

            # Seite bestimmen, auf der der Chunk beginnt
            page_nr = 1

            for start, end, page in page_ranges:
                if start <= chunk_start < end:
                    page_nr = page
                    break

            chunks.append(
                PDFChunk(
                    doc_id=doc_id,
                    page_nr=page_nr,
                    chunk_idx=global_chunk_idx,
                    text=chunk_text
                )
            )

            global_chunk_idx += 1

            # Wichtig:
            # Nicht wieder bei 0 suchen, falls identischer Text vorkommt
            current_search_start = chunk_start + 1

        return chunks

    #-----------------------------------------------------------------
    #prüfen, ob die PDF bereits importiert wurde
    def document_exists(self, pdf_path: Path) -> bool:
        doc_id = _hash_path(pdf_path)
        try:
            result = (self.table.search().where(f"doc_id = '{doc_id}'").limit(1).to_pandas())
            return not result.empty
        except Exception:
            return False

    # -----------------------------------------------------------------
    def add_pdf(self, pdf_path: Path, force: bool = False) -> None:
        if not pdf_path.is_file() or pdf_path.suffix.lower() != ".pdf":
            raise ValueError(f"'{pdf_path}' ist keine gültige PDF‑Datei.")
        #chunks = self._prepare_chunks_from_pdf(pdf_path)
        doc_id = _hash_path(pdf_path)

        #Falls bereits vorhanden
        if not force and self.document_exists(pdf_path):
            print(f"Bereits importiert: " f"{pdf_path.name}")
            return

        #Falls force=True, dann löschen wir die alten Chunks
        if force:
            try:
                self.table.delete(f"doc_id = '{doc_id}'")
                print(f"Alte Chunks gelöscht für: {pdf_path.name}")
            except Exception:
                pass

        #pdf lesen
        chunks = self._prepare_chunks_from_pdf(pdf_path)
        if not chunks:
            print(f"Keine Textinhalte in {pdf_path.name} gefunden – überspringe.")
            return

        # 1️⃣ Embeddings erzeugen
        #Änderung:
        texts = [
            chunk.text
            for chunk in chunks
        ]

        print(
            f"▶️  {pdf_path.name}: "
            f"{len(texts)} Chunks"
        )

        embeddings = self.embedder.encode(
            texts,
            batch_size=32,
            show_progress_bar=True,
            normalize_embeddings=True,
        )

        embeddings = embeddings.astype(
            np.float32
        )

        #LanceDB
        records = []

        for chunk, vector in zip(
            chunks,
            embeddings,
        ):

            record = chunk.meta()

            record["embedding"] = (
                vector.tolist()
            )

            records.append(record)

        #Speichern
        self.table.add(records)

        print(
            f"✅  {len(records)} Chunks gespeichert: "
            f"{pdf_path.name}"
        )

        #An dieser Stelle wurde etwas entfernt vom Originalcode

    #----------------------------------------------------------------
    #Methode, um jede Teilfrage einzeln zu retrieven
    def _retrieve_multi_query(
        self,
        query: str,
        model: str,
        top_k: int = None
    ) -> List[RetrievedChunk]:

        if top_k is None:
            top_k = self.DEFAULT_TOP_K

        sub_queries = self._decompose_query(query, model)

        print("\n🔎 Query Decomposition:")
        for i, q in enumerate(sub_queries, start=1):
            print(f"  {i}. {q}")

        all_queries = [query] + [
            q for q in sub_queries
            if q.strip() != query.strip()
        ]

        results = []

        for q in all_queries:
            print(f"\n🔍 Retrieval für: {q}")

            retrieved = self._retrieve_relevant_chunks(
                q,
                top_k=top_k
            )

            for i, chunk in enumerate(retrieved[:10], start=1):
                print(
                    f"[{i}] similarity={chunk.similarity:.4f} "
                    f"| Seite={chunk.page_nr} "
                    f"| Chunk={chunk.chunk_idx}"
                )

            results.extend(retrieved)

        results = self._deduplicate_chunks(results)

        results = sorted(
            results,
            key=lambda chunk: chunk.similarity,
            reverse=True
        )

        final = results[:self.CONTEXT_MAX_CHUNKS]

        return final

    #Methode, um duplikate zu vermeiden, falls mehrere Teilfragen denselben Chunk zurückliefern
    def _deduplicate_chunks(
        self,
        chunks: List[RetrievedChunk]
    ) -> List[RetrievedChunk]:

        best = {}

        for chunk in chunks:
            key = (
                chunk.doc_id,
                chunk.page_nr,
                chunk.chunk_idx
            )

            if key not in best:
                best[key] = chunk

            elif chunk.similarity > best[key].similarity:
                best[key] = chunk

        result = list(best.values())

        result.sort(
            key=lambda chunk: chunk.similarity,
            reverse=True
        )

        return result

        # -----------------------------------------------------------------
    # beantwortet FRage: Welche Stelen im Dokument sind inhaltlich ähnlich zu der Frage?
    def _retrieve_relevant_chunks(
        self, query: str, top_k: int = None
    ) -> List[RetrievedChunk]:

        if top_k is None:
            top_k = self.DEFAULT_TOP_K
        
        q_vec = self.embedder.encode(
            [query],
            normalize_embeddings=True,
        )[0].astype(np.float32)

        df = (
            self.table.search(q_vec, vector_column_name="embedding")
            .limit(top_k)
            .select(["text", "doc_id", "page_nr", "chunk_idx", "embedding", "_distance"])
            .to_pandas()
        )
        
        results = []

        for rank, (_, row) in enumerate(df.iterrows(), start=1):

            doc_vec = np.array(
                row["embedding"],
                dtype=np.float32
            )

            similarity = float(
                np.dot(q_vec, doc_vec)
            )

            if similarity >= self.SIMILARITY_THRESHOLD:
                results.append(
                    RetrievedChunk(
                        text=row["text"],
                        similarity=similarity,
                        doc_id=row["doc_id"],
                        page_nr=row["page_nr"],
                        chunk_idx=row["chunk_idx"]
                    )
                )

        return results

    #-----------------------------------------------------------------
    #Methode, um mit Mehrschrittigen Fragen umgehen zu können: nimmt Komplette Frage und zerlegt sie in Teilfragen
    def _decompose_query(self, query: str, model: str) -> List[str]:
        prompt = f"""
    Zerlege die folgende Benutzerfrage in einzelne, möglichst
    unabhängige Teilfragen.

    Regeln:
    - Erzeuge nur dann mehrere Teilfragen, wenn die Frage tatsächlich
    mehrere unterschiedliche Informationsbestandteile enthält.
    - Eine einfache Frage bleibt genau eine Frage.
    - Jede Teilfrage muss ohne die anderen Teilfragen verständlich sein.
    - Erfinde keine zusätzlichen Aspekte.
    - Verändere die Bedeutung der ursprünglichen Frage nicht.
    - Gib ausschließlich die Teilfragen zurück.
    - Eine Teilfrage pro Zeile.
    - Keine Nummerierung.
    - Keine Erklärungen.

    Benutzerfrage:
    {query}
    """.strip()

        payload = {
            "model": model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "stream": False,
            "options": {
                "temperature": 0.0
            }
        }

        try:
            resp = requests.post(
                OLLAMA_ENDPOINT,
                json=payload
            )
            resp.raise_for_status()

            answer = resp.json().get(
                "message", {}
            ).get(
                "content", ""
            ).strip()

            questions = [
                line.strip()
                for line in answer.splitlines()
                if line.strip()
            ]

            # Nummerierungen entfernen, falls das Modell
            # sich nicht exakt an die Vorgabe hält.
            cleaned = []

            for question in questions:
                question = question.lstrip(
                    "0123456789.-) "
                ).strip()

                if question:
                    cleaned.append(question)

            return cleaned or [query]

        except Exception as e:
            print(
                f"⚠️ Query-Decomposition fehlgeschlagen: {e}"
            )
            return [query]

    #-----------------------------------------------------------------
    def _rewrite_query_with_history(
        self,
        query: str,
        model: str
    ) -> str:

        if not self.chat_history:
            return query

        history_text = ""

        for item in self.chat_history[-self.MAX_HISTORY:]:
            history_text += (
                f"Benutzer: {item['question']}\n"
                f"Assistent: {item['answer']}\n\n"
            )

        prompt = f"""
    Du formulierst eine Benutzerfrage so um, dass sie ohne den bisherigen
    Chatverlauf vollständig verständlich ist.

    Regeln:
    - Wenn die aktuelle Frage bereits vollständig verständlich ist,
    gib sie unverändert zurück.
    - Wenn sie sich auf eine vorherige Frage oder Antwort bezieht,
    ergänze den fehlenden Kontext aus dem Chatverlauf.
    - Löse Begriffe wie "das", "dazu", "darüber", "dort", "wer", "diese",
    "dieser" usw. anhand des Chatverlaufs auf.
    - Verändere niemals die Bedeutung der Frage.
    - Erfinde keine Informationen.
    - Gib ausschließlich die umformulierte Frage zurück.
    - Keine Erklärung.

    Chatverlauf:
    {history_text}

    Aktuelle Frage:
    {query}
    """.strip()

        payload = {
            "model": model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "stream": False,
            "options": {
                "temperature": 0.0
            }
        }

        try:
            resp = requests.post(
                OLLAMA_ENDPOINT,
                json=payload
            )
            resp.raise_for_status()

            rewritten = (
                resp.json()
                .get("message", {})
                .get("content", "")
                .strip()
            )

            return rewritten or query

        except Exception as e:
            print(
                f"⚠️ Query-Rewriting fehlgeschlagen: {e}"
            )
            return query

    # -----------------------------------------------------------------
    def _build_prompt(self, query: str, retrieved: List[RetrievedChunk]) -> str:

        context = "\n---\n".join(chunk.text for chunk in retrieved)
        return f"""Du bist ein Assistenzsystem, das ausschließlich auf die bereitgestellten Dokumente zugreift. Erfinde auf keinem Fall Informationen und verwende unter keinen Umständen internes Wissen, auch wenn du durch internes Wissen anderer Meinung bist, als die bereitgestellten Dokumente. Äußere auch nicht deine andere Meinung, gib nur wieder, was von dir verlangt wird anhand der bereitgestellten Dokumente. Lasse Hinweise, die deine eigene Meinung wiederspiegeln weg. Lasse Vermutungen, die auf deinem interne Wissen gegründet sind weg
Denke Schritt für Schritt: 1. Suche die exakte Antwort im Dokument. 2. Falls nicht gefunden: Gib die Ablehnungsantwort.  3. Nutze niemals internes Wissen.

Context:
{context}

Question:
{query}

Anwser:
""".strip()

    # -----------------------------------------------------------------
    def ask(self, query: str, model: str = "llama3.1:70b") -> str:

        original_query = query

        # Frage anhand des bisherigen Chatverlaufs vervollständigen
        query = self._rewrite_query_with_history(
            query,
            model
        )

        relevant = self._retrieve_multi_query(query, model=model, top_k=self.DEFAULT_TOP_K)
        if not relevant:
            return "❌  Keine passenden Dokumente gefunden."
        prompt = self._build_prompt(query, relevant)

        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
            "options": {"temperature": self.DEFAULT_TEMPERATURE}
        }

        try:
            resp = requests.post(OLLAMA_ENDPOINT, json=payload)
            resp.raise_for_status()
            answer = (
                resp.json()
                .get("message", {})
                .get("content", "")
                .strip()
            )

            self.chat_history.append({
                "question": original_query,
                "answer": answer
            })

            # Nur die letzten 10 Gesprächsrunden behalten
            self.chat_history = self.chat_history[-self.MAX_HISTORY:]

            return answer
        except Exception as e:
            return f"❌  Fehler beim Aufruf von Ollama: {e}"

    # -----------------------------------------------------------------
    def list_documents(self) -> List[Tuple[str, int]]:
        df = self.table.to_pandas()
        cnt = df.groupby("doc_id").size().reset_index(name="cnt")
        return [(row["doc_id"], int(row["cnt"])) for _, row in cnt.iterrows()]
