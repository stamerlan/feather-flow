import calendar as stdlib_calendar
from pyplanner.calendar import Calendar, Year, Month, Day
from pyplanner.dayinfo import DayInfo, DayInfoProvider
from pyplanner.weekday import WeekDay


class _StubProvider(DayInfoProvider):
    """Provider that marks Jan 1 and Dec 25 as off-days."""

    def __init__(self, country_code: str) -> None:
        self._cc = country_code

    def fetch_day_info(self, year: int) -> dict[str, DayInfo]:
        return {
            f"{year}-01-01": DayInfo(
                is_off_day=True,
                name="New Year's Day",
                local_name="New Year's Day",
            ),
            f"{year}-12-25": DayInfo(
                is_off_day=True,
                name="Christmas Day",
                local_name="Christmas Day",
            ),
        }


# -- Day --

def test_day_int_and_str():
    """int(Day) returns the day number; str(Day) returns it as a string."""
    wd = WeekDay.create(2)
    d = Day(15, wd, "2026-01-15")
    assert int(d) == 15
    assert str(d) == "15"


def test_day_is_off_day_defaults_to_weekday():
    """Day.is_off_day falls back to the weekday when DayInfo is empty."""
    sat = WeekDay.create(5)
    mon = WeekDay.create(0)
    d_sat = Day(1, sat, "2026-01-03")
    d_mon = Day(5, mon, "2026-01-05")
    assert d_sat.is_off_day is True
    assert d_mon.is_off_day is False


def test_day_dayinfo_overrides_weekday():
    """DayInfo.is_off_day=True overrides a workday weekday."""
    mon = WeekDay.create(0)
    d = Day(1, mon, "2026-01-01", DayInfo(is_off_day=True))
    assert d.is_off_day is True


def test_day_dayinfo_none_falls_through():
    """DayInfo.is_off_day=None defers to the weekday's off-day status."""
    mon = WeekDay.create(0)
    d = Day(1, mon, "2026-01-01", DayInfo(is_off_day=None))
    assert d.is_off_day is False


def test_day_name_from_dayinfo():
    """Day.name returns the holiday name from DayInfo."""
    mon = WeekDay.create(0)
    d = Day(1, mon, "2026-01-01", DayInfo(name="New Year's Day"))
    assert d.name == "New Year's Day"


def test_day_name_defaults_to_none():
    """Day.name is None when DayInfo has no name."""
    mon = WeekDay.create(0)
    d = Day(1, mon, "2026-01-01")
    assert d.name is None


def test_day_local_name_from_dayinfo():
    """Day.local_name returns the localized name from DayInfo."""
    mon = WeekDay.create(0)
    d = Day(1, mon, "2026-01-01", DayInfo(local_name="Neujahr"))
    assert d.local_name == "Neujahr"


def test_day_local_name_defaults_to_none():
    """Day.local_name is None when DayInfo has no local_name."""
    mon = WeekDay.create(0)
    d = Day(1, mon, "2026-01-01")
    assert d.local_name is None


def test_day_launch_year_from_dayinfo():
    """Day.launch_year returns the value from DayInfo."""
    mon = WeekDay.create(0)
    d = Day(1, mon, "2026-01-01", DayInfo(launch_year=1967))
    assert d.launch_year == 1967


def test_day_launch_year_defaults_to_none():
    """Day.launch_year is None when DayInfo has no launch_year."""
    mon = WeekDay.create(0)
    d = Day(1, mon, "2026-01-01")
    assert d.launch_year is None


def test_day_holiday_types_from_dayinfo():
    """Day.holiday_types returns the value from DayInfo."""
    mon = WeekDay.create(0)
    d = Day(1, mon, "2026-01-01", DayInfo(
        holiday_types=("Public",),
    ))
    assert d.holiday_types == ("Public",)


def test_day_holiday_types_defaults_to_none():
    """Day.holiday_types is None when DayInfo has no types."""
    mon = WeekDay.create(0)
    d = Day(1, mon, "2026-01-01")
    assert d.holiday_types is None


# -- Month --

def test_month_int_and_str():
    """int(Month) returns the month number; str(Month) returns the name."""
    m = Month(1, "January", "Jan", [], [], "2026-01")
    assert int(m) == 1
    assert str(m) == "January"


# -- Year --

def test_year_int_and_str():
    """int(Year) returns the year number; str(Year) returns it as a string."""
    y = Year(2026, [], "2026")
    assert int(y) == 2026
    assert str(y) == "2026"


def test_year_isleap_true():
    """Year.isleap is True for leap years like 2024."""
    y = Year(2024, [], "2024")
    assert y.isleap is True


def test_year_isleap_false():
    """Year.isleap is False for non-leap years like 2026."""
    y = Year(2026, [], "2026")
    assert y.isleap is False


def test_year_days_iterator():
    """Year.days() yields 365 days for a non-leap year."""
    cal = Calendar()
    y = cal.year(2026)
    days = list(y.days())
    assert len(days) == 365


def test_year_days_leap_year():
    """Year.days() yields 366 days for a leap year."""
    cal = Calendar()
    y = cal.year(2024)
    assert len(list(y.days())) == 366


# -- Calendar --

def test_calendar_default_firstweekday():
    """Calendar defaults to Monday (0) as the first weekday."""
    cal = Calendar()
    assert cal.firstweekday == 0


def test_calendar_custom_firstweekday():
    """Calendar(firstweekday=6) puts Sunday first in the weekdays tuple."""
    cal = Calendar(firstweekday=6)
    assert cal.firstweekday == 6
    assert cal.weekdays[0].value == 6


def test_calendar_weekdays_rotated():
    """Calendar(firstweekday=2) rotates weekdays to start on Wednesday."""
    cal = Calendar(firstweekday=2)
    values = [wd.value for wd in cal.weekdays]
    assert values == [2, 3, 4, 5, 6, 0, 1]


def test_calendar_year_months_count():
    """A calendar year always has 12 months."""
    cal = Calendar()
    y = cal.year(2026)
    assert len(list(y.months)) == 12


def test_calendar_year_month_names_english():
    """English month names run from January to December."""
    cal = Calendar(lang="en")
    y = cal.year(2026)
    months = list(y.months)
    assert months[0].name == "January"
    assert months[11].name == "December"


def test_calendar_year_month_names_russian():
    """Russian month names start with Январь."""
    cal = Calendar(lang="ru")
    y = cal.year(2026)
    months = list(y.months)
    assert months[0].name == "Январь"


def test_calendar_month_days_count():
    """January has 31, February (non-leap) has 28, April has 30 days."""
    cal = Calendar()
    y = cal.year(2026)
    months = list(y.months)
    assert len(list(months[0].days)) == 31
    assert len(list(months[1].days)) == 28
    assert len(list(months[3].days)) == 30


def test_calendar_february_leap():
    """February in a leap year (2024) has 29 days."""
    cal = Calendar()
    y = cal.year(2024)
    months = list(y.months)
    assert len(list(months[1].days)) == 29


def test_calendar_day_ids_format():
    """Day IDs follow the YYYY-MM-DD format."""
    cal = Calendar()
    y = cal.year(2026)
    months = list(y.months)
    days = list(months[0].days)
    assert days[0].id == "2026-01-01"
    assert days[30].id == "2026-01-31"


def test_calendar_month_ids_format():
    """Month IDs follow the YYYY-MM format."""
    cal = Calendar()
    y = cal.year(2026)
    months = list(y.months)
    assert months[0].id == "2026-01"
    assert months[11].id == "2026-12"


def test_calendar_year_id_format():
    """Year ID is the year number as a string."""
    cal = Calendar()
    y = cal.year(2026)
    assert y.id == "2026"


def test_calendar_table_structure():
    """Each week row in the month table has exactly 7 cells."""
    cal = Calendar()
    y = cal.year(2026)
    months = list(y.months)
    table = list(months[0].table)
    for week in table:
        assert len(list(week)) == 7


def test_calendar_table_none_padding():
    """Days before the first of the month are padded with None."""
    cal = Calendar(firstweekday=0)
    y = cal.year(2026)
    months = list(y.months)
    table = [list(w) for w in months[0].table]
    first_week = table[0]
    jan1_weekday = stdlib_calendar.weekday(2026, 1, 1)
    for i in range(jan1_weekday):
        assert first_week[i] is None
    assert first_week[jan1_weekday] is not None


def test_calendar_weekday_assignment_correct():
    """Each Day object gets the correct stdlib weekday value."""
    cal = Calendar()
    y = cal.year(2026)
    months = list(y.months)
    day1 = next(iter(months[0].days))
    expected_wd = stdlib_calendar.weekday(2026, 1, 1)
    assert day1.weekday.value == expected_wd


def test_calendar_with_provider():
    """DayInfoProvider data is attached to the corresponding Day objects."""
    provider = _StubProvider("xx")
    cal = Calendar(provider=provider)
    y = cal.year(2026)
    months = list(y.months)
    jan1 = next(iter(months[0].days))
    assert jan1.info.is_off_day is True
    assert jan1.is_off_day is True
    assert jan1.name == "New Year's Day"
    assert jan1.local_name == "New Year's Day"


def test_calendar_without_provider_empty_info():
    """Without a provider, DayInfo.is_off_day is None for every day."""
    cal = Calendar()
    y = cal.year(2026)
    months = list(y.months)
    jan1 = next(iter(months[0].days))
    assert jan1.info.is_off_day is None


# -- Week --

def test_weeks_cover_every_day_once():
    """Every day of the year appears in exactly one week, in order."""
    year = Calendar().year(2027)
    days = [d for w in year.weeks for d in w.days if d is not None]
    assert [d.id for d in days] == [d.id for d in year.days()]
    assert all(len(w.days) == 7 for w in year.weeks)


def test_week_padding_and_numbers():
    """2027 starts on Friday: Monday weeks lead with 4 empty slots."""
    year = Calendar().year(2027)
    first = year.weeks[0]
    assert first.days[:4] == [None] * 4
    assert first.first_day.id == "2027-01-01"
    assert first.id == "2027-W01"
    assert year.weeks[-1].last_day.id == "2027-12-31"
    assert [int(w) for w in year.weeks] == list(
        range(1, len(year.weeks) + 1))


def test_week_respects_first_weekday():
    """Sunday-start weeks begin on Sunday."""
    year = Calendar(firstweekday=6).year(2027)
    assert year.weeks[0].days[:5] == [None] * 5
    assert year.weeks[1].first_day.weekday.value == 6


def test_month_weeks_partition_year():
    """month.weeks lists the weeks starting in it, without overlaps."""
    year = Calendar().year(2027)
    weeks = [w for m in year.months for w in m.weeks]
    assert weeks == year.weeks
    for m in year.months:
        assert all(w.first_day.month is m for w in m.weeks)


def test_day_links():
    """Days know their month, week and neighbours."""
    year = Calendar().year(2027)
    jan1 = year.months[0].days[0]
    dec31 = year.months[11].days[-1]
    assert jan1.prev is None and dec31.next is None
    assert jan1.next.id == "2027-01-02"
    assert jan1.next.prev is jan1
    assert jan1.month is year.months[0]
    assert jan1.week is year.weeks[0]
    assert year.weeks[0].prev is None and year.weeks[-1].next is None
    assert year.weeks[0].next is year.weeks[1]
