#Abhängigkeiten importieren
import argparse
from pathlib import Path
from tqdm.auto import tqdm

from core import RAGChatbot

def main() -> None:
    parser = argparse.ArgumentParser(
        description="RAG‑Chatbot (PDF → LanceDB → Ollama) – startet in der Console"
    )
    parser.add_argument(
        "--pdf-dir",
        type=str,
        default="pdfs",
        help="Verzeichnis, das alle *.pdf Dateien enthält (Standard: ./pdfs)",
    )
    parser.add_argument(
        "--model",
        type=str,
        default="llama3.1:70b",
        help="Ollama‑Modellname (z. B. llama3.1:70b)",
    )
    args = parser.parse_args()

    bot = RAGChatbot()                       # baut/öffnet ./lancedb

    pdf_folder = Path(args.pdf_dir)
    if not pdf_folder.is_dir():
        raise FileNotFoundError(f"PDF‑Ordner '{pdf_folder}' existiert nicht.")

    print(f"🔎  Durchsuche {pdf_folder} nach PDFs …")
    for p in tqdm(list(pdf_folder.rglob("*.pdf")), desc="PDFs laden"):
        bot.add_pdf(p)

    print("\n✅  Alle PDFs wurden importiert – du kannst jetzt Fragen stellen.")
    print("Tip: Eingabe 'exit' beendet das Programm.\n")

    while True:
        try:
            user_q = input("❓ Frage> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n👋 Auf Wiedersehen!")
            break

        if user_q.lower() in {"exit", "quit"}:
            print("👋 Auf Wiedersehen!")
            break
        if not user_q:
            continue

        answer = bot.ask(user_q, model=args.model)
        print("\n🤖 Antwort:\n", answer, "\n")


if __name__ == "__main__":
    main()
