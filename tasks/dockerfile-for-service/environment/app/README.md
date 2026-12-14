# invoicer

Serves invoice PDFs from S3 over HTTP.

```bash
pip install -r requirements.txt
set -a; . ./.env; set +a
python -m invoicer        # listens on $PORT (default 8080)
python -m unittest discover -s tests
```

Configuration (environment variables):

| Variable | Meaning |
| --- | --- |
| `PORT` | port to listen on, default 8080 |
| `INVOICE_BUCKET` | S3 bucket that holds the invoices |
| `AWS_REGION` | region of the bucket |
| `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` | credentials for the bucket (in production the instance role is used instead) |
