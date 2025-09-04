from __future__ import annotations

from datetime import datetime

from . import db


class Proposal(db.Model):
    __tablename__ = "proposals"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    applicant = db.Column(db.String(120), nullable=False)
    category = db.Column(db.String(80), nullable=False)
    region = db.Column(db.String(80), nullable=False)
    score = db.Column(db.Float, nullable=False, default=0.0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    status = db.Column(db.String(40), default="submitted", nullable=False)

    def __repr__(self) -> str:
        return f"<Proposal {self.id} {self.title!r}>"


class Draw(db.Model):
    __tablename__ = "draws"

    id = db.Column(db.Integer, primary_key=True)
    seed = db.Column(db.String(64), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    constraints_json = db.Column(db.Text, nullable=False)

    results = db.relationship("DrawResult", backref="draw", lazy=True, cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Draw {self.id} seed={self.seed}>"


class DrawResult(db.Model):
    __tablename__ = "draw_results"

    id = db.Column(db.Integer, primary_key=True)
    draw_id = db.Column(db.Integer, db.ForeignKey("draws.id"), nullable=False)
    proposal_id = db.Column(db.Integer, db.ForeignKey("proposals.id"), nullable=False)
    allocated = db.Column(db.Boolean, default=False, nullable=False)
    reason = db.Column(db.String(255), default="", nullable=False)

    proposal = db.relationship("Proposal", lazy=True)

    def __repr__(self) -> str:
        return f"<DrawResult draw={self.draw_id} proposal={self.proposal_id} allocated={self.allocated}>"
