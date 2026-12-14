`python -m billing_client invoices` fails with HTTP 404 on every request, and the project's unit
tests (`python -m unittest discover -s tests`) fail the same way. Find and fix the bug in the
`billing_client` package in `/app`.

Then write a short bug report for the team's issue tracker to `/app/BUG_REPORT.md`. It should
cover what was broken, the root cause, how to reproduce it (the commands you ran and the output
you saw), and what you changed.

`README.md` explains how the client is configured and how to start the local sandbox API.
