from pathlib import Path


def test_explain_job_requires_an_associated_pull_request():
    workflow = (
        Path(__file__).resolve().parents[2]
        / ".github/workflows/explain-failed-tests.yml"
    ).read_text()
    condition = workflow.split("    if: >-\n", 1)[1].split(
        "    runs-on:", 1
    )[0]

    assert {part.strip() for part in condition.split("&&")} == {
        "github.event.workflow_run.conclusion == 'failure'",
        "github.event.workflow_run.head_repository.full_name == github.repository",
        "fromJSON(toJSON(github.event.workflow_run.pull_requests))[0].number",
    }
    assert """PR=$(jq -r '.workflow_run.pull_requests[0].number' "$GITHUB_EVENT_PATH")""" in workflow
    assert 'gh pr comment "$PR" --body-file explanation.md' in workflow
