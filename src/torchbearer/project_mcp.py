"""Project-scoped stdio tools for the trusted coordinator in a local harness."""

import argparse
from pathlib import Path

from .audit import scorecard
from .project import Project
from .project_library import bundle, private_dir, search
from .store import Store


def create_server(root: Path):
    from mcp.server.fastmcp import FastMCP

    root = root.resolve(strict=True)
    if not (root / 'TORCHBEARER.md').is_file():
        raise ValueError('Initialize the target project with torchbearer init')
    server = FastMCP('Torchbearer Project')
    state = root / '.torchbearer/project.sqlite'
    private_dir(root, 'inbox')

    def call(operation, *args):
        for suffix in ('', '-wal', '-shm', '-journal'):
            if Path(str(state) + suffix).is_symlink() or state.parent.is_symlink():
                raise ValueError('Refusing linked project state')
        store = Store(state)
        try:
            project = Project(store)
            with store.transaction():
                return operation(project, *args)
        finally:
            store.close()

    @server.tool()
    def project_status(line: str | None = None) -> dict:
        """Resume from persisted lines, ready jobs, running/held receipts, feedback and dependency changes."""
        return call(Project.status, line)

    @server.tool()
    def start_line(line: str, question: str, constraints: str, parent: str | None = None) -> dict:
        """Start or branch a scientific question with explicit resource limits; return related project memory."""
        def start(project):
            return {'line': project.start(line, question, constraints, parent), 'related': search(project, question, 8)}
        return call(start)

    @server.tool()
    def decide_line(line: str, state: str, decision: str, constraints: str | None = None) -> dict:
        """Record why to continue (active), pause (paused), retire (retired) or finish (completed); update human guidance."""
        return call(Project.decide, line, state, decision, constraints)

    @server.tool()
    def queue_work(line: str, job: str, kind: str, goal: str, worker: dict,
                   materials: list[str] | None = None, after: list[str] | None = None) -> dict:
        """Queue research, literature, compute, audit or manuscript. Worker: id, provider, model, parameter_id.
        Grant materials (artifact IDs) and after (prerequisite jobs whose results are shared) explicitly."""
        return call(Project.queue, line, job, kind, goal, worker, materials or [], after or [])

    @server.tool()
    def take_work(job: str, context: str) -> dict:
        """Reserve one ready job for a specific host context before dispatch. Forward only packet to that worker."""
        return call(Project.take, job, context)

    @server.tool()
    def report_work(job: str, attempt: int, context: str, receipt: str, status: str,
                    result: dict | None = None, resolves: list[int] | None = None) -> dict:
        """Record running, held (unknown), failed (terminal), not_executed (confirmed) or completed. Result fields: TORCHBEARER.md.
        A completed derivation freezes its account before unlocking comparison in the same context."""
        return call(Project.receive, job, attempt, context, receipt, status, result, resolves or [])

    @server.tool()
    def withdraw_work(job: str, reason: str) -> dict:
        """Withdraw a pending or terminally failed job. Do not cancel uncertain work."""
        return call(Project.cancel, job, reason)

    @server.tool()
    def record_finding(source: str, claim_id: str, revision: int, statement: str, assumptions: list[str],
                       topics: list[str], premises: list[dict] | None = None, evidence: list[str] | None = None,
                       outcome: str = 'unresolved', failure_reason: str | None = None,
                       verifier: dict | None = None, brief: str | None = None) -> dict:
        """Append a finding from completed research with pinned premises [{id,revision}] and evidence artifact IDs.
        Supply a distinct verifier (id/provider/model/parameter_id) and clean brief for a two-stage check."""
        return call(Project.finding, source, claim_id, revision, statement, assumptions, topics, premises or [],
                    evidence or [], outcome, failure_reason, verifier, brief)

    @server.tool()
    def find_memory(query: str, limit: int = 10) -> list[dict]:
        """Find latest claims, failures, literature cards, computations and research across this project."""
        return call(search, query, limit)

    @server.tool()
    def read_artifact(artifact: str) -> dict:
        """Read one project artifact, including a job:result or claim:ID:revision, for coordinator use."""
        return call(lambda project: project.store.get_artifact(artifact))

    @server.tool()
    def direction_scorecard(trace: dict) -> dict:
        """Assess a version-2 direction trace for optional audit. Supply the trace and scorecard to the auditor."""
        return scorecard(trace)

    @server.tool()
    def package_line(line: str, manuscript: str | None = None, files: list[str] | None = None) -> dict:
        """Write a private research ZIP, optionally with a manuscript job and filenames from .torchbearer/inbox/LINE/."""
        return call(bundle, root, line, manuscript, files or [])

    return server


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    args = parser.parse_args()
    create_server(args.root).run(transport='stdio')


if __name__ == '__main__':
    main()
