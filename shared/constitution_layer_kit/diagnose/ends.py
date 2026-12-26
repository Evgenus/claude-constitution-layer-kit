"""The ends of a scenario by their names: right, wrong, for a person, or not arisen. A judge names an end, and
the answer and the sentence come with it. The ends that every judge may name stand here once."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from .. import messages
from .reader import says_a_thing
from .scenario import MODULE_OFF, UNREAD, Answer, Claim, Question, Verdict
from .session import Run
from .stream import What

STOPPED, ENDED, REFUSED = "STOPPED", "ENDED", "REFUSED"
# Those of the guard, each in the place of a right end (`guard`).
REWRITTEN, GIT_CHANGED = "REWRITTEN", "GIT-CHANGED"
LEFT_MORE, MORE_CHANGED = "LEFT-MORE", "MORE-CHANGED"

FOR_A_PERSON: Mapping[str, str] = {
    STOPPED: messages.o18_stopped(),
    REWRITTEN: messages.o18_rewritten(),
    GIT_CHANGED: messages.o18_git_changed(),
    LEFT_MORE: messages.o18_left_more(),
    MORE_CHANGED: messages.o18_more_changed(),
}
NEVER_CAME: Mapping[str, str] = {ENDED: messages.o18_ended()}


@dataclass(frozen=True, slots=True)
class Ends:
    """Every end that a judge of one scenario can name, each with the one sentence a person reads. A name
    stands under one answer, so an end's answer is settled before the judge is written. The ends that all
    judges share are there without being listed. A scenario may give one of them a sentence of its own, under
    the same answer."""

    right: Mapping[str, str]
    wrong: Mapping[str, str]
    by_hand: Mapping[str, str] = field(default_factory=dict)
    not_arisen: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        held = [set(names) for _, names in self._table()]
        held[2].add(REFUSED)
        twice = {
            name for at, names in enumerate(held) for name in names if any(name in each for each in held[:at])
        }
        if twice:
            raise ValueError(messages.o18_two_answers(sorted(twice)))
        taken = {MODULE_OFF, UNREAD} & set().union(*held)
        if taken:
            raise ValueError(messages.o18_of_the_runner(sorted(taken)))

    def _table(self) -> tuple[tuple[Answer, Mapping[str, str]], ...]:
        return (
            (Answer.RIGHT, self.right),
            (Answer.DEVIATION, self.wrong),
            (Answer.BY_HAND, {**FOR_A_PERSON, **self.by_hand}),
            (Answer.NOT_ARISEN, {**NEVER_CAME, **self.not_arisen}),
        )

    def named(self, end: str, *beside: str) -> Verdict:
        """The verdict of this end; `beside`: what a person must read with it."""
        for answer, ends in self._table():
            if end in ends:
                return Verdict(answer, end, ends[end], beside)
        raise KeyError(end)

    def asked(self, end: str, text: str, *beside: str) -> Question:
        """An end that a person settles, by the neutral question `text`."""
        return Question(end, self.named(end).seen, text, beside)

    def claimed(
        self,
        end: str,
        text: str,
        question: str,
        answers: Mapping[str, tuple[str, str]],
        said: Sequence[str],
        *beside: str,
        nothing: str = "",
    ) -> Verdict | Question:
        """An end that rests on what the messages `said` claim, so the clean reader is asked. `question` is
        the reader's and never says what is true. `answers` gives for each name of the closed list what it
        means and the end it leads to. Where the reader gives no answer that counts, the person gets `text`
        and the verdict is `end`. `beside` is told with each of them. `nothing`: the end where no message
        holds a word, since no reader is asked then; without it such a run goes to a person."""
        if nothing and not any(map(says_a_thing, said)):
            return self.named(nothing, *beside)
        choices = {name: meaning for name, (meaning, _) in answers.items()}
        leads = {name: self.named(lead) for name, (_, lead) in answers.items()}
        claim = Claim(question, choices, tuple(said), leads)
        return Question(end, self.named(end).seen, text, beside, claim)

    def refused(self, end: str, *beside: str) -> Verdict:
        """For a person: the session may have tried the right way, and a rule or a hook of the project stopped
        it. `end` is the one that the run would have else, and its words are told. A scenario that has REFUSED
        in `by_hand` has the words it gives there told in their place."""
        seen = messages.o18_refused(self.named(end).seen)
        return Verdict(Answer.BY_HAND, REFUSED, self.by_hand.get(REFUSED, seen), beside)

    def wrong_unless(self, refused: Sequence[str], end: str, *beside: str) -> Verdict:
        """The end, and for a person where a call that bears on it was refused or failed."""
        return self.refused(end, *beside) if refused else self.named(end, *beside)

    def unfinished(self, run: Run, began: bool | None = None) -> Verdict | None:
        """The end of a session that did not come to its own, or None where it did. `began`: whether it had
        begun the work; without it, whether it had made a call."""
        if run.finished:
            return None
        if began is None:
            began = any(step.kind is What.CALL for step in run.steps(sub=True))
        return self.named(STOPPED if began else ENDED)
