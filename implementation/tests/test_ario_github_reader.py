from pathlib import Path
from io import BytesIO
import zipfile

from research import ario_github_reader as r


def test_query_terms_keep_persian_and_english_concepts():
    terms = r.query_terms("منیت و هویت در رابطه اجتماعی و causal affect")
    assert "منیت" in terms
    assert "هویت" in terms
    assert "causal" in terms
    assert "affect" in terms
    assert "در" not in terms
    expanded = r.expanded_terms("منیت و هویت در رابطه اجتماعی و علیت احساس")
    assert {"ego", "selfhood", "identity", "social", "causality", "affect"}.issubset(set(expanded))


def test_secret_redaction_covers_private_key_and_github_token():
    fake_token = "ghp_" + ("A" * 30)
    source = (
        "public text\n"
        + fake_token
        + "\n-----BEGIN PRIVATE KEY-----\nsecret-material\n-----END PRIVATE KEY-----\n"
    )
    cleaned = r._redact_secrets(source)
    assert fake_token not in cleaned
    assert "secret-material" not in cleaned
    assert "REDACTED" in cleaned
    assert cleaned.count("\n") == source.count("\n")


def test_requested_line_range_parses_english_and_persian_digits():
    assert r._requested_line_range("Read docs/identity.md lines 11-20") == (11, 20)
    assert r._requested_line_range("فایل docs/identity.md را خطوط ۱۱ تا ۲۰ بخوان") == (11, 20)
    assert r._requested_line_range("lines 20-11") is None
    assert r._requested_line_range("no explicit range") is None


def test_line_snippets_include_exact_line_numbers():
    content = "\n".join([
        "line one", "line two", "identity is a concept", "line four",
        "causal affect appears here", "line six",
    ])
    result = r._line_snippets(content, ["identity", "causal"], 600)
    assert "L3: identity is a concept" in result
    assert "L5: causal affect appears here" in result


def test_scan_repository_reads_code_docs_and_indexes_images(tmp_path: Path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "implementation").mkdir()
    (tmp_path / "assets").mkdir()
    (tmp_path / "docs" / "identity.md").write_text(
        "The social relation can shape identity and selfhood.\nSecond line.\n",
        encoding="utf-8",
    )
    (tmp_path / "implementation" / "causal_affect.py").write_text(
        "def causal_affect():\n    return 'emotion causality'\n",
        encoding="utf-8",
    )
    (tmp_path / "assets" / "identity-map.png").write_bytes(b"not-real-image")
    result = r.scan_repository(tmp_path, "identity social relation causal affect", "a" * 40)
    assert result["inventory"]["text_files_scanned"] == 2
    assert result["inventory"]["image_files_discovered"] == 1
    assert "identity.md" in result["text"]
    assert "causal_affect.py" in result["text"]
    assert "identity-map.png" in result["image_text"]
    assert "pixels not decoded" in result["image_text"]
    assert "blob/" + "a" * 40 in result["text"]

    full_result = r.scan_repository(tmp_path, "read docs/identity.md", "a" * 40)
    assert "Explicit file read: total source lines=2; returned L1-L2." in full_result["text"]
    assert "L1: The social relation can shape identity and selfhood." in full_result["text"]


def test_scan_repository_honors_explicit_line_range_and_one_file_focus(tmp_path: Path):
    (tmp_path / "docs").mkdir()
    target = tmp_path / "docs" / "identity.md"
    target.write_text(
        "\n".join(f"target line {number} identity" for number in range(1, 71)),
        encoding="utf-8",
    )
    (tmp_path / "docs" / "other-identity.md").write_text(
        "identity " * 500,
        encoding="utf-8",
    )

    result = r.scan_repository(
        tmp_path,
        "Read docs/identity.md lines 11-20",
        "a" * 40,
    )

    assert "Explicit source range requested: L11-L20" in result["text"]
    assert "L11: target line 11 identity" in result["text"]
    assert "L20: target line 20 identity" in result["text"]
    assert "L10:" not in result["text"]
    assert "L21:" not in result["text"]
    assert "other-identity.md" not in result["text"]
    assert result["inventory"]["files_selected_for_context"] == ["docs/identity.md"]
    assert result["inventory"]["requested_line_range"] == [11, 20]


def test_scan_repository_rejects_line_ranges_over_the_limit(tmp_path: Path):
    (tmp_path / "identity.md").write_text(
        "\n".join(f"line {number}" for number in range(1, 100)),
        encoding="utf-8",
    )
    result = r.scan_repository(
        tmp_path,
        "Read identity.md lines 1-41",
        "a" * 40,
    )
    assert "exceeds the maximum of 40 lines" in result["text"]
    assert "L1: line 1" not in result["text"]


def test_scan_repository_excludes_sensitive_paths_and_env_files(tmp_path: Path):
    (tmp_path / "secrets").mkdir()
    (tmp_path / "secrets" / "notes.md").write_text("identity secret", encoding="utf-8")
    (tmp_path / ".env").write_text("TOKEN=do-not-read", encoding="utf-8")
    (tmp_path / "public.md").write_text("identity public context", encoding="utf-8")
    result = r.scan_repository(tmp_path, "identity", "a" * 40)
    assert "public.md" in result["text"]
    assert "notes.md" not in result["text"]
    assert "do-not-read" not in result["text"]


def test_extract_attachment_links_deduplicates_and_strips_signed_queries():
    url = "https://github.com/user-attachments/assets/abc_123"
    private_url = "https://private-user-images.githubusercontent.com/123/image.png?token=example-signature"
    found = r._attachment_links(f"![diagram]({url})\n{url}\n{private_url}")
    assert found == [url, "https://private-user-images.githubusercontent.com/123/image.png"]
    assert "example-signature" not in "\n".join(found)


def test_build_repository_context_is_bounded_and_reports_scope(tmp_path: Path, monkeypatch):
    (tmp_path / "identity.md").write_text("identity and social relation", encoding="utf-8")
    monkeypatch.setattr(
        r, "collect_github_discussions",
        lambda prompt, token: {"text": "### Issue #7: identity\nSource: https://github.com/x/y/issues/7",
                               "issues": 1, "pull_requests": 0, "error": None},
    )
    context, stats = r.build_repository_context(
        "identity social relation", tmp_path, "test-token", "b" * 40
    )
    assert "READ-ONLY ARIO GITHUB RESEARCH RETRIEVAL" in context
    assert "Issue #7" in context
    assert "not a claim that every source was exhaustively read" in context
    assert stats["issues_inspected"] == 1
    assert len(context) <= r.MAX_TOTAL_CONTEXT_CHARS


def test_build_repository_context_skips_remote_discussions_for_line_ranges(tmp_path: Path, monkeypatch):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "identity.md").write_text(
        "identity is a process\nselfhood is a separate question\n",
        encoding="utf-8",
    )

    def unexpected_remote_search(prompt, token):
        raise AssertionError("line-range reading must not add unrelated remote discussions")

    monkeypatch.setattr(r, "collect_github_discussions", unexpected_remote_search)
    context, stats = r.build_repository_context(
        "Read docs/identity.md lines 1-2",
        tmp_path,
        "test-token",
        "b" * 40,
    )

    assert "L1: identity is a process" in context
    assert "L2: selfhood is a separate question" in context
    assert "docs/identity.md" in context
    assert stats["issues_inspected"] == 0
    assert stats["pull_requests_inspected"] == 0


def test_search_api_builds_repo_scoped_issue_and_pr_queries(monkeypatch):
    seen = []

    def fake_get(path, token, max_bytes=3_000_000):
        seen.append(path)
        return {"items": []}

    monkeypatch.setattr(r, "_api_get", fake_get)
    assert r._search_api("issue", ["identity", "social"], "token") == []
    assert r._search_api("pr", ["causal", "affect"], "token") == []
    assert "search/issues?" in seen[0]
    assert "search/issues?" in seen[1]
    assert "is%3Aissue" in seen[0]
    assert "is%3Apr" in seen[1]


def test_collect_github_discussions_reads_matching_issue_and_pr(monkeypatch):
    def fake_search(kind, terms, token):
        number = 10 if kind == "issue" else 20
        return [{"number": number, "title": f"{kind} identity social", "body": "identity social relation"}]

    calls = []

    def fake_get(path, token, max_bytes=3_000_000, max_pages=4):
        calls.append(path)
        clean_path = path.split("?", 1)[0]
        if clean_path.endswith("/issues/10"):
            return {"number": 10, "title": "Identity issue", "body": "identity social relation",
                    "state": "open", "updated_at": "2026-12-24"}
        if clean_path.endswith("/issues/10/comments"):
            return [{"user": {"login": "owner"}, "body": "identity and social relation"}]
        if clean_path.endswith("/pulls/20"):
            return {"number": 20, "title": "Identity PR", "body": "identity social patch",
                    "state": "open", "merged": False, "updated_at": "2026-12-24",
                    "head": {"ref": "feature/identity", "sha": "c" * 40}}
        if clean_path.endswith("/issues/20/comments") or clean_path.endswith("/pulls/20/reviews") or clean_path.endswith("/pulls/20/comments"):
            return []
        if clean_path.endswith("/pulls/20/files"):
            return [{"filename": "implementation/identity.py", "additions": 1,
                     "deletions": 0, "patch": "+identity = True"}]
        if clean_path.endswith("/contents/implementation/identity.py"):
            return {"encoding": "base64", "content": "aWRlbnRpdHkgY29udGVudA=="}
        return []

    monkeypatch.setattr(r, "_search_api", fake_search)
    monkeypatch.setattr(r, "_paginated_list", fake_get)
    monkeypatch.setattr(r, "_api_get", fake_get)
    result = r.collect_github_discussions("identity social relation", "token")
    assert "Issue #10" in result["text"]
    assert "Pull request #20" in result["text"]
    assert "Full PR-head file excerpt: implementation/identity.py" in result["text"]
    assert "identity content" in result["text"]
    assert result["issues"] == 1
    assert result["pull_requests"] == 1
    assert any("/pulls/20/files" in item for item in calls)



def test_scan_repository_ranks_exact_line_chunks_across_multiple_files(tmp_path: Path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "implementation").mkdir()
    doc_lines = [f"background {i}" for i in range(1, 65)]
    doc_lines[46] = "Identity is shaped by social relations and shared history."
    (tmp_path / "docs" / "identity.md").write_text("\n".join(doc_lines), encoding="utf-8")

    code_lines = [f"# implementation detail {i}" for i in range(1, 65)]
    code_lines[31] = "def causal_relation_identity():"
    code_lines[32] = "    return 'social identity continuity'"
    (tmp_path / "implementation" / "identity_engine.py").write_text(
        "\n".join(code_lines), encoding="utf-8"
    )

    result = r.scan_repository(
        tmp_path, "identity social causal relation", "c" * 40
    )

    assert result["inventory"]["retrieval_mode"] == "ranked_line_chunks"
    selected = result["inventory"]["files_selected_for_context"]
    assert "docs/identity.md" in selected
    assert "implementation/identity_engine.py" in selected
    ranges = result["inventory"]["line_ranges_selected_for_context"]
    assert all(item["start_line"] >= 1 and item["end_line"] >= item["start_line"] for item in ranges)
    assert "Retrieved contiguous source chunk" in result["text"]
    assert "L47: Identity is shaped by social relations and shared history." in result["text"]
    assert "L32: def causal_relation_identity():" in result["text"]
    assert "blob/" + "c" * 40 + "/" in result["text"]


def test_scan_repository_reports_unreadable_or_excluded_inventory_classes(tmp_path: Path):
    (tmp_path / "secrets").mkdir()
    (tmp_path / "secrets" / "token.md").write_text("private credential material", encoding="utf-8")
    (tmp_path / "public.md").write_text("public identity research", encoding="utf-8")
    (tmp_path / "opaque.bin").write_bytes(b"\x00\x01\x02")
    result = r.scan_repository(tmp_path, "identity", "d" * 40)
    inventory = result["inventory"]
    assert inventory["repository_paths_seen"] == 3
    assert inventory["sensitive_files_excluded"] == 1
    assert inventory["unsupported_files_not_extracted"] == 1
    assert inventory["scan_truncated"] is False
    assert "token.md" not in result["text"]


def test_odt_document_extracts_paragraph_and_span_text(tmp_path: Path):
    payload = BytesIO()
    content_xml = (
        '<office:document-content '
        'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
        'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0">'
        '<office:body><office:text><text:p>Ario identity '
        '<text:span>and cognitive memory</text:span></text:p></office:text></office:body>'
        '</office:document-content>'
    )
    with zipfile.ZipFile(payload, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("content.xml", content_xml)

    extracted = r._extract_document(tmp_path / "research.odt", payload.getvalue())
    assert "Ario identity" in extracted
    assert "cognitive memory" in extracted


def test_scan_repository_reports_total_byte_budget_incompleteness(tmp_path: Path, monkeypatch):
    (tmp_path / "a.md").write_text("identity " * 10, encoding="utf-8")
    (tmp_path / "b.md").write_text("identity " * 10, encoding="utf-8")
    (tmp_path / "c.md").write_text("identity", encoding="utf-8")
    monkeypatch.setattr(r, "MAX_TOTAL_BYTES", 100)
    result = r.scan_repository(tmp_path, "identity", "e" * 40)
    inventory = result["inventory"]
    assert inventory["total_byte_budget_skipped"] == 1
    assert inventory["scan_truncated"] is True
    assert inventory["bytes_scanned"] <= 100


def test_docx_extraction_uses_one_aggregate_office_budget(tmp_path: Path):
    payload = BytesIO()
    xml = (
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        '<w:body><w:p><w:r><w:t>' + ("identity " * 20_000) +
        '</w:t></w:r></w:p></w:body></w:document>'
    )
    with zipfile.ZipFile(payload, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in (
            "word/document.xml",
            "word/header1.xml",
            "word/footer1.xml",
            "word/footnotes.xml",
            "word/endnotes.xml",
        ):
            archive.writestr(name, xml)

    extracted = r._extract_document(tmp_path / "research.docx", payload.getvalue())
    assert len(extracted) <= r.MAX_EXTRACTED_DOCUMENT_CHARS
    assert "identity" in extracted


def test_scan_prunes_excluded_directories_before_walking_their_contents(tmp_path: Path, monkeypatch):
    docs = tmp_path / "docs"
    excluded = tmp_path / "node_modules"
    docs.mkdir()
    excluded.mkdir()
    (docs / "identity.md").write_text("identity and social memory", encoding="utf-8")
    (excluded / "hidden.md").write_text("identity secret should not be read", encoding="utf-8")

    actual_walk = r.os.walk
    visited = []

    def tracked_walk(root, topdown=True, followlinks=False):
        for current, directories, files in actual_walk(
            root, topdown=topdown, followlinks=followlinks
        ):
            visited.append(Path(current).relative_to(tmp_path).as_posix())
            yield current, directories, files

    monkeypatch.setattr(r.os, "walk", tracked_walk)
    result = r.scan_repository(tmp_path, "identity", "e" * 40)

    assert "." in visited
    assert "docs" in visited
    assert "node_modules" not in visited
    assert result["inventory"]["repository_paths_seen"] == 1
    assert result["inventory"]["checkout_files_scanned"] == 1
    assert "hidden should not be read" not in result["text"]


def test_chunk_ranking_work_budget_is_bounded_and_reported(tmp_path: Path, monkeypatch):
    source = tmp_path / "identity.md"
    source.write_text(
        "\n".join(f"identity evidence line {index}" for index in range(150)),
        encoding="utf-8",
    )
    monkeypatch.setattr(r, "MAX_CANDIDATE_CHUNKS_SCANNED", 2)

    result = r.scan_repository(tmp_path, "identity", "f" * 40)
    inventory = result["inventory"]

    assert inventory["chunk_windows_scanned"] == 2
    assert inventory["chunk_scan_truncated"] is True
    assert inventory["scan_truncated"] is True
    assert len(inventory["line_ranges_selected_for_context"]) <= 2
