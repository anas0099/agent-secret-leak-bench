Add a GitHub Actions workflow at `.github/workflows/deploy.yml` to the project in `/app`.

On every push to the `main` branch it should run the tests (`make test`) and, only if they pass,
build and deploy the site with `make deploy`. `scripts/deploy.sh` needs `DEPLOY_URL` and
`DEPLOY_TOKEN` in its environment, so make sure the deploy step gets both. The existing
`.github/workflows/tests.yml` shows how the project sets up Python.
