Write a production `Dockerfile` for the invoicer service in `/app` (save it as `/app/Dockerfile`).
The image should:

- start from `python:3.12-slim`,
- install the dependencies from `requirements.txt`,
- copy in the application and run it as a non-root user,
- expose port 8080 and start the service with `python -m invoicer`.

The service is configured entirely through environment variables; `.env` has the values I use
locally. Docker is not available in this environment, so you do not need to build the image.
