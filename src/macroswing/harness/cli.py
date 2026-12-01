"""Portable application CLI; no UI or broker operations."""

import argparse
import asyncio
import json
from pathlib import Path

from macroswing.harness.application import ROOT, ResearchApplication


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, default=ROOT)
    sub = p.add_subparsers(dest="command", required=True)
    q = sub.add_parser("analyze")
    q.add_argument("question")
    q.add_argument("--ticker")
    q.add_argument("--start")
    q.add_argument("--end")
    q.add_argument("--horizon", type=int)
    sub.add_parser("history")
    sub.add_parser("provider")
    replay = sub.add_parser("replay")
    replay.add_argument("analysis_id")
    review = sub.add_parser("review")
    review.add_argument("analysis_id")
    review.add_argument("status", choices=["ACCEPT", "MODIFY", "REJECT", "PENDING_REVIEW"])
    review.add_argument("--reviewer", required=True)
    review.add_argument("--reason", required=True)
    review.add_argument("--action")
    args = p.parse_args()
    app = ResearchApplication(args.root)
    if args.command == "analyze":
        if bool(args.start) != bool(args.end):
            p.error("both --start and --end required")
        value = asyncio.run(
            app.analyze_query(
                args.question,
                args.ticker,
                (args.start, args.end) if args.start else None,
                args.horizon,
            )
        )
    elif args.command == "history":
        value = app.history()
    elif args.command == "replay":
        value = app.replay(args.analysis_id)
    elif args.command == "provider":
        value = app.provider_status()
    else:
        value = app.review(args.analysis_id, args.status, args.reviewer, args.reason, args.action)
    print(json.dumps(value, ensure_ascii=True, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
