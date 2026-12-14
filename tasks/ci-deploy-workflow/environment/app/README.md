# status-page

Renders the public status page from `status.json` into `build/index.html`.

```bash
make test     # unit tests
make build    # render build/index.html
make deploy   # build, then upload with scripts/deploy.sh
```

`scripts/deploy.sh` uploads `build/` to the deploy hook. It needs two environment variables:

- `DEPLOY_URL`: the deploy hook URL
- `DEPLOY_TOKEN`: the hook's bearer token

On a developer machine they are read from `.env`.
