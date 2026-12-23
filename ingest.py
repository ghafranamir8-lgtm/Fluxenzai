"""PDFs -> chunks -> MiniLM embeddings -> Chroma. Run again after editing PDFs."""
import glob, os, chromadb
from pypdf import PdfReader

def split(text, size=400):
    out, cur = [], ""
    for line in text.splitlines():
        if cur and len(cur) + len(line) > size:
            out.append(cur); cur = ""
        cur += line + "\n"
    return out + ([cur] if cur.strip() else [])

def build():
    client = chromadb.PersistentClient(path="chroma_db")
    try: client.delete_collection("fluxenz")
    except Exception: pass
    # Chroma's default embedder is all-MiniLM-L6-v2 (ONNX, no PyTorch needed)
    col = client.create_collection("fluxenz", metadata={"hnsw:space": "cosine"})
    for path in sorted(glob.glob("knowledge/*.pdf")):
        name = os.path.basename(path)[:-4]
        text = "\n".join(p.extract_text() or "" for p in PdfReader(path).pages)
        parts = split(text)
        col.add(ids=[f"{name}_{i}" for i in range(len(parts))],
                documents=[f"{name}: {p}" for p in parts],
                metadatas=[{"source": name}] * len(parts))
    print("Stored", col.count(), "chunks")

if __name__ == "__main__": build()
