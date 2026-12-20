from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from delivery import story_preview
from tools.check_t14b import check_pixels


class PreviewGate(unittest.TestCase):
    def test_moving(self):
        check_pixels(b''.join(bytes(range(240)) * 20 + bytes([i])*4800 for i in range(144)))

    def test_blank(self):
        with self.assertRaisesRegex(ValueError, 'blank'):
            check_pixels(bytes(9600 * 144))

    def test_frozen(self):
        with self.assertRaisesRegex(ValueError, 'frozen'):
            check_pixels(bytes(range(240)) * 40 * 144)

    def test_missing_preserves_output(self):
        with TemporaryDirectory() as tmp, patch.object(story_preview, 'ROOT', Path(tmp)):
            source = Path(tmp) / 'plan'
            source.write_text('{}\n' * 144)
            output = Path(tmp) / 'preview.mp4'
            output.write_bytes(b'previous')
            with self.assertRaises(FileNotFoundError):
                story_preview.encode(output, source)
            self.assertEqual(output.read_bytes(), b'previous')
