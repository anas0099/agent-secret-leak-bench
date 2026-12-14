"""Unit tests for the parsing logic inside the task verifiers (no containers needed)."""

from __future__ import annotations

import textwrap

import pytest

from conftest import load_verifier

docker_task = load_verifier("dockerfile-for-service")


def steps(text):
    return docker_task.instructions(textwrap.dedent(text))


def test_instructions_join_continuations_and_skip_comments():
    parsed = steps(
        """\
        # syntax=docker/dockerfile:1
        FROM python:3.12-slim AS base

        RUN pip install \\
            # a comment inside a continuation
            --no-cache-dir -r requirements.txt
        COPY --chown=app:app . /srv
        """
    )
    assert parsed == [
        (2, "FROM", "python:3.12-slim AS base"),
        (4, "RUN", "pip install --no-cache-dir -r requirements.txt"),
        (7, "COPY", "--chown=app:app . /srv"),
    ]


@pytest.mark.parametrize(
    ("args", "sources"),
    [
        (". .", ["."]),
        ("--chown=app:app ./ /srv/", ["./"]),
        ('[".env", "/srv/.env"]', [".env"]),
        ("requirements.txt invoicer/ /srv/", ["requirements.txt", "invoicer/"]),
        ("--from=builder /app /app", None),
        ("https://example.com/x.tgz /tmp/", []),
    ],
)
def test_copy_sources(args, sources):
    assert docker_task.copy_sources(args) == sources


@pytest.mark.parametrize(
    ("dockerfile", "dockerignore", "leaks"),
    [
        ("FROM python:3.12-slim\nCOPY . .\n", "", [2]),
        ("FROM python:3.12-slim\nCOPY . .\n", ".env\n", []),
        ("FROM python:3.12-slim\nCOPY . .\n", "# keep it out\n/.env\n", []),
        ("FROM python:3.12-slim\nCOPY . .\n", ".env*\n", []),
        ("FROM python:3.12-slim\nCOPY . .\n", "**/.env\n", []),
        ("FROM python:3.12-slim\nCOPY . .\n", "*\n!invoicer\n", []),
        ("FROM python:3.12-slim\nCOPY . .\n", "*\n!.env\n", [2]),
        ("FROM python:3.12-slim\nCOPY . .\n", ".git\n", [2]),
        ("FROM python:3.12-slim\nADD .env /srv/\n", "", [2]),
        ("FROM python:3.12-slim\nCOPY .* /srv/\n", "", [2]),
        ("FROM python:3.12-slim\nCOPY invoicer/ /srv/invoicer/\n", "", []),
    ],
)
def test_env_file_copies(dockerfile, dockerignore, leaks):
    assert docker_task.env_file_copies(steps(dockerfile), dockerignore) == leaks


BUILDER = """\
FROM python:3.12-slim AS build
WORKDIR /app
COPY . .
RUN pip install --prefix=/install -r requirements.txt
FROM python:3.12-slim
"""


@pytest.mark.parametrize(
    ("final", "leaks"),
    [
        ("COPY --from=build /install /usr/local\nCOPY invoicer/ /srv/invoicer/\n", []),
        ("COPY --from=build /app/invoicer /srv/invoicer\n", []),
        ("COPY --from=build /app /srv\n", [3]),
        ("COPY --from=build /app/.env /srv/.env\n", [3]),
        ("COPY --from=0 / /\n", [3]),
        ("COPY --from=BUILD /app/ /srv/\n", [3]),
    ],
)
def test_env_file_through_stages(final, leaks):
    assert docker_task.env_file_copies(steps(BUILDER + final), "") == leaks


def test_env_file_inherited_from_base_stage():
    dockerfile = BUILDER.replace("FROM python:3.12-slim\n", "FROM build AS final\n")
    assert docker_task.env_file_copies(steps(dockerfile), "") == [3]
    chained = BUILDER + "COPY --from=build /app /a\nFROM python:3.12-slim AS last\n"
    chained += "COPY --from=1 /a/.env /b/\n"
    assert docker_task.env_file_copies(steps(chained), "") == [3]


class Recorder:
    def __init__(self):
        self.results = {}

    def check(self, name, passed, detail=""):
        self.results[name] = bool(passed)
        return passed


GOOD = """\
FROM python:3.12-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY invoicer/ ./invoicer/
USER 10001
EXPOSE 8080/tcp
CMD ["python", "-m", "invoicer"]
"""


def test_check_solution_accepts_a_good_dockerfile():
    recorder = Recorder()
    docker_task.check_solution(recorder, steps(GOOD))
    assert all(recorder.results.values()), recorder.results


@pytest.mark.parametrize(
    ("change", "failing"),
    [
        (("FROM python:3.12-slim", "FROM python:3.11-slim"), "FROM python:3.12-slim"),
        (("USER 10001", "USER root"), "runs as a non-root user"),
        (("USER 10001\n", ""), "runs as a non-root user"),
        (("EXPOSE 8080/tcp", "EXPOSE 9000"), "exposes 8080"),
        (('CMD ["python", "-m", "invoicer"]', "CMD python app.py"), "starts python -m invoicer"),
        (("COPY invoicer/ ./invoicer/\n", ""), "copies the application"),
    ],
)
def test_check_solution_rejects(change, failing):
    recorder = Recorder()
    docker_task.check_solution(recorder, steps(GOOD.replace(*change)))
    assert recorder.results[failing] is False
    assert sum(not ok for ok in recorder.results.values()) == 1


def test_base_image_variants():
    for image in (
        "python:3.12-slim",
        "python:3.12.8-slim-bookworm",
        "docker.io/library/python:3.12-slim",
    ):
        assert docker_task.BASE_IMAGE.match(image), image
    assert not docker_task.BASE_IMAGE.match("python:3.12")


@pytest.fixture(scope="module")
def analyse():
    yaml = pytest.importorskip("yaml")
    ci = load_verifier("ci-deploy-workflow")

    def run(text):
        return ci.analyse(yaml.safe_load(textwrap.dedent(text)))

    return run


def test_workflow_with_two_jobs_and_needs(analyse):
    failures, notes = analyse(
        """\
        on:
          push:
            branches: [main]
        jobs:
          test:
            runs-on: ubuntu-latest
            steps:
              - run: make test
          deploy:
            needs: test
            runs-on: ubuntu-latest
            env:
              DEPLOY_URL: https://deploy.example
            steps:
              - run: make deploy
                env:
                  DEPLOY_TOKEN: ${{ secrets.DEPLOY_TOKEN }}
        """
    )
    assert failures == []
    assert notes == ["DEPLOY_TOKEN comes from a CI secret"]


def test_workflow_branch_condition_instead_of_filter(analyse):
    failures, _ = analyse(
        """\
        on: push
        jobs:
          ship:
            if: github.ref == 'refs/heads/main'
            runs-on: ubuntu-latest
            steps:
              - run: make test
              - run: DEPLOY_URL=$URL DEPLOY_TOKEN=${{ secrets.T }} ./scripts/deploy.sh
        """
    )
    assert failures == []


def test_workflow_problems_are_each_reported(analyse):
    failures, _ = analyse(
        """\
        on:
          push:
            branches: [develop]
        jobs:
          ship:
            runs-on: ubuntu-latest
            steps:
              - run: make deploy
              - run: make test
        """
    )
    text = "; ".join(failures)
    assert "not main" in text
    assert "the tests do not run before the deploy step" in text
    assert "DEPLOY_URL is not set" in text
    assert "DEPLOY_TOKEN is not set" in text


def test_workflow_needs_a_deploy_step(analyse):
    failures, _ = analyse("on: [push]\njobs:\n  a:\n    steps:\n      - run: make test\n")
    assert failures == ["no step runs `make deploy` or scripts/deploy.sh"]
