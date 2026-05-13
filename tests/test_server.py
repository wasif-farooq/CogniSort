"""
Tests for AI-Powered File Organizer MCP Server

Tests the batch review workflow where AI analyzes via OpenCode,
then server executes the plan.
"""

import os
import sys
import tempfile
import shutil
from pathlib import Path
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from server import FileAnalyzer, FileOrganizer, MCPServer


class TestFileAnalyzer:
    """Test the FileAnalyzer class."""

    def setup_method(self):
        """Create temp files for testing."""
        self.temp_dir = tempfile.mkdtemp()
        self.analyzer = FileAnalyzer()

    def teardown_method(self):
        """Clean up temp files."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_read_text_file_preview(self):
        """Test reading text file preview."""
        test_file = Path(self.temp_dir) / "test.txt"
        test_content = "Invoice #1234\nTotal: $500.00" * 50
        test_file.write_text(test_content)

        preview = self.analyzer.read_file_preview(str(test_file))
        assert len(preview) <= 2000
        assert "Invoice" in preview

    def test_read_binary_file_preview(self):
        """Test binary file returns indicator."""
        test_file = Path(self.temp_dir) / "test.pdf"
        test_file.write_bytes(b"fake pdf content")

        preview = self.analyzer.read_file_preview(str(test_file))
        assert "Binary" in preview

    def test_analyze_file_metadata(self):
        """Test extracting file metadata."""
        test_file = Path(self.temp_dir) / "test.txt"
        test_file.write_text("test content")

        file_info = self.analyzer.analyze_file(str(test_file))
        assert file_info.name == "test.txt"
        assert file_info.extension == ".txt"
        assert file_info.size_mb < 0.001
        assert file_info.file_hash

    def test_compute_hash(self):
        """Test file hash computation."""
        test_file = Path(self.temp_dir) / "test.txt"
        test_file.write_text("test content")

        hash1 = self.analyzer._compute_hash(str(test_file))
        hash2 = self.analyzer._compute_hash(str(test_file))
        assert hash1 == hash2


class TestFileOrganizer:
    """Test the FileOrganizer class."""

    def setup_method(self):
        """Create temp directory for testing."""
        self.temp_dir = tempfile.mkdtemp()
        self.organizer = FileOrganizer()

    def teardown_method(self):
        """Clean up temp directory."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_analyze_folder(self):
        """Test analyzing all files in a folder."""
        test_files = ["file1.txt", "file2.py", "file3.jpg"]

        for filename in test_files:
            test_file = Path(self.temp_dir) / filename
            test_file.write_text(f"content of {filename}")

        result = self.organizer.analyze_folder(self.temp_dir)

        assert "error" not in result
        assert result['total_files'] == 3
        assert len(result['files']) == 3

        names = [f['name'] for f in result['files']]
        assert 'file1.txt' in names
        assert 'file2.py' in names
        assert 'file3.jpg' in names

    def test_analyze_single_file(self):
        """Test analyzing a single file."""
        test_file = Path(self.temp_dir) / "test.txt"
        test_file.write_text("Invoice #1234\nTotal: $500.00")

        result = self.organizer.analyze_single_file(str(test_file))

        assert "error" not in result
        assert result['name'] == "test.txt"
        assert result['extension'] == ".txt"
        assert "Invoice" in result['preview']

    def test_skip_hidden_files(self):
        """Test that hidden files are skipped."""
        test_file = Path(self.temp_dir) / ".hidden"
        test_file.write_text("hidden content")

        result = self.organizer.analyze_folder(self.temp_dir)

        assert result['skipped_count'] == 1
        assert len(result['files']) == 0

    def test_skip_system_files(self):
        """Test that system files are skipped."""
        for filename in ['.DS_Store', 'Thumbs.db']:
            test_file = Path(self.temp_dir) / filename
            test_file.write_text("system file")

        result = self.organizer.analyze_folder(self.temp_dir)

        assert result['skipped_count'] == 2
        assert result['total_files'] == 0

    def test_execute_organization(self):
        """Test executing a file organization plan."""
        test_files = ["invoice.pdf", "photo.jpg", "report.docx"]

        for filename in test_files:
            test_file = Path(self.temp_dir) / filename
            test_file.write_text(f"content of {filename}")

        plan = [
            {"file": "invoice.pdf", "folder": "Invoices"},
            {"file": "photo.jpg", "folder": "Images"},
            {"file": "report.docx", "folder": "Reports"}
        ]

        result = self.organizer.execute_organization(self.temp_dir, plan)

        assert result['success']
        assert result['moved_count'] == 3

        assert (Path(self.temp_dir) / "Invoices" / "invoice.pdf").exists()
        assert (Path(self.temp_dir) / "Images" / "photo.jpg").exists()
        assert (Path(self.temp_dir) / "Reports" / "report.docx").exists()

    def test_duplicate_handling(self):
        """Test handling duplicate filenames."""
        test_file = Path(self.temp_dir) / "test.txt"
        test_file.write_text("original content")

        Path(self.temp_dir) / "Invoices" / "test.txt"
        (Path(self.temp_dir) / "Invoices").mkdir()
        (Path(self.temp_dir) / "Invoices" / "test.txt").write_text("existing content")

        plan = [{"file": "test.txt", "folder": "Invoices"}]
        result = self.organizer.execute_organization(self.temp_dir, plan)

        assert result['success']
        assert len(result['skipped_duplicates']) == 1
        assert "test_1.txt" in result['skipped_duplicates'][0]['renamed_to']

    def test_undo_operation(self):
        """Test undoing last operation."""
        test_file = Path(self.temp_dir) / "test.txt"
        test_file.write_text("content")

        plan = [{"file": "test.txt", "folder": "Folder"}]
        self.organizer.execute_organization(self.temp_dir, plan)

        result = self.organizer.undo_last_operation()

        assert "error" not in result
        assert result['success']
        assert (Path(self.temp_dir) / "test.txt").exists()

    def test_file_categorization(self):
        """Test file categorization for AI context."""
        test_file = Path(self.temp_dir) / "test.py"
        test_file.write_text("print('hello')")

        result = self.organizer.analyze_single_file(str(test_file))
        assert result['file_type'] == 'text'

        test_file = Path(self.temp_dir) / "test.jpg"
        test_file.write_bytes(b"fake image")
        result = self.organizer.analyze_single_file(str(test_file))
        assert result['file_type'] == 'binary'


class TestMCPServer:
    """Test MCP server initialization."""

    def test_server_initialization(self):
        """Test server can be initialized."""
        server = MCPServer()
        assert server is not None


def run_tests():
    """Run all tests."""
    import pytest
    pytest.main([__file__, "-v"])


if __name__ == "__main__":
    run_tests()