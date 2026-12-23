---
title: Week numbers explained, and why your spreadsheet disagrees
description: ISO weeks and US weeks are one apart for all of 2027. Which system each country and spreadsheet function uses, and how to avoid a missed week.
topic: working-days
---
If a German supplier promises delivery in week 20 of 2027, and your American spreadsheet says that week starts on 9 May, you will be waiting a week early. Both sides counted correctly. They used different rules.

## Two ways to count

**ISO 8601** is used in most of Europe. Weeks start on Monday. Week 1 is the week with the first Thursday of the year, which is the same as the week that holds 4 January.

**The US system** starts weeks on Sunday, and week 1 is whichever week has 1 January in it, even if that is only one day.

In 2027 they are out of step from the start:

| Dates | ISO week | US week |
| --- | --- | --- |
| Friday 1 January 2027 | 53 of 2026 | 1 |
| Monday 4 January 2027 | 1 | 2 |
| Monday 17 May 2027 | 20 | 21 |

From 4 January, the US number is one higher on every weekday of 2027.

## The week that belongs to another year

1 January 2027 is in week 53 of 2026. That is not a mistake. The ISO week year and the calendar year differ for a few days around New Year, so "week 53, 2027" does not exist, and a report that groups by calendar year and ISO week will put those days in the wrong place.

Most years have 52 weeks. 2026 has 53, and the next one is 2032.

## In a spreadsheet

- `=ISOWEEKNUM(A1)` gives the ISO week in Excel and Google Sheets.
- `=WEEKNUM(A1)` gives the US week. This is the one people use by accident.
- `=WEEKNUM(A1, 21)` also gives the ISO week.

In Python, `date.isocalendar()` returns the ISO year, week and weekday together. Use the year it returns, not `date.year`.

## Three habits that prevent mistakes

1. Write the Monday next to the number: "week 20 (from 17 May)".
2. Say which system you mean the first time you use a week number with somebody new.
3. Store dates, and work out the week number only for display.

The full list, with the Monday and Sunday of every week, is on the [2027 week numbers](/working-days/week-numbers-2027) page. To count the days themselves, use the [working days calculator](/tools/working-days-calculator).
