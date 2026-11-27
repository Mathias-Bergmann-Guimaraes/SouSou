"""Minimal client for Framadate polls such as nuudel.digitalcourage.de.

Framadate has no API; votes are a plain HTML form POST to the poll URL:
    name        participant name
    control     hash of the poll's slots (taken from the page)
    choices[i]  "2" yes, "1" if need be, "0" no, " " no answer
    save        "" for a new row, the numeric vote id when editing a row
    edited_vote the row's edit token (only when editing)
"""
from __future__ import annotations

import datetime as dt
import html
import re
from dataclasses import dataclass, field
from zoneinfo import ZoneInfo

import aiohttp
from bs4 import BeautifulSoup

YES, IF_NEED_BE, NO, BLANK = "2", "1", "0", " "

POLL_TZ = ZoneInfo("Europe/Berlin")
HEADERS = {"User-Agent": "Mozilla/5.0 (SouSou Discord bot)", "Accept-Language": "de-DE,de;q=0.9"}

MONTHS = {
    # German
    "januar": 1, "februar": 2, "märz": 3, "maerz": 3, "april": 4, "mai": 5, "juni": 6,
    "juli": 7, "august": 8, "september": 9, "oktober": 10, "november": 11, "dezember": 12,
    # English
    "january": 1, "february": 2, "march": 3, "may": 5, "june": 6, "july": 7,
    "october": 10, "december": 12,
}
# e.g. "Ja-Stimmen für Freitag  9 Oktober 2026 - 20:00" or "Freitag, den 9. Oktober 2026 - 20:00"
SLOT_RE = re.compile(r"(\d{1,2})\.?\s+([^\W\d_]+)\s+(\d{4})(?:\s*-\s*(\d{1,2}):(\d{2}))?")


class NuudelError(Exception):
    pass


@dataclass
class PollPage:
    control: str
    slots: list[dt.datetime]          # index i == choices[i]
    edit_links: dict[str, str]        # participant name -> edit URL
    choices: dict[int, str] = field(default_factory=dict)  # only on an edit page
    edited_vote: str | None = None    # only on an edit page
    vote_id: str | None = None        # only on an edit page
    answers: dict[str, list[str]] = field(default_factory=dict)  # participant -> answer per slot


def parse_slot(title: str) -> dt.datetime:
    m = SLOT_RE.search(html.unescape(title))
    if not m:
        raise NuudelError(f"can't read date from {title!r}")
    day, month_name, year, hour, minute = m.groups()
    month = MONTHS.get(month_name.lower())
    if month is None:
        raise NuudelError(f"unknown month {month_name!r}")
    return dt.datetime(int(year), month, int(day), int(hour or 0), int(minute or 0), tzinfo=POLL_TZ)


def parse_poll_page(text: str) -> PollPage:
    soup = BeautifulSoup(text, "html.parser")
    form = soup.find("form", id="poll_form")
    if form is None:
        raise NuudelError("vote form not found (poll closed or URL wrong?)")

    control = form.find("input", attrs={"name": "control"})
    if control is None:
        raise NuudelError("control token not found")

    slots: dict[int, dt.datetime] = {}
    for label in form.find_all("label", attrs={"for": re.compile(r"^y-choice-\d+$")}):
        slots[int(label["for"].rsplit("-", 1)[1])] = parse_slot(label.get("title", ""))
    if not slots:
        raise NuudelError("no date columns found")

    edit_links: dict[str, str] = {}
    for a in form.find_all("a", href=re.compile(r"/vote/[A-Za-z0-9]+")):
        title = a.get("title", "")
        if ":" in title:
            name = title.split(":", 1)[1].strip()
            edit_links.setdefault(name, a["href"].split("#")[0])

    choices: dict[int, str] = {}
    for radio in form.find_all("input", attrs={"type": "radio", "checked": True}):
        m = re.fullmatch(r"choices\[(\d+)\]", radio.get("name", ""))
        if m:
            choices[int(m.group(1))] = radio.get("value", BLANK)

    # Results table: <th>name</th> then one <td headers="M D H"> per slot, coloured by answer.
    # The vote-form row has inputs in its cells and no name, so it's skipped.
    answers: dict[str, list[str]] = {}
    for row in form.find_all("tr"):
        th, cells = row.find("th"), row.find_all("td", attrs={"headers": True})
        if th is None or not cells or any(c.find("input") for c in cells):
            continue
        # Prefer the row's own edit link ("Zeile bearbeiten: <name>"), the same source as
        # edit_links, so a row's answers can't end up under a different spelling of the name.
        link = row.find("a", href=re.compile(r"/vote/[A-Za-z0-9]+"))
        link_title = link.get("title", "") if link else ""
        if ":" in link_title:
            name = link_title.split(":", 1)[1].strip()
        else:
            name = " ".join(th.get_text(" ").split())
        if name:
            answers[name] = [_cell_answer(c) for c in cells]

    edited = form.find("input", attrs={"name": "edited_vote"})
    save = form.find("button", attrs={"name": "save"})

    return PollPage(
        control=control["value"],
        slots=[slots[i] for i in sorted(slots)],
        edit_links=edit_links,
        choices=choices,
        edited_vote=edited["value"] if edited else None,
        vote_id=save.get("value") if save and edited else None,
        answers=answers,
    )


def _cell_answer(cell) -> str:
    classes = cell.get("class", [])
    if "bg-success" in classes:
        return YES
    if "bg-warning" in classes:
        return IF_NEED_BE
    if "bg-danger" in classes:
        return NO
    return BLANK


def has_time(slot: dt.datetime) -> bool:
    """Slots without a time in the poll are parsed as midnight and mean the whole day."""
    return slot.time() != dt.time(0, 0)


def next_slot(slots: list[dt.datetime], now: dt.datetime | None = None) -> int | None:
    """Index of the first slot that hasn't started yet (date-only slots last all day)."""
    now = now or dt.datetime.now(POLL_TZ)
    return next((i for i, s in enumerate(slots)
                 if s > now or (not has_time(s) and s.date() == now.date())), None)


def find_name(edit_links: dict[str, str], name: str) -> str | None:
    """Case/whitespace-insensitive lookup of an existing participant."""
    key = " ".join(name.split()).casefold()
    return next((n for n in edit_links if " ".join(n.split()).casefold() == key), None)


def _check_response(text: str) -> None:
    soup = BeautifulSoup(text, "html.parser")
    # Every page carries hidden alert templates for its JS (e.g. #nameErrorMessage
    # "Der Name ist ungültig."), so only visible alerts count.
    error = soup.select_one(".alert-danger:not(.hidden)")
    if error:
        raise NuudelError(" ".join(error.get_text(" ").split()).replace("×", "").strip())
    if not soup.select_one(".alert-success:not(.hidden)"):
        raise NuudelError("nuudel did not confirm the vote")


class NuudelPoll:
    def __init__(self, url: str):
        self.url = url.rstrip("/")

    async def _get(self, session: aiohttp.ClientSession, url: str) -> PollPage:
        async with session.get(url) as r:
            r.raise_for_status()
            return parse_poll_page(await r.text())

    async def participants(self) -> list[str]:
        async with aiohttp.ClientSession(headers=HEADERS) as session:
            return list((await self._get(session, self.url)).edit_links)

    async def overview(self) -> tuple[dt.datetime | None, dict[str, str]]:
        """(next upcoming date or None, {participant: answer for that date}) from one page load."""
        async with aiohttp.ClientSession(headers=HEADERS) as session:
            page = await self._get(session, self.url)
        idx = next_slot(page.slots)
        if idx is None:
            return None, {name: BLANK for name in page.edit_links}
        answers = {name: BLANK for name in page.edit_links}
        answers.update({name: row[idx] if idx < len(row) else BLANK
                        for name, row in page.answers.items()})
        return page.slots[idx], answers

    async def vote_next(self, name: str, answer: str = YES) -> tuple[dt.datetime, str]:
        """Set `answer` for `name` on the next upcoming date.

        Only edits an existing participant's row (keeping their other answers);
        never adds a new row. Returns (date, name as written in the poll).
        """
        name = " ".join(name.split())
        if not name:
            raise NuudelError("name is empty")

        async with aiohttp.ClientSession(headers=HEADERS) as session:
            page = await self._get(session, self.url)
            idx = next_slot(page.slots)
            if idx is None:
                raise NuudelError("there is no upcoming date in the poll")

            existing = find_name(page.edit_links, name)
            if not existing:
                raise NuudelError(f"**{name}** isn't in the poll. Pick an existing name; "
                                  "new entries can't be added from Discord.")
            edit = await self._get(session, page.edit_links[existing])
            if not edit.edited_vote or not edit.vote_id:
                raise NuudelError(f"this poll doesn't allow editing {existing}'s row")
            choices = {i: edit.choices.get(i, BLANK) for i in range(len(page.slots))}
            data = {"control": edit.control, "edited_vote": edit.edited_vote,
                    "name": existing, "save": edit.vote_id}

            choices[idx] = answer
            data.update({f"choices[{i}]": v for i, v in choices.items()})

            async with session.post(self.url, data=data) as r:
                r.raise_for_status()
                _check_response(await r.text())

        return page.slots[idx], existing
