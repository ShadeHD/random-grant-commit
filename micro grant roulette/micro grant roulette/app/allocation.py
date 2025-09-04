from __future__ import annotations

import json
import random
from dataclasses import dataclass
from typing import Dict, List, Tuple

from .models import Proposal, Draw, DrawResult
from . import db


@dataclass
class AllocationConstraints:
    num_awards: int
    category_quotas: Dict[str, int]
    regional_cap: int
    applicant_cap: int

    @classmethod
    def from_dict(cls, data: Dict) -> "AllocationConstraints":
        return cls(
            num_awards=int(data.get("num_awards", 5)),
            category_quotas=dict(data.get("category_quotas", {})),
            regional_cap=int(data.get("regional_cap", 9999)),
            applicant_cap=int(data.get("applicant_cap", 1)),
        )


def _weighted_sample_without_replacement(rng: random.Random, proposals: List[Proposal], k: int) -> List[Proposal]:
    selected: List[Proposal] = []
    pool = proposals[:]
    for _ in range(min(k, len(pool))):
        total_weight = sum(max(0.01, p.score) for p in pool)
        if total_weight <= 0:
            rng.shuffle(pool)
            selected.append(pool.pop(0))
            continue
        r = rng.uniform(0, total_weight)
        upto = 0.0
        chosen_index = 0
        for i, p in enumerate(pool):
            w = max(0.01, p.score)
            if upto + w >= r:
                chosen_index = i
                break
            upto += w
        selected.append(pool.pop(chosen_index))
    return selected


def run_draw(seed: str, constraints_dict: Dict) -> Tuple[Draw, List[Proposal]]:
    constraints = AllocationConstraints.from_dict(constraints_dict)
    rng = random.Random(seed)

    proposals: List[Proposal] = Proposal.query.filter_by(status="submitted").order_by(Proposal.created_at.asc()).all()

    winners: List[Proposal] = []
    category_counts: Dict[str, int] = {}
    regional_counts: Dict[str, int] = {}
    applicant_counts: Dict[str, int] = {}

    def respects_constraints(p: Proposal) -> bool:
        if applicant_counts.get(p.applicant, 0) >= constraints.applicant_cap:
            return False
        if regional_counts.get(p.region, 0) >= constraints.regional_cap:
            return False
        quota = constraints.category_quotas.get(p.category)
        if quota is not None and category_counts.get(p.category, 0) >= quota:
            return False
        return True

    # 1) Satisfy category quotas first
    for category, quota in constraints.category_quotas.items():
        if quota <= 0:
            continue
        pool_c = [p for p in proposals if p.category == category]
        ordered = _weighted_sample_without_replacement(rng, pool_c, quota * 3)
        for p in ordered:
            if len(winners) >= constraints.num_awards:
                break
            if p in winners:
                continue
            if respects_constraints(p):
                winners.append(p)
                category_counts[p.category] = category_counts.get(p.category, 0) + 1
                regional_counts[p.region] = regional_counts.get(p.region, 0) + 1
                applicant_counts[p.applicant] = applicant_counts.get(p.applicant, 0) + 1
            if category_counts.get(category, 0) >= quota:
                break

    # 2) Fill remaining slots
    remaining_slots = max(0, constraints.num_awards - len(winners))
    if remaining_slots > 0:
        remaining_pool = [p for p in proposals if p not in winners]
        ordered = _weighted_sample_without_replacement(rng, remaining_pool, remaining_slots * 5)
        for p in ordered:
            if len(winners) >= constraints.num_awards:
                break
            if respects_constraints(p):
                winners.append(p)
                category_counts[p.category] = category_counts.get(p.category, 0) + 1
                regional_counts[p.region] = regional_counts.get(p.region, 0) + 1
                applicant_counts[p.applicant] = applicant_counts.get(p.applicant, 0) + 1

    # Persist draw and results with full audit
    draw = Draw(seed=seed, constraints_json=json.dumps(constraints_dict, sort_keys=True))
    db.session.add(draw)
    db.session.flush()

    winner_ids = {p.id for p in winners}
    for p in proposals:
        if p.id in winner_ids:
            db.session.add(DrawResult(draw_id=draw.id, proposal_id=p.id, allocated=True, reason="selected"))
        else:
            reason = "not_selected"
            # quick diagnostic for transparency
            if applicant_counts.get(p.applicant, 0) > constraints.applicant_cap:
                reason = "cap_applicant"
            elif regional_counts.get(p.region, 0) > constraints.regional_cap:
                reason = "cap_region"
            elif constraints.category_quotas.get(p.category) is not None and category_counts.get(p.category, 0) > constraints.category_quotas[p.category]:
                reason = "quota_full"
            db.session.add(DrawResult(draw_id=draw.id, proposal_id=p.id, allocated=False, reason=reason))

    db.session.commit()
    return draw, winners
