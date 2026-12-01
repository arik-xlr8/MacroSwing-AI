"""QA HELPER, SYNTHETIC STUB. Not research data and not part of the project.

Runs the project's real ``macroswing.mcp_server.server.serve`` over real MCP stdio.
The only substitution is ``ResearchTools.__init__``: it would otherwise read the
gitignored research artifacts (reports/mr03, context04, backtest05), and those don't
exist in a fresh clone. The stub sets an EMPTY design containing only the ticker
"ASELS" with a fake snapshot id. Every other code path (ToolArgs validation,
``ResearchTools.call`` dispatch, the evidence ledger, the server's error handling) is
the real project code.
"""

import sys

from macroswing.mcp_server import catalog, server


class StubResearchTools(catalog.ResearchTools):
    def __init__(self, root):  # noqa: D107 - QA stub
        self.root = root.resolve()
        self.mr = self.root / "QA_STUB_NO_ARTIFACTS"
        self.design = {"inputs": {"ASELS": {"snapshot_id": "QA_SYNTHETIC_STUB"}}}
        self.ledger = {}
        self.allowed_hashes = {}


if __name__ == "__main__":
    server.ResearchTools = StubResearchTools
    sys.argv = [sys.argv[0], *sys.argv[1:]]
    server.main()
