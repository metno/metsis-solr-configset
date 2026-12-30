import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import requests

import upload_config


class UploadConfigTests(unittest.TestCase):
    def test_cli_version_override_changes_only_archived_solrconfig(self) -> None:
        source = Path(upload_config.__file__).parent / "conf"
        original = (source / "solrconfig.xml").read_bytes()
        self.assertEqual(original.count(b"<luceneMatchVersion>9.12</luceneMatchVersion>"), 1)
        for version in [None, "10.4", "10.4.0"]:
            with self.subTest(version=version):
                argv = [
                    "upload_config.py", "--url", "http://localhost:8983",
                    "--config-name", "test-config", "--source-dir", str(source),
                ]
                if version is not None:
                    argv.extend(["--lucene-match-version", version])
                with patch.object(sys, "argv", argv), patch("upload_config.requests.put") as put:
                    put.return_value.status_code = 200
                    upload_config.main()
                expected = original if version is None else original.replace(
                    b"<luceneMatchVersion>9.12</luceneMatchVersion>",
                    f"<luceneMatchVersion>{version}</luceneMatchVersion>".encode("ascii"),
                )
                with zipfile.ZipFile(put.call_args.kwargs["data"]) as archive:
                    self.assertEqual(archive.read("solrconfig.xml"), expected)
                    for name in archive.namelist():
                        if name != "solrconfig.xml":
                            self.assertEqual(archive.read(name), (source / name).read_bytes())
                self.assertEqual((source / "solrconfig.xml").read_bytes(), original)

    def test_override_ignores_comments_and_rejects_missing_or_duplicate_elements(self) -> None:
        commented = b"<!-- <luceneMatchVersion>8.0</luceneMatchVersion> -->"
        element = b"<luceneMatchVersion>9.12</luceneMatchVersion>"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, "solrconfig.xml")
            for count in [0, 1, 2]:
                with self.subTest(count=count):
                    original = b"<config>" + commented + element * count + b"</config>"
                    path.write_bytes(original)
                    if count == 1:
                        zipped = upload_config.zip_configset_in_memory(directory, lucene_match_version="10.4")
                        with zipfile.ZipFile(zipped) as archive:
                            self.assertEqual(
                                archive.read("solrconfig.xml"),
                                original.replace(element, b"<luceneMatchVersion>10.4</luceneMatchVersion>"),
                            )
                    else:
                        with self.assertRaisesRegex(ValueError, "exactly one"):
                            upload_config.zip_configset_in_memory(directory, lucene_match_version="10.4")
                    self.assertEqual(path.read_bytes(), original)

    def test_override_rejects_missing_file_and_invalid_version(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(FileNotFoundError):
                upload_config.zip_configset_in_memory(directory, lucene_match_version="10.4")
            for version in ["", "10", "10.x", "10.4</luceneMatchVersion>", " 10.4", "10.4.0.1"]:
                with self.subTest(version=version), self.assertRaisesRegex(ValueError, "Lucene version"):
                    upload_config.zip_configset_in_memory(directory, lucene_match_version=version)
        with (
            patch.object(sys, "argv", [
                "upload_config.py", "--url", "http://localhost:8983",
                "--config-name", "test-config", "--lucene-match-version", "10.x",
            ]),
            patch("upload_config.requests.put") as put,
            self.assertRaises(SystemExit) as error,
        ):
            upload_config.main()
        self.assertEqual(error.exception.code, 2)
        put.assert_not_called()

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
