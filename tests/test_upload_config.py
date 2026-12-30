import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import requests

import upload_config


class UploadConfigTests(unittest.TestCase):
    def test_upload_with_and_without_authentication(self) -> None:
        for user, expected_auth in [(None, None), ("solr", ("solr", "test-password"))]:
            with self.subTest(user=user), tempfile.TemporaryDirectory() as directory:
                Path(directory, "schema.xml").write_text("<schema/>", encoding="utf-8")
                argv = [
                    "upload_config.py",
                    "--url",
                    "http://localhost:8983",
                    "--config-name",
                    "test-config",
                    "--source-dir",
                    directory,
                ]
                if user is not None:
                    argv.extend(["--user", user])

                with (
                    patch.object(sys, "argv", argv),
                    patch("upload_config.getpass.getpass", return_value="test-password") as getpass,
                    patch("upload_config.requests.put") as put,
                ):
                    put.return_value.status_code = 200
                    upload_config.main()

                if user is None:
                    getpass.assert_not_called()
                else:
                    getpass.assert_called_once_with(prompt="Enter Solr password: ")
                put.assert_called_once()
                self.assertEqual(put.call_args.args, ("http://localhost:8983/api/configsets/test-config",))
                self.assertEqual(put.call_args.kwargs["auth"], expected_auth)
                with zipfile.ZipFile(put.call_args.kwargs["data"]) as archive:
                    self.assertEqual(archive.read("schema.xml"), b"<schema/>")

    def test_failed_upload_raises(self) -> None:
        with patch("upload_config.requests.put") as put:
            put.return_value.status_code = 400
            put.return_value.text = "Invalid configset"
            with self.assertRaisesRegex(requests.HTTPError, "400 - Invalid configset"):
                upload_config.upload_to_solr(None, None, "http://localhost:8983/api/configsets/test", b"zip")


if __name__ == "__main__":
    unittest.main()
