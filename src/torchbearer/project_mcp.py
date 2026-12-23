"""Project-scoped stdio tools for the trusted coordinator in a local harness."""

import argparse
from pathlib import Path

from .audit import scorecard
from .library import Library
from .literature import crossref, arxiv_pdf, save_pdf
from .materials import decide as decide_material
from .project import Project
from .project_files import handoff, private_dir, response_result, restore_file, retain_file
from .project_library import bundle, contribution_card, search, topics as list_topics, trace
from .store import Store


def create_server(root: Path):
    from mcp.server.fastmcp import FastMCP

    root = root.resolve(strict=True)
    if not (root / 'TORCHBEARER.md').is_file():
        raise ValueError('Initialize the target project with torchbearer init')
    server = FastMCP('Torchbearer Project')
    state = root / '.torchbearer/project.sqlite'
    private_dir(root, 'inbox')
    library = Library(root / '.torchbearer/library.json')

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
    def project_status(line: str | None = None, compact: bool = False) -> dict:
        """Resume from persisted lines, ready jobs, running/held receipts, feedback and dependency changes."""
        return call(Project.status, line, compact)

    @server.tool()
    def line_history(line: str, before: int | None = None, limit: int = 25) -> dict:
        """Read decisions and receipts newest first. Page backward with next_before; do not replay unknown work."""
        return call(Project.history, line, before, limit)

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
                   materials: list[str] | None = None, after: list[str] | None = None,
                   fulfills: str | None = None, feedback: list[int] | None = None,
                   starting_conditions: dict | None = None, initial_files: list[str] | None = None) -> dict:
        """Queue research, literature, compute, audit or manuscript. Worker: id, provider, model, parameter_id.
        Grant materials and after (prerequisite jobs whose results are shared) explicitly. Manuscripts need claim:ID:REVISION materials.
        For research to be verified, pin starting_conditions {problem, definitions, assumptions: [str]} and approved
        initial_files before dispatch. These are the only inputs replayed to a blind verifier.
        Set fulfills to an open request ID. Use feedback sequence numbers to grant reports and changed premises to a researcher."""
        return call(Project.queue, line, job, kind, goal, worker, materials or [], after or [], fulfills, feedback or [],
                    starting_conditions, initial_files or [])

    @server.tool()
    def resolve_request(request: str, action: str, reason: str, supplier: str | None = None) -> dict:
        """Reuse a completed supplier job (reuse), record missing access (awaiting_user) or retire an open request (withdrawn)."""
        return call(decide_material, request, action, reason, supplier)

    @server.tool()
    def take_work(job: str, context: str) -> dict:
        """Reserve one ready job for a specific host context before dispatch. Forward only packet to that worker."""
        return call(Project.take, job, context)

    @server.tool()
    def retain_evidence(line: str, file_id: str, filename: str, provenance: str) -> dict:
        """Retain an approved file from .torchbearer/inbox/LINE/ as file:ID. Use a new ID per version."""
        return call(retain_file, root, line, file_id, filename, provenance)

    @server.tool()
    def restore_evidence(artifact: str) -> dict:
        """Write one file:ID to a new private directory in this coordinator project for local reading."""
        return call(restore_file, root, artifact)

    @server.tool()
    def export_assignment(job: str, attempt: int, context: str) -> dict:
        """Make a scoped ZIP for an existing running reservation, including only its explicitly granted files."""
        return call(handoff, root, job, context, attempt)

    @server.tool()
    def report_work(job: str, attempt: int, context: str, receipt: str, status: str,
                    result: dict | None = None, resolves: list[int] | None = None,
                    files: list[str] | None = None, response_file: str | None = None) -> dict:
        """Record running, held (unknown), failed (terminal), not_executed (confirmed) or completed. Result fields: TORCHBEARER.md.
        Supply result OR the assignment response_file in the line inbox. Files are retained output IDs.
        A completed derivation freezes its account before unlocking comparison in the same context."""
        def receive(project):
            if response_file is not None and (result is not None or status != 'completed'):
                raise ValueError('Use response_file only instead of a completed result')
            body = response_result(project, root, job, attempt, response_file) if response_file is not None else result
            return project.receive(job, attempt, context, receipt, status, body, resolves or [], files or [])
        return call(receive)

    @server.tool()
    def withdraw_work(job: str, reason: str) -> dict:
        """Withdraw a pending or terminally failed job. Do not cancel uncertain work."""
        return call(Project.cancel, job, reason)

    @server.tool()
    def record_finding(source: str, claim_id: str, revision: int, statement: str, assumptions: list[str],
                       topics: list[str], domain_of_validity: str, premises: list[dict] | None = None,
                       evidence: list[str] | None = None,
                       outcome: str = 'unresolved', failure_reason: str | None = None,
                       verifier: dict | None = None, background: list[str] | None = None) -> dict:
        """Append a finding from completed research with pinned premises [{id,revision}] and evidence artifact IDs.
        Classify received claim artifacts as premises or background (non-supporting context only).
        Supply a distinct verifier (id/provider/model/parameter_id) for mature claims. The blind stage reuses the
        source job's starting conditions and initial files. Other evidence follows only after freeze."""
        return call(Project.finding, source, claim_id, revision, statement, assumptions, topics, premises or [],
                    evidence or [], outcome, failure_reason, verifier, domain_of_validity, background or [])

    @server.tool()
    def find_memory(query: str, limit: int = 10, topics: list[str] | None = None) -> list[dict]:
        """Find project records. Supply topics for claims common to all listed topics; an empty query removes text filtering."""
        return call(search, query, limit, topics or [])

    @server.tool()
    def search_shared(query: str, limit: int = 10) -> list[dict]:
        """Search live approved records in the host's optional cross-project library."""
        return library.search(query, limit) if library.config.exists() else []

    @server.tool()
    def read_shared(record_id: str) -> dict:
        """Read an exact shared record. Reestablish external claims locally before using them as premises."""
        record = library.read(record_id)
        def retain(project):
            aid = 'shared:' + record_id
            project.store.put_artifact(aid, record, visibility='restricted', origin='shared-library')
            project.store.event('library.read', artifact=aid, source_id=record['source_id'], revision=record['revision'])
            return {'artifact': aid, 'record': record}
        return call(retain)

    if (root / '.torchbearer/enable-public-literature').is_file():
        @server.tool()
        def search_literature(query: str, limit: int = 5) -> list[dict]:
            """Send only public bibliographic terms to Crossref. Returns metadata, not a full-text reading."""
            rows = crossref(query, limit)
            def log(project):
                project.store.event('literature.discovery', records=[(r['source_id'], r['revision']) for r in rows])
                return rows
            return call(log)

        @server.tool()
        def acquire_preprint(line: str, file_id: str, version: str) -> dict:
            """Retrieve and retain an authorized versioned arXiv PDF. Assign the file to a literature worker."""
            def authorize(project):
                project.line(line, active=True)
                if project.paused():
                    raise ValueError('Project is paused')
            call(authorize)
            return call(save_pdf, root, line, file_id, version, arxiv_pdf(version))

    @server.tool()
    def read_contribution_card(source_id: str, include_shared: bool = False) -> dict:
        """Collect one paper's versioned readings across project lines and the claim revisions citing each."""
        return call(contribution_card, source_id, library, include_shared)

    @server.tool()
    def browse_topics(query: str = '', limit: int = 50, offset: int = 0) -> dict:
        """Browse shared topics by name, with counts of current claims and originating lines."""
        return call(list_topics, query, limit, offset)

    @server.tool()
    def trace_claim(claim_id: str, revision: int | None = None, view: str = 'evidence',
                    depth: int = 4, limit: int = 50) -> dict:
        """Trace evidence and verification, or use view=impact with a revision to find downstream dependencies."""
        return call(trace, claim_id, revision, view, depth, limit)

    @server.tool()
    def read_artifact(artifact: str) -> dict:
        """Read one project artifact, including a job:result or claim:ID:revision, for coordinator use."""
        def read(project):
            item = project.store.get_artifact(artifact)
            if artifact == str(item['origin']) + ':result':
                item['files'] = [r[0] for r in project.db.execute(
                    'SELECT artifact FROM work_files WHERE job=?', (item['origin'],))]
            return item
        return call(read)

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
