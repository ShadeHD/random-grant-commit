from __future__ import annotations

import hashlib
import os
from typing import Any, Dict

from flask import Blueprint, Flask, jsonify, redirect, render_template, request, url_for

from . import db
from .allocation import run_draw
from .models import Draw, DrawResult, Proposal


bp = Blueprint("main", __name__)


def register_routes(app: Flask) -> None:
    app.register_blueprint(bp)


@bp.route("/")
def index():
    total = Proposal.query.count()
    awarded = db.session.query(DrawResult).filter_by(allocated=True).count()
    return render_template("index.html", total=total, awarded=awarded)


@bp.route("/proposals", methods=["GET", "POST"])
def proposals():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        applicant = request.form.get("applicant", "").strip()
        category = request.form.get("category", "").strip() or "general"
        region = request.form.get("region", "").strip() or "global"
        try:
            score = float(request.form.get("score", "0"))
        except ValueError:
            score = 0.0
        if title and applicant:
            p = Proposal(title=title, applicant=applicant, category=category, region=region, score=score)
            db.session.add(p)
            db.session.commit()
        return redirect(url_for("main.proposals"))

    items = Proposal.query.order_by(Proposal.created_at.desc()).all()
    return render_template("proposals.html", items=items)


@bp.route("/draw", methods=["GET", "POST"])
def draw():
    if request.method == "POST":
        num_awards = int(request.form.get("num_awards", 5))
        regional_cap = int(request.form.get("regional_cap", 9999))
        applicant_cap = int(request.form.get("applicant_cap", 1))
        category_quotas: Dict[str, int] = {}
        for key, value in request.form.items():
            if key.startswith("quota_"):
                cat = key[len("quota_"):]
                if value:
                    try:
                        category_quotas[cat] = int(value)
                    except ValueError:
                        pass
        # deterministic seed using form + env salt
        salt = os.getenv("SEED_SALT", "local-demo")
        seed_input = f"{num_awards}|{regional_cap}|{applicant_cap}|{sorted(category_quotas.items())}|{salt}"
        seed = hashlib.sha256(seed_input.encode()).hexdigest()[:16]

        draw_obj, winners = run_draw(seed, {
            "num_awards": num_awards,
            "regional_cap": regional_cap,
            "applicant_cap": applicant_cap,
            "category_quotas": category_quotas,
        })
        return redirect(url_for("main.results", draw_id=draw_obj.id))

    categories = [row[0] for row in db.session.query(Proposal.category).distinct().all()]
    return render_template("draw.html", categories=categories)


@bp.route("/results/<int:draw_id>")
def results(draw_id: int):
    draw_obj = Draw.query.get_or_404(draw_id)
    results = DrawResult.query.filter_by(draw_id=draw_id).all()
    winners = [r for r in results if r.allocated]
    losers = [r for r in results if not r.allocated]
    return render_template("results.html", draw=draw_obj, winners=winners, losers=losers)


@bp.route("/audit/<int:draw_id>")
def audit(draw_id: int):
    draw_obj = Draw.query.get_or_404(draw_id)
    results = DrawResult.query.filter_by(draw_id=draw_id).all()
    data: Dict[str, Any] = {
        "id": draw_obj.id,
        "seed": draw_obj.seed,
        "constraints": draw_obj.constraints_json,
        "results": [
            {
                "proposal_id": r.proposal_id,
                "allocated": r.allocated,
                "reason": r.reason,
            }
            for r in results
        ],
    }
    return jsonify(data)
