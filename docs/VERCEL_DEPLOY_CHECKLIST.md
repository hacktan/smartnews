# Vercel Deploy Checklist (Frontend)

1. Reuse the existing Vercel project `frontend` on the Hobby plan.
2. Verify the production alias is `frontend-chi-brown-98.vercel.app`.
3. Use the `frontend` directory of `hacktan/smartnews` as the deployment root. The April 2026 release was deployed via CLI without Git auto-deployment.
4. Set environment variable:
   - `NEXT_PUBLIC_API_URL=https://smartnews-api.onrender.com`
5. Confirm the Render API has the [reviewed edition](FRONT_PAGE.md) before building. The front page and its lead articles use pre-rendered HTML.
6. Deploy from `frontend` using the linked project and check the production alias.

Post-deploy checks:
- Homepage loads without API errors.
- `/stories`, `/search?q=ai`, `/sources` and a category linked from the homepage render data.
- Server requests target `https://smartnews-api.onrender.com/api/...`.
- Verify the HTML, claim evidence, source links and cross-links with the published edition check in the front page guide.
