# metsis-solr-configset

[![Solr 9](https://img.shields.io/github/check-runs/metno/metsis-solr-configset/master?nameFilter=test-solr-schema%20%289%29&label=Solr%209)](https://github.com/metno/metsis-solr-configset/actions/workflows/solr.yml)
[![Solr 10](https://img.shields.io/github/check-runs/metno/metsis-solr-configset/master?nameFilter=test-solr-schema%20%2810%29&label=Solr%2010)](https://github.com/metno/metsis-solr-configset/actions/workflows/solr.yml)
[![Python tests](https://img.shields.io/github/actions/workflow/status/metno/metsis-solr-configset/python-tests.yml?branch=master&label=pytest)](https://github.com/metno/metsis-solr-configset/actions/workflows/python-tests.yml)
[![Xml-lint](https://img.shields.io/github/actions/workflow/status/metno/metsis-solr-configset/xmllint.yml?branch=master&label=xmllint)](https://github.com/metno/metsis-solr-configset/actions/workflows/xmllint.yml)

This repository contains Solr configset and solr schema for indexing MMD files. Atomic updates are supported.
This repo should always be compatible with the latest [release](https://github.com/metno/mmd/releases) of the
[MMD specification](https://github.com/metno/mmd).

Tagging releases from this repository should follow the versioning from the MMD repository.

The deprecated `geospatial_bounds` field has been removed. Index and query spatial
data using `geospatial_bounds3d` instead; update older clients and reindex records
that have not yet been indexed into the replacement field.

The optional language-identification processors use LangDetect instead of the
Tika implementation removed in Solr 10. Detection results may differ.

## Releases

### Latest release

![GitHub tag (latest by date)](https://img.shields.io/github/v/tag/metno/metsis-solr-configset)

### Previous releases

- v3.5.3-solr9 - 2025-08-28 - For Solr 9.10 MMD v3.4
- v3.4-solr9 - 2023-02-10 - For Solr 9.1 MMD v3.4
- v3.4-solr8 - 2023-02-10 - For Solr 8.11 MMD v3.4

### Tools - upload_config.py

This script uploads this schema configset to a given Solr cloud.

|Argument       |Description                                               | Required|
|:--------------|----------------------------------------------------------|--------:|
| --user        | The Solr username for authentication.                    | No      |
| --url         | The Solr Cloud base url (e.g., <<http://solr:8983>).     |  Yes    |
| --config-name | The name of the configset to be upladed (e.g. adc-4.1.0).|  Yes    |
| --source-dir  | Path to the directory to compress (default: 'conf')      | No      |

Example: `./upload_config.py --user solr --url http://solr:8983 --config-name adc-4.1.0`

Omit `--user` for an unauthenticated upload. When `--user` is provided, the script prompts for the password.

## Compatibility testing

CI tests Solr 9 and 10 in single-node SolrCloud mode with embedded ZooKeeper.
Both matrix jobs run independently, and each reports its exact Solr version in
the job log and summary. Badges show results for `master`, not pull requests,
and may be delayed by caching; use the pull request checks for live results.
It uploads `conf/` using `upload_config.py`, creates a collection from the
uploaded configset, and tests indexing, atomic updates, and language detection.
The separate Python workflow runs pytest for the uploader and vocabulary scripts.
The uploader requires the Python `requests` package and exits with an error if
Solr rejects the upload. Unauthenticated uploads are untrusted; features such
as XSLT transforms require an authenticated upload on Solr 9.
