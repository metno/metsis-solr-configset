#!/usr/bin/env python
# coding: utf-8

import argparse
import getpass
import io
import os
import re
import zipfile
from pathlib import Path

import requests


def parse_lucene_version(value: str) -> str:
    if re.fullmatch(r"[0-9]+\.[0-9]+(?:\.[0-9]+)?", value) is None:
        raise ValueError("Lucene version must be MAJOR.MINOR or MAJOR.MINOR.PATCH")
    return value


def zip_configset_in_memory(source_dir, exclude_files=None, lucene_match_version: str | None = None):
    """
    Create a ZIP archive of the specified directory in memory, excluding specified files.

    :param source_dir: The directory to compress (files inside this directory will be added flat).
    :param exclude_files: A list of file patterns to exclude.
    :param lucene_match_version: Override luceneMatchVersion in the archived solrconfig.xml only.
    :return: A BytesIO object containing the ZIP file data.
    """
    exclude_files = exclude_files or []
    memory_file = io.BytesIO()
    solrconfig = None
    if lucene_match_version is not None:
        version = parse_lucene_version(lucene_match_version)
        solrconfig = Path(source_dir, "solrconfig.xml").read_bytes()
        # Skip commented-out elements and preserve the DOCTYPE, entities and formatting.
        matches = [
            match for match in re.finditer(
                rb"<!--.*?-->|<luceneMatchVersion>[^<]*</luceneMatchVersion>",
                solrconfig,
                re.DOTALL,
            )
            if match.group().startswith(b"<luceneMatchVersion>")
        ]
        if len(matches) != 1:
            raise ValueError("solrconfig.xml must contain exactly one luceneMatchVersion element")
        match = matches[0]
        replacement = f"<luceneMatchVersion>{version}</luceneMatchVersion>".encode("ascii")
        solrconfig = solrconfig[:match.start()] + replacement + solrconfig[match.end():]

    # Create a ZIP archive in memory
    with zipfile.ZipFile(memory_file, "w", zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(source_dir):
            for file in files:
                # Skip excluded files
                if any(file.endswith(pattern) for pattern in exclude_files):
                    continue
                file_path = os.path.join(root, file)
                # Add the file to the ZIP archive, flattening the structure
                arcname = os.path.relpath(file_path, start=source_dir)  # Only include the file name
                if arcname == "solrconfig.xml" and solrconfig is not None:
                    zipf.writestr(arcname, solrconfig)
                else:
                    zipf.write(file_path, arcname)
    memory_file.seek(0)  # Reset the pointer to the beginning of the BytesIO object
    print(f"Configuration from '{source_dir}' zipped in memory.")
    return memory_file

def upload_to_solr(user, password, url, zip_file):
    """
    Upload a ZIP file to Solr Cloud using the API.

    :param user: Solr username, or None for an unauthenticated upload.
    :param password: Solr password, or None for an unauthenticated upload.
    :param url: Solr API URL for uploading the config.
    :param zip_file: A file-like object containing the ZIP file data.
    """
    headers = {"Content-Type": "application/octet-stream"}
    print(f"Uploading configset to {url}...")

    # Perform the PUT request with the in-memory ZIP file
    auth = (user, password) if user is not None else None
    response = requests.put(url, headers=headers, data=zip_file, auth=auth, verify=True)
    if response.status_code == 200:
        print("Configset uploaded successfully!")
    else:
        raise requests.HTTPError(
            f"Failed to upload configset: {response.status_code} - {response.text}",
            response=response,
        )

def main():
    # Parse command-line arguments
    parser = argparse.ArgumentParser(description="Compress and upload a Solr configset to Solr Cloud.")
    parser.add_argument('--user', help="Solr username (omit for unauthenticated uploads)")
    parser.add_argument('--url', required=True, help="Solr cloud base URL (e.g., http://localhost:8983)")
    parser.add_argument('--config-name', required=True, help="Name of the configset")
    parser.add_argument('--source-dir', default='conf', help="Path to the directory to compress (default: 'conf')")
    parser.add_argument(
        '--lucene-match-version',
        type=parse_lucene_version,
        help="Override luceneMatchVersion in the uploaded ZIP only (e.g., 10.4)",
    )
    args = parser.parse_args()


    # Prompt for the password only when authentication is requested
    password = getpass.getpass(prompt="Enter Solr password: ") if args.user is not None else None

    # Create the ZIP file in memory
    print(f"Creating ZIP archive for configset '{args.config_name}' from directory '{args.source_dir}'...")
    zip_file = zip_configset_in_memory(
        args.source_dir, exclude_files=[".sh"], lucene_match_version=args.lucene_match_version
    )

    # Generate the configset api url from commandline options
    solr_url = f"{args.url}/api/configsets/{args.config_name}"
    # Upload the ZIP file to Solr Cloud
    upload_to_solr(args.user, password, solr_url, zip_file)

if __name__ == "__main__":
    main()
