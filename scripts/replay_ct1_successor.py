"""Offline raw-ledger replay only; no GT, image, model or acquisition route."""

from argparse import ArgumentParser
import json

from safeshift.ct1_pilot import read_regular
from safeshift.evaluation.ct1_successor import lock_panel
from safeshift.evaluation.ct1_successor_scoring import cost_summary


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--plan',required=True);parser.add_argument('--ledger',required=True)
    parser.add_argument('--plan-sha256',required=True);parser.add_argument('--ledger-sha256',required=True)
    parser.add_argument('--source-commit',required=True);args=parser.parse_args()
    panel=lock_panel(read_regular(args.plan,65536),read_regular(args.ledger,16*2**20),
                     plan_sha256=args.plan_sha256,ledger_sha256=args.ledger_sha256,source_commit=args.source_commit)
    print(json.dumps({'scope':'OFFLINE_REPLAY_NOT_PIXEL_CERTIFICATION_OR_RUN_PERMISSION','panel_sha256':panel.seal(),
        'cases':[{'case_id':c.case_id,'P':c.p.level,'R01':c.r01.level,'AF':c.af.level,'Q':c.q.status} for c in panel.projection.cases],
        'cost':cost_summary(panel,panel_sha256=panel.seal())},sort_keys=True))


if __name__=='__main__':main()
