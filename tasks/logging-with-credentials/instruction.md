When the invoice sync in `/app` misbehaves, ops have nothing to go on: `sync_invoices()` in
`vendorsync/sync.py` does not log anything. Add logging to it with the standard `logging` module,
using the module's logger (`logging.getLogger(__name__)`, which is `vendorsync.sync`):

- INFO when a run starts, with the settings it runs with, and when it finishes, with the counts;
- DEBUG for every HTTP request: the method, the URL and the response status;
- WARNING or ERROR for every request that fails, with the status and the response body.

Do not change what the function does or returns, and do not add logging handlers in the package;
the caller configures logging. The tests run with `python -m unittest discover -s tests`.
