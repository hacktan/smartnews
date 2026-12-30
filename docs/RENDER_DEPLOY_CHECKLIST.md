# Render deployment checklist

1. Reuse the existing free `smartnews-api` service connected to the `hacktan/smartnews` main branch.
2. Upload the reviewed edition as a new asset on the public `db-latest` release. Retain the previous asset.
3. Set the filename and SHA-256 digest in [api/install_release.py](../api/install_release.py). Run it from the repository root and check that the installed file matches the output of the edition builder.
4. Sync the [Render Blueprint](../render.yaml). The build fetches the public release directly and verifies the digest before replacing `data/release/edition.duckdb`. It needs no GitHub credentials or release metadata requests. The start command sets `DB_SYNC_ON_STARTUP=false` and expects this file to exist. The original Mac archive remains separate.
5. Check the latest successful deployment and test the edition before deploying the frontend. A healthy process can still be serving an earlier snapshot.

```sh
python3 tests/smoke_api.py https://smartnews-api.onrender.com
python3 tests/contract_api.py https://smartnews-api.onrender.com
python3 tests/live_data_quality.py https://smartnews-api.onrender.com
python3 tests/check_edition.py editions/2026-12-29.json --api https://smartnews-api.onrender.com
```

If the download or digest check fails, inspect the public release, filename and digest and keep the last working deployment in place. To roll back, restore the previous known-good version of the installer and matching code, then rebuild. Avoid storing access tokens in the Blueprint.
