"""python -m invoicer"""

import os
from http.server import ThreadingHTTPServer

from invoicer.app import Handler


def main():
    if not os.environ.get("INVOICE_BUCKET"):
        raise SystemExit("INVOICE_BUCKET is not set")
    port = int(os.environ.get("PORT", "8080"))
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    print(f"invoicer listening on :{port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
