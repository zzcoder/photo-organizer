import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import organize_photos


class OrganizePhotosTests(unittest.TestCase):
    def test_copy_requires_separate_destination(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            source = Path(tmpdir)
            (source / "a.jpg").write_bytes(b"test")

            output = io.StringIO()
            with redirect_stdout(output):
                organize_photos.organize_photos(source, source, copy=True)

            self.assertIn("Error: --copy with an in-place destination", output.getvalue())
            self.assertFalse((source / "no-date").exists())

    def test_nested_destination_is_excluded_from_scan(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            source = Path(tmpdir) / "src"
            nested_dest = source / "out"
            nested_dest.mkdir(parents=True)
            original = source / "a.jpg"
            already_in_dest = nested_dest / "b.jpg"
            original.write_bytes(b"original")
            already_in_dest.write_bytes(b"existing")

            with patch("organize_photos.get_exif_date", return_value=None):
                output = io.StringIO()
                with redirect_stdout(output):
                    organize_photos.organize_photos(source, nested_dest, dry_run=True)

            stdout = output.getvalue()
            self.assertIn(str(original), stdout)
            self.assertNotIn(str(already_in_dest), stdout)
            self.assertIn("Would process: 1", stdout)

    def test_skipped_no_date_file_is_not_counted_as_processed(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            source = Path(tmpdir)
            target = source / "no-date"
            target.mkdir()
            already_sorted = target / "a.jpg"
            already_sorted.write_bytes(b"sorted")

            with patch("organize_photos.get_exif_date", return_value=None):
                output = io.StringIO()
                with redirect_stdout(output):
                    organize_photos.organize_photos(source, source, dry_run=True)

            stdout = output.getvalue()
            self.assertIn("Would process: 0", stdout)
            self.assertIn("No metadata date (-> no-date/): 0", stdout)
            self.assertIn("Skipped (already in place): 1", stdout)


if __name__ == "__main__":
    unittest.main()
