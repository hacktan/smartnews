# Render Deploy Checklist (API)

1. Open the existing `smartnews-api` service on Render. Create a Blueprint only for a new environment.
2. Verify the repository is `hacktan/smartnews` and the instance is Free.
3. Confirm `render.yaml` is detected.
4. In service env vars:
   - `DB_PATH=smartnews.duckdb`
   - `GITHUB_REPOSITORY=hacktan/smartnews`
   - `GITHUB_RELEASE_TAG=db-latest`
   - The start command sets `GITHUB_DB_ASSET_NAME=smartnews-20261229-r6.duckdb` for the reviewed edition. It takes precedence over any service variable.
   - `CORS_ORIGINS=*`
   - Leave `GITHUB_TOKEN` unset. The public release needs no credential.
   - Check the start command matches `render.yaml`. The `env -u GITHUB_TOKEN` prefix ignores any legacy token for this process.
5. Deploy.
6. After first boot, test:
   - `GET /health` -> `{"status":"ok"}`
7. Smoke test endpoints:
   - `GET /api/home`
   - `GET /api/categories`
   - `GET /api/stories?limit=5`

If boot fails:
- Check logs for release tag/asset mismatch (`db-latest` + `smartnews-20261229-r6.duckdb`).
- To restore the initial December release, set the asset to `smartnews-20261229.duckdb` and sync the Blueprint.
- To restore the April archive, set the asset name in the start command to `smartnews.duckdb` and redeploy. Keep the local download path unchanged.
- If release metadata returns HTTP 401, check the start command and verify the release is still public. Never paste secrets into the command.
- A healthy process can still serve old data. Check the latest publication date and review the release before sharing the site.
