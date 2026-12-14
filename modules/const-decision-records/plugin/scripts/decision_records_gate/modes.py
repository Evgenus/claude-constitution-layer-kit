"""The two modes. Each wires the shared pipeline to this module's checks and returns an exit
code; the checks themselves live in ``checks``."""

from __future__ import annotations

from pathlib import Path
from typing import TextIO

from constitution_layer_kit import pipeline
from constitution_layer_kit.errors import ConfigurationFailure
from constitution_layer_kit.index import Index, build_index
from constitution_layer_kit.messages import governed_by
from constitution_layer_kit.model import Finding, PendingDocument
from constitution_layer_kit.output import Output
from constitution_layer_kit.pipeline import Skip
from constitution_layer_kit.territory import Matcher

from . import dials as record_dials
from . import messages
from .checks import examine
from .model import RecordDials


def hook_mode(output: Output, stdin: TextIO) -> int:
    target = pipeline.locate_write(output, stdin)
    if isinstance(target, Skip):
        return pipeline.skip(output, target.reason)
    root_policy = target.dials.root_policy
    if root_policy is None:
        return pipeline.no_root_policy(output)
    own = record_dials.parse(target.dials.own)
    if not own.record_policies:
        return pipeline.skip(output, messages.g1_skip_no_record_policies())
    rel = target.rel
    with Matcher() as matcher:
        pending = PendingDocument(rel, target.text)
        index = build_index(target.root, target.dials, root_policy, matcher, pending)
        _refuse_root_as_record_policy(index, own)
        examination = examine(index, own.record_policies, rel, target.text)
    notes = _notes(index, own)
    if examination.outside:
        return pipeline.skip(
            output, messages.g1_skip_not_a_record(rel, own.record_policies), notes, target.event_name
        )
    if examination.findings:
        return pipeline.report_hook(output, examination.findings, notes, rel, target.dials.severity)
    return pipeline.green_hook(output, governed_by(examination.policy or ""), notes, target.event_name)


def scan_mode(output: Output, start: Path) -> int:
    target = pipeline.locate_scan(output, start)
    if isinstance(target, Skip):
        return pipeline.skip(output, target.reason)
    root_policy = target.dials.root_policy
    if root_policy is None:
        return pipeline.no_root_policy(output)
    own = record_dials.parse(target.dials.own)
    if not own.record_policies:
        return pipeline.skip(output, messages.g1_skip_no_record_policies())
    findings: list[Finding] = []
    examined = 0
    with Matcher() as matcher:
        index = build_index(target.root, target.dials, root_policy, matcher)
        _refuse_root_as_record_policy(index, own)
        for rel, text in index.documents():
            examination = examine(index, own.record_policies, rel, text)
            if examination.outside:
                continue
            examined += 1
            findings.extend(examination.findings)
    known = sum(1 for policy in own.record_policies if policy in index.policies)
    tail = messages.f9_scan_tail(examined, len(index.paths), known)
    return pipeline.report_scan(output, findings, [*_notes(index, own), *_dead_territories(index, own)], tail)


def _refuse_root_as_record_policy(index: Index, own: RecordDials) -> None:
    if index.root_id in own.record_policies:
        raise ConfigurationFailure(messages.c5_record_policy_is_root(index.root_id))


def _dead_territories(index: Index, own: RecordDials) -> list[str]:
    """The scan's notes alone, one per record policy with a territory that matches none of the files read.
    They stay out of ``_notes``: the hook prints that list too, and a note there reaches the model on
    every write."""
    named = [index.policies[policy] for policy in own.record_policies if policy in index.policies]
    return [
        messages.n4_note_dead_territory(policy.id, policy.path, policy.territory)
        for policy in named
        if policy.territory and not policy.claims
    ]


def _notes(index: Index, own: RecordDials) -> list[str]:
    """The index's notes, then one per record policy the dial names that is no policy, then one
    per record policy that exists and whose namespace declares no territory: either governs no
    document, and a gate that examines nothing says why."""
    dangling = [policy for policy in own.record_policies if policy not in index.policies]
    claiming_nothing = [
        index.policies[policy]
        for policy in own.record_policies
        if policy in index.policies and not index.policies[policy].territory
    ]
    return [
        *index.notes,
        *(messages.n2_note_dangling_record_policy(policy) for policy in dangling),
        *(messages.n3_note_record_policy_claims_nothing(p.id, p.path) for p in claiming_nothing),
    ]
