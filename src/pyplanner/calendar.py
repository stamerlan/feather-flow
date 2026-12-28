"""Calendar model used by planner templates.

Provides :class:`Day`, :class:`Month`, :class:`Year` and the top-level
:class:`Calendar` factory that assembles them. A
:class:`~pyplanner.dayinfo.DayInfoProvider` can be plugged in to enrich days
with additional info.
"""

import calendar as _stdlib_calendar
import itertools
from collections.abc import Iterator, Iterable
from .dayinfo import DayInfo, DayInfoProvider
from .lang import Lang
from .weekday import WeekDay

_EMPTY_DAY_INFO = DayInfo()


class _EmptyDayInfoProvider(DayInfoProvider):
    def __init__(self, country_code: str) -> None:
        pass

    def fetch_day_info(self, year: int) -> dict[str, DayInfo]:
        return {}


class Day:
    """A single calendar day.

    :param day: Day-of-month number (1-31).
    :param weekday: :class:`~pyplanner.weekday.WeekDay` for this day.
    :param id: Date identifier in ``YYYY-MM-DD`` format.
    :param info: Optional :class:`~pyplanner.dayinfo.DayInfo` with additional
        information about the day. Defaults to an empty ``DayInfo()``.

    Templates typically use ``day.value``, ``day.weekday``, ``day.is_off_day``
    and ``day.id``. The ``is_off_day`` property checks the provider data first
    and falls back to the weekday's default weekend rule.

    :meth:`Calendar.year` also links days together: ``month`` and ``week``
    point to the containing :class:`Month` and :class:`Week`, ``prev`` and
    ``next`` to the neighbouring days of the same year (``None`` at the year
    boundaries). They stay ``None`` for days created directly.
    """

    def __init__(self, day: int, weekday: WeekDay, id: str,
                 info: DayInfo = _EMPTY_DAY_INFO) -> None:
        self.value   = day
        self.weekday = weekday
        self.id      = id
        self.info    = info
        self.month: Month | None = None
        self.week:  Week | None  = None
        self.prev:  Day | None   = None
        self.next:  Day | None   = None

    def __int__(self) -> int:
        return self.value

    def __str__(self) -> str:
        return str(self.value)

    @property
    def is_off_day(self) -> bool:
        if self.info.is_off_day is not None:
            return self.info.is_off_day
        return self.weekday.is_off_day

    @property
    def name(self) -> str | None:
        return self.info.name

    @property
    def local_name(self) -> str | None:
        return self.info.local_name

    @property
    def launch_year(self) -> int | None:
        return self.info.launch_year

    @property
    def holiday_types(self) -> tuple[str, ...] | None:
        return self.info.holiday_types


class Week:
    """A calendar week of the planner year.

    :param number: Sequential week number within the year. Week 1 is the week
        containing January 1.
    :param days: Seven slots ordered like :attr:`Calendar.weekdays`. A slot is
        a :class:`Day` or ``None`` when the date belongs to another year.
    :param id: Week identifier in ``YYYY-Wnn`` format.

    ``prev`` and ``next`` point to the neighbouring weeks of the same year
    (``None`` at the year boundaries).
    """

    def __init__(self, number: int, days: Iterable[Day | None],
                 id: str) -> None:
        self.value = number
        self.days  = list(days)
        self.id    = id
        self.prev: Week | None = None
        self.next: Week | None = None

    def __int__(self) -> int:
        return self.value

    def __str__(self) -> str:
        return str(self.value)

    @property
    def first_day(self) -> Day:
        """First day of the week that belongs to the year."""
        return next(d for d in self.days if d is not None)

    @property
    def last_day(self) -> Day:
        """Last day of the week that belongs to the year."""
        return next(d for d in reversed(self.days) if d is not None)


class Month:
    """A calendar month containing its days and a week-aligned table.

    :param value: Month number (1-12).
    :param name: Full localized month name (e.g. ``"January"``).
    :param short_name: Abbreviated month name (e.g. ``"Jan"``).
    :param days: Sequence of :class:`Day` objects for every day in the month.
    :param table: Week-aligned grid. Each row is a 7-element list where cells
        are either a :class:`Day` or ``None`` (padding for days outside the
        month).
    :param id: Month identifier in ``YYYY-MM`` format.

    ``weeks`` lists the :class:`Week` objects whose first in-year day falls in
    this month, so iterating ``month.weeks`` over all months visits every week
    of the year exactly once and in order. It is filled by
    :meth:`Calendar.year`.
    """

    def __init__(self, value: int, name: str, short_name: str,
                 days: Iterable[Day],
                 table: Iterable[Iterable[Day | None]], id: str) -> None:
        self.value      = value
        self.name       = name
        self.short_name = short_name
        self.days       = days
        self.table      = table
        self.id         = id
        self.weeks: list[Week] = []

    def __int__(self) -> int:
        return self.value

    def __str__(self) -> str:
        return self.name


class Year:
    """A calendar year containing twelve months.

    :param year: Four-digit year number.
    :param months: Sequence of twelve :class:`Month` objects.
    :param id: Year identifier (``YYYY`` string).
    :param weeks: Every :class:`Week` of the year, in order.
    """

    def __init__(self, year: int, months: Iterable[Month], id: str,
                 weeks: Iterable[Week] = ()) -> None:
        self.value   = year
        self.months  = months
        self.id      = id
        self.weeks   = list(weeks)

    def __int__(self) -> int:
        return self.value

    def __str__(self) -> str:
        return str(self.value)

    @property
    def isleap(self) -> bool:
        return _stdlib_calendar.isleap(self.value)

    def days(self) -> Iterator[Day]:
        for m in self.months:
            yield from m.days


class Calendar:
    """Factory that builds :class:`Year` objects from the stdlib
    :mod:`calendar` module, optionally enriched with holiday data.

    :param firstweekday: First day of the week (0 = Monday ... 6 = Sunday).
    :param provider: Optional :class:`~pyplanner.dayinfo.DayInfoProvider` for
        holidays.
    :param lang: Language code for month/weekday names (default
        ``"en"``).
    :param country: ISO 3166-1 alpha-2 code used to determine default weekend
        days.
    """

    def __init__(self, firstweekday: int = 0,
                 provider: DayInfoProvider | None = None,
                 lang: str | None = None,
                 country: str | None = None) -> None:
        self._all_weekdays = WeekDay.all_weekdays(lang, country)
        self.lang = lang or Lang.get().code
        self._cal = _stdlib_calendar.Calendar(firstweekday)
        self._provider: DayInfoProvider = (
            provider if provider is not None else _EmptyDayInfoProvider("")
        )

        self.firstweekday = firstweekday
        n = firstweekday
        self.weekdays = self._all_weekdays[n:] + self._all_weekdays[:n]

    def year(self, the_year: int) -> Year:
        """Construct a :class:`Year` calendar object.

        When a provider was supplied at construction time it is queried for
        supplementary day information (holidays, transferred workdays, etc.).

        :param the_year: Calendar year to build.
        :returns: Fully populated :class:`Year` instance.
        """
        day_info = self._provider.fetch_day_info(the_year) or {}

        month_names = Lang.get(self.lang).month_names
        month_short = Lang.get(self.lang).month_short_names

        months: list[Month] = []
        for month_num in range(1, 13):
            days_cnt = _stdlib_calendar.monthrange(the_year, month_num)[1]
            name       = month_names[month_num - 1]
            short_name = month_short[month_num - 1]

            days: list[Day] = []
            for day in range(1, days_cnt + 1):
                date_id = f"{the_year}-{month_num:02d}-{day:02d}"
                days.append(Day(day,
                    self._all_weekdays[
                        _stdlib_calendar.weekday(the_year, month_num, day)],
                    date_id,
                    day_info.get(date_id, _EMPTY_DAY_INFO),
                ))

            table: list[list[Day | None]] = []
            for week in self._cal.monthdayscalendar(the_year, month_num):
                table.append([days[d - 1] if d else None for d in week])

            month = Month(month_num, name, short_name, days, table,
                          f"{the_year}-{month_num:02d}")
            for d in days:
                d.month = month
            months.append(month)

        all_days = [d for m in months for d in m.days]
        for prev, cur in itertools.pairwise(all_days):
            prev.next = cur
            cur.prev = prev

        # Split the year into rows of 7 slots starting at firstweekday.
        lead = (all_days[0].weekday.value - self.firstweekday) % 7
        slots: list[Day | None] = [None] * lead + all_days
        slots += [None] * (-len(slots) % 7)
        weeks: list[Week] = []
        for i in range(0, len(slots), 7):
            wk = Week(len(weeks) + 1, slots[i:i + 7],
                      f"{the_year}-W{len(weeks) + 1:02d}")
            for slot in wk.days:
                if slot is not None:
                    slot.week = wk
            if weeks:
                weeks[-1].next = wk
                wk.prev = weeks[-1]
            months[int(wk.first_day.id[5:7]) - 1].weeks.append(wk)
            weeks.append(wk)
        return Year(the_year, months, f"{the_year}", weeks)
