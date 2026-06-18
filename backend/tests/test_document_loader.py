import hashlib
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, call, patch

from rag import document_loader as dl


class ChunkTextTests(unittest.TestCase):
    def test_chunk_text_uses_word_size_and_overlap(self):
        words = " ".join(str(index) for index in range(120))

        chunks = dl.chunk_text(words, size=50, overlap=10)

        self.assertEqual(3, len(chunks))
        self.assertEqual("0", chunks[0].split()[0])
        self.assertEqual("40", chunks[1].split()[0])
        self.assertEqual("80", chunks[2].split()[0])

    def test_chunk_text_returns_no_chunks_for_whitespace(self):
        self.assertEqual([], dl.chunk_text(" \n\t "))


class FileAndManifestTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_file_hash_is_sha256_of_file_bytes(self):
        path = self.root / "policy.txt"
        payload = b"policy\x00bytes\n"
        path.write_bytes(payload)

        self.assertEqual(hashlib.sha256(payload).hexdigest(), dl.file_hash(path))

    def test_manifest_round_trip_preserves_valid_values(self):
        path = self.root / "nested" / ".index_manifest.json"
        manifest = {"a.txt": {"hash": "abc", "chunks": 3}}

        dl.save_manifest(path, manifest)

        self.assertEqual(manifest, dl.load_manifest(path))

    def test_load_manifest_returns_empty_for_missing_or_invalid_json(self):
        missing = self.root / "missing.json"
        invalid = self.root / "invalid.json"
        invalid.write_text("{not json", encoding="utf-8")

        self.assertEqual({}, dl.load_manifest(missing))
        self.assertEqual({}, dl.load_manifest(invalid))

    def test_load_manifest_discards_invalid_entries(self):
        path = self.root / ".index_manifest.json"
        path.write_text(
            json.dumps(
                {
                    "good.txt": {"hash": "abc", "chunks": 2},
                    "missing-hash.txt": {"chunks": 1},
                    "bad-count.txt": {"hash": "def", "chunks": -1},
                    "not-an-object.txt": "bad",
                }
            ),
            encoding="utf-8",
        )

        self.assertEqual(
            {"good.txt": {"hash": "abc", "chunks": 2}},
            dl.load_manifest(path),
        )


class ReadDocumentTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_read_document_reads_txt_directly(self):
        path = self.root / "policy.txt"
        path.write_text("policy content\nline two", encoding="utf-8")

        self.assertEqual("policy content\nline two", dl.read_document(path))

    def test_read_document_extracts_each_pdf_page_with_pypdf(self):
        path = self.root / "policy.pdf"
        path.write_bytes(b"fake pdf bytes")

        class FakePage:
            def __init__(self, text):
                self.text = text

            def extract_text(self):
                return self.text

        class FakePdfReader:
            def __init__(self, filename):
                self.filename = filename
                self.pages = [FakePage("page one"), FakePage(None), FakePage("page three")]

        fake_pypdf = types.ModuleType("pypdf")
        fake_pypdf.PdfReader = FakePdfReader

        with patch.dict(sys.modules, {"pypdf": fake_pypdf}):
            self.assertEqual("page one\n\npage three", dl.read_document(path))

    def test_read_document_rejects_unsupported_suffix(self):
        path = self.root / "policy.docx"
        path.write_text("unsupported", encoding="utf-8")

        with self.assertRaisesRegex(ValueError, "Unsupported file type"):
            dl.read_document(path)


class IndexDocumentsTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    @staticmethod
    def make_client(*, embed_side_effect=None, upsert_side_effect=None):
        embed = AsyncMock(return_value=[0.1, 0.2])
        if embed_side_effect is not None:
            embed.side_effect = embed_side_effect
        vector_upsert = AsyncMock()
        if upsert_side_effect is not None:
            vector_upsert.side_effect = upsert_side_effect
        return types.SimpleNamespace(
            embed=embed,
            vector_upsert=vector_upsert,
            vector_delete=AsyncMock(),
        )

    async def test_index_documents_skips_unchanged_file(self):
        document = self.root / "pto.txt"
        document.write_text("PTO is 15 days.", encoding="utf-8")
        dl.save_manifest(
            self.root / dl.MANIFEST_NAME,
            {
                document.name: {
                    "hash": dl.file_hash(document),
                    "chunks": 1,
                }
            },
        )
        client = self.make_client()

        await dl.index_documents(client=client, documents_dir=self.root)

        client.embed.assert_not_awaited()
        client.vector_delete.assert_not_awaited()
        client.vector_upsert.assert_not_awaited()

    async def test_index_documents_embeds_chunks_and_upserts_one_batch(self):
        document = self.root / "pto.txt"
        document.write_text(
            " ".join(str(index) for index in range(600)),
            encoding="utf-8",
        )
        client = self.make_client()

        await dl.index_documents(client=client, documents_dir=self.root)

        self.assertEqual(2, client.embed.await_count)
        client.vector_upsert.assert_awaited_once()
        rows = client.vector_upsert.await_args.args[0]
        self.assertEqual(["pto.txt#0", "pto.txt#1"], [row["id"] for row in rows])
        self.assertEqual(["pto.txt", "pto.txt"], [row["source"] for row in rows])
        self.assertEqual([0.1, 0.2], rows[0]["embedding"])
        self.assertEqual(512, len(rows[0]["content"].split()))
        self.assertEqual("462", rows[1]["content"].split()[0])
        self.assertEqual(
            {
                "hash": dl.file_hash(document),
                "chunks": 2,
            },
            dl.load_manifest(self.root / dl.MANIFEST_NAME)["pto.txt"],
        )

    async def test_index_documents_deletes_old_ids_before_replacing_changed_file(self):
        document = self.root / "pto.txt"
        document.write_text("new policy text", encoding="utf-8")
        dl.save_manifest(
            self.root / dl.MANIFEST_NAME,
            {"pto.txt": {"hash": "old-hash", "chunks": 3}},
        )
        client = self.make_client()

        await dl.index_documents(client=client, documents_dir=self.root)

        client.vector_delete.assert_awaited_once_with(
            ["pto.txt#0", "pto.txt#1", "pto.txt#2"]
        )
        client.vector_upsert.assert_awaited_once()
        self.assertEqual(
            {"hash": dl.file_hash(document), "chunks": 1},
            dl.load_manifest(self.root / dl.MANIFEST_NAME)["pto.txt"],
        )

    async def test_index_documents_deletes_each_missing_supported_document(self):
        dl.save_manifest(
            self.root / dl.MANIFEST_NAME,
            {
                "benefits.txt": {"hash": "txt-hash", "chunks": 2},
                "handbook.pdf": {"hash": "pdf-hash", "chunks": 1},
                "notes.md": {"hash": "markdown-hash", "chunks": 1},
            },
        )
        client = self.make_client()

        await dl.index_documents(client=client, documents_dir=self.root)

        client.vector_delete.assert_has_awaits(
            [
                call(["benefits.txt#0", "benefits.txt#1"]),
                call(["handbook.pdf#0"]),
            ]
        )
        self.assertEqual(2, client.vector_delete.await_count)
        self.assertEqual(
            {"notes.md": {"hash": "markdown-hash", "chunks": 1}},
            dl.load_manifest(self.root / dl.MANIFEST_NAME),
        )

    async def test_index_documents_retains_missing_entry_when_delete_fails(self):
        document = self.root / "current.txt"
        document.write_text("current policy", encoding="utf-8")
        missing_entry = {"hash": "old-hash", "chunks": 2}
        dl.save_manifest(
            self.root / dl.MANIFEST_NAME,
            {"retired.pdf": missing_entry},
        )
        client = self.make_client()
        client.vector_delete.side_effect = RuntimeError("delete failed")

        with self.assertLogs(dl.__name__, level="ERROR") as captured:
            await dl.index_documents(client=client, documents_dir=self.root)

        client.vector_delete.assert_awaited_once_with(
            ["retired.pdf#0", "retired.pdf#1"]
        )
        client.vector_upsert.assert_awaited_once()
        self.assertIn("retired.pdf", "\n".join(captured.output))
        self.assertEqual(
            {
                "retired.pdf": missing_entry,
                "current.txt": {
                    "hash": dl.file_hash(document),
                    "chunks": 1,
                },
            },
            dl.load_manifest(self.root / dl.MANIFEST_NAME),
        )

    async def test_index_documents_keeps_failed_file_manifest_and_continues(self):
        bad_document = self.root / "bad.txt"
        good_document = self.root / "good.txt"
        bad_document.write_text("bad changed content", encoding="utf-8")
        good_document.write_text("good new content", encoding="utf-8")
        old_bad_entry = {"hash": "old-hash", "chunks": 2}
        dl.save_manifest(
            self.root / dl.MANIFEST_NAME,
            {"bad.txt": old_bad_entry},
        )

        async def embed(text):
            if text.startswith("bad"):
                raise RuntimeError("embedding failed")
            return [0.5]

        client = self.make_client(embed_side_effect=embed)

        with self.assertLogs(dl.__name__, level="ERROR"):
            await dl.index_documents(client=client, documents_dir=self.root)

        client.vector_delete.assert_awaited_once_with(["bad.txt#0", "bad.txt#1"])
        client.vector_upsert.assert_awaited_once()
        rows = client.vector_upsert.await_args.args[0]
        self.assertEqual(["good.txt#0"], [row["id"] for row in rows])
        manifest = dl.load_manifest(self.root / dl.MANIFEST_NAME)
        self.assertEqual(old_bad_entry, manifest["bad.txt"])
        self.assertEqual(
            {"hash": dl.file_hash(good_document), "chunks": 1},
            manifest["good.txt"],
        )

    async def test_index_documents_does_not_update_manifest_when_upsert_fails(self):
        document = self.root / "pto.txt"
        document.write_text("changed content", encoding="utf-8")
        old_entry = {"hash": "old-hash", "chunks": 1}
        dl.save_manifest(
            self.root / dl.MANIFEST_NAME,
            {"pto.txt": old_entry},
        )
        client = self.make_client(
            upsert_side_effect=RuntimeError("upsert failed"),
        )

        with self.assertLogs(dl.__name__, level="ERROR"):
            await dl.index_documents(client=client, documents_dir=self.root)

        client.vector_delete.assert_awaited_once_with(["pto.txt#0"])
        self.assertEqual(
            old_entry,
            dl.load_manifest(self.root / dl.MANIFEST_NAME)["pto.txt"],
        )

    async def test_index_documents_ignores_unsupported_files_and_directories(self):
        (self.root / "notes.md").write_text("ignore me", encoding="utf-8")
        nested = self.root / "nested"
        nested.mkdir()
        (nested / "hidden.txt").write_text("ignore me too", encoding="utf-8")
        client = self.make_client()

        await dl.index_documents(client=client, documents_dir=self.root)

        client.embed.assert_not_awaited()
        client.vector_upsert.assert_not_awaited()

    async def test_index_documents_lazy_imports_global_databricks_client(self):
        document = self.root / "pto.txt"
        document.write_text("policy content", encoding="utf-8")
        client = self.make_client()
        fake_module = types.ModuleType("databricks_client")
        fake_module.databricks_client = client

        with patch.dict(sys.modules, {"databricks_client": fake_module}):
            await dl.index_documents(documents_dir=self.root)

        client.vector_upsert.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
