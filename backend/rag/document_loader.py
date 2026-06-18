import hashlib
import json
import logging
from pathlib import Path
from typing import Dict, List


CHUNK_SIZE = 512
CHUNK_OVERLAP = 50
DOCUMENTS_DIR = Path(__file__).resolve().parent.parent / "documents"
MANIFEST_NAME = ".index_manifest.json"
SUPPORTED_SUFFIXES = {".txt", ".pdf"}
Manifest = Dict[str, Dict[str, object]]

logger = logging.getLogger(__name__)


def chunk_text(
    text: str,
    size: int = CHUNK_SIZE,
    overlap: int = CHUNK_OVERLAP,
) -> List[str]:
    words = text.split()
    if not words:
        return []

    step = max(1, size - overlap)
    chunks = []
    for start in range(0, len(words), step):
        chunks.append(" ".join(words[start : start + size]))
        if start + size >= len(words):
            break
    return chunks


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _normalize_manifest(value: object) -> Manifest:
    if not isinstance(value, dict):
        return {}

    manifest: Manifest = {}
    for filename, entry in value.items():
        if not isinstance(filename, str) or not isinstance(entry, dict):
            continue
        digest = entry.get("hash")
        chunk_count = entry.get("chunks")
        if (
            not isinstance(digest, str)
            or not isinstance(chunk_count, int)
            or isinstance(chunk_count, bool)
            or chunk_count < 0
        ):
            continue
        manifest[filename] = {"hash": digest, "chunks": chunk_count}
    return manifest


def load_manifest(path: Path) -> Manifest:
    try:
        return _normalize_manifest(json.loads(path.read_text(encoding="utf-8")))
    except (json.JSONDecodeError, OSError, TypeError, UnicodeError):
        return {}


def save_manifest(path: Path, manifest: Dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_name(f".{path.name}.tmp")
    try:
        temporary_path.write_text(
            json.dumps(_normalize_manifest(manifest), indent=2, sort_keys=True),
            encoding="utf-8",
        )
        temporary_path.replace(path)
    finally:
        try:
            temporary_path.unlink()
        except FileNotFoundError:
            pass


def read_document(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".txt":
        return path.read_text(encoding="utf-8", errors="ignore")
    if suffix == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(str(path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    raise ValueError(f"Unsupported file type: {path.suffix}")


async def index_documents(
    client=None,
    documents_dir: Path = DOCUMENTS_DIR,
) -> None:
    if client is None:
        from databricks_client import databricks_client as client

    documents_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = documents_dir / MANIFEST_NAME
    manifest = load_manifest(manifest_path)
    updated_manifest = dict(manifest)

    for filename, entry in manifest.items():
        document_path = documents_dir / filename
        if (
            document_path.suffix.lower() not in SUPPORTED_SUFFIXES
            or document_path.is_file()
        ):
            continue

        old_ids = [
            f"{filename}#{index}"
            for index in range(entry["chunks"])
        ]
        try:
            if old_ids:
                await client.vector_delete(old_ids)
            updated_manifest.pop(filename, None)
            logger.info("Removed missing document from index: %s", filename)
        except Exception as error:  # noqa: BLE001
            logger.error(
                "Failed to delete missing document %s: %s",
                filename,
                error,
            )

    paths = sorted(documents_dir.iterdir(), key=lambda item: item.name)
    for path in paths:
        if not path.is_file() or path.suffix.lower() not in SUPPORTED_SUFFIXES:
            continue

        try:
            current_hash = file_hash(path)
            existing = manifest.get(path.name)
            if existing and existing["hash"] == current_hash:
                logger.info("Skipping unchanged document: %s", path.name)
                continue

            if existing:
                old_ids = [
                    f"{path.name}#{index}"
                    for index in range(existing["chunks"])
                ]
                if old_ids:
                    await client.vector_delete(old_ids)

            chunks = chunk_text(read_document(path))
            rows = []
            for index, chunk in enumerate(chunks):
                rows.append(
                    {
                        "id": f"{path.name}#{index}",
                        "content": chunk,
                        "source": path.name,
                        "embedding": await client.embed(chunk),
                    }
                )

            await client.vector_upsert(rows)
            updated_manifest[path.name] = {
                "hash": current_hash,
                "chunks": len(rows),
            }
            logger.info("Indexed %s: %d chunks", path.name, len(rows))
        except Exception as error:  # noqa: BLE001
            logger.error("Failed to index %s: %s", path.name, error)

    save_manifest(manifest_path, updated_manifest)
