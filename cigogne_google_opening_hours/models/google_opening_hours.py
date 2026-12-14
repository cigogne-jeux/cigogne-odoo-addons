# Copyright 2026 La cigogne - Bar à jeux
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl-3.0)

import hashlib
import json
import logging
from datetime import datetime, time, timedelta

import pytz
import requests

from odoo import fields, models
from odoo.exceptions import UserError

from ..utils.intervals import (
    intersect_intervals,
    merge_intervals,
    split_by_day,
    subtract_interval,
    to_time_of_day,
)
from .res_config_settings import PARAM_PREFIX

_logger = logging.getLogger(__name__)

TOKEN_URL = "https://oauth2.googleapis.com/token"
LOCATION_URL = "https://mybusinessbusinessinformation.googleapis.com/v1/%s"
REQUEST_TIMEOUT = 30
# Number of days (today included) whose hours are driven by the staffed schedule
# slots. Later days keep the standard hours because people can still register.
SLOT_DRIVEN_DAYS = 1
# Bounds the size of the special hours sent to Google.
HORIZON_DAYS = 365
WEEKDAYS = [
    "MONDAY",
    "TUESDAY",
    "WEDNESDAY",
    "THURSDAY",
    "FRIDAY",
    "SATURDAY",
    "SUNDAY",
]


class GoogleOpeningHours(models.AbstractModel):
    _name = "google.opening.hours"
    _description = "Google Opening Hours Synchronisation"

    def _get_param(self, key):
        # sudo: parameters (including credentials) are readable by admins only,
        # while the cron or a settings user triggers the synchronisation.
        return self.env["ir.config_parameter"].sudo().get_param(PARAM_PREFIX + key)

    def _set_param(self, key, value):
        self.env["ir.config_parameter"].sudo().set_param(PARAM_PREFIX + key, value)

    def cron_sync_opening_hours(self):
        """Publish the effective opening hours, only when they changed."""
        mode = self._get_param("mode") or "off"
        if mode == "off":
            return
        payload = self._build_payload(self._get_calendar())
        if mode == "dry_run":
            _logger.info(
                "Google opening hours (dry run): %s",
                json.dumps(payload, indent=2, sort_keys=True),
            )
            return
        digest = hashlib.sha256(
            json.dumps(payload, sort_keys=True).encode()
        ).hexdigest()
        if digest == self._get_param("payload_hash"):
            return
        self._send_payload(payload)
        # Stored only after success so that a failure is retried on the next run.
        self._set_param("payload_hash", digest)

    def _get_calendar(self):
        """Return the configured reference calendar."""
        calendar = self.env["resource.calendar"].browse(
            int(self._get_param("calendar_id") or 0)
        )
        if not calendar.exists():
            raise UserError(self.env._("No reference calendar is configured."))
        if calendar.two_weeks_calendar:
            raise UserError(self.env._("Calendars in 2 weeks mode are not supported."))
        return calendar

    def _get_regular_intervals(self, calendar):
        """Return the weekly pattern as {weekday: [(start_min, end_min)]}."""
        weekly = {weekday: [] for weekday in range(7)}
        for attendance in calendar.attendance_ids.filtered(
            lambda a: not a.display_type and not a.resource_id
        ):
            weekly[int(attendance.dayofweek)].append(
                (round(attendance.hour_from * 60), round(attendance.hour_to * 60))
            )
        return {day: merge_intervals(items) for day, items in weekly.items()}

    def _local_day_bounds_utc(self, tz, first_day, days):
        """Return naive UTC datetimes delimiting `days` local days."""
        bounds = []
        for day in (first_day, first_day + timedelta(days=days)):
            local = tz.localize(datetime.combine(day, time.min))
            bounds.append(local.astimezone(pytz.utc).replace(tzinfo=None))
        return bounds

    def _to_local(self, tz, naive_utc):
        return pytz.utc.localize(naive_utc).astimezone(tz).replace(tzinfo=None)

    def _get_slot_intervals(self, tz, first_day):
        """Return {date: staffed intervals} for the slot driven days."""
        start_utc, end_utc = self._local_day_bounds_utc(tz, first_day, SLOT_DRIVEN_DAYS)
        # sudo: the synchronisation user does not need access to the planning.
        slots = (
            self.env["schedule.slot"]
            .sudo()
            .search(
                [
                    ("start", "<", end_utc),
                    ("end", ">", start_utc),
                    ("participant_id", "!=", False),
                ]
            )
        )
        staffed = {}
        for slot in slots:
            local_start = self._to_local(tz, slot.start)
            local_end = self._to_local(tz, slot.end)
            for day, start, end in split_by_day(local_start, local_end):
                staffed.setdefault(day, []).append((start, end))
        return {day: merge_intervals(items) for day, items in staffed.items()}

    def _get_closures(self, calendar, tz, first_day):
        """Return {date: [(start_min, end_min)]} covered by the calendar time off."""
        start_utc, end_utc = self._local_day_bounds_utc(tz, first_day, HORIZON_DAYS)
        domain = [
            ("calendar_id", "=", calendar.id),
            ("resource_id", "=", False),
            ("date_to", ">", start_utc),
            ("date_from", "<", end_utc),
        ]
        closures = {}
        for leave in self.env["resource.calendar.leaves"].search(domain):
            local_start = self._to_local(tz, max(leave.date_from, start_utc))
            local_end = self._to_local(tz, min(leave.date_to, end_utc))
            for day, start, end in split_by_day(local_start, local_end):
                closures.setdefault(day, []).append((start, end))
        return closures

    def _build_payload(self, calendar):
        """Build the regularHours and specialHours of the Google location."""
        tz = pytz.timezone(calendar.tz or "UTC")
        today = self._to_local(tz, fields.Datetime.now()).date()
        regular = self._get_regular_intervals(calendar)
        if not any(regular.values()):
            raise UserError(self.env._("The reference calendar has no working hours."))
        staffed = self._get_slot_intervals(tz, today)
        closures = self._get_closures(calendar, tz, today)

        special_periods = []
        for offset in range(HORIZON_DAYS):
            day = today + timedelta(days=offset)
            standard = regular[day.weekday()]
            if offset < SLOT_DRIVEN_DAYS:
                # Special hours never exceed the standard hours, and a day without
                # any staffed slot is closed.
                intervals = intersect_intervals(staffed.get(day, []), standard)
            else:
                intervals = standard
            for start, end in closures.get(day, []):
                intervals = subtract_interval(intervals, start, end)
            if intervals != standard:
                special_periods.extend(self._special_periods(day, intervals))

        return {
            "regularHours": {
                "periods": [
                    {
                        "openDay": WEEKDAYS[weekday],
                        "openTime": to_time_of_day(start),
                        "closeDay": WEEKDAYS[weekday],
                        "closeTime": to_time_of_day(end),
                    }
                    for weekday, intervals in regular.items()
                    for start, end in intervals
                ]
            },
            # Google replaces the whole list, an empty one clears old special hours.
            "specialHours": {"specialHourPeriods": special_periods},
        }

    def _special_periods(self, day, intervals):
        """Convert the open intervals of a day to Google special hour periods."""
        date = {"year": day.year, "month": day.month, "day": day.day}
        if not intervals:
            return [{"startDate": date, "closed": True}]
        return [
            {
                "startDate": date,
                "openTime": to_time_of_day(start),
                "closeTime": to_time_of_day(end),
            }
            for start, end in intervals
        ]

    def _check_response(self, response):
        if not response.ok:
            raise UserError(
                self.env._(
                    "Google API error %(status)s: %(body)s",
                    status=response.status_code,
                    body=response.text[:500],
                )
            )

    def _get_access_token(self):
        """Exchange the stored refresh token for a short-lived access token."""
        client_id = self._get_param("client_id")
        client_secret = self._get_param("client_secret")
        refresh_token = self._get_param("refresh_token")
        if not (client_id and client_secret and refresh_token):
            raise UserError(self.env._("The Google credentials are incomplete."))
        response = requests.post(
            TOKEN_URL,
            data={
                "client_id": client_id,
                "client_secret": client_secret,
                "refresh_token": refresh_token,
                "grant_type": "refresh_token",
            },
            timeout=REQUEST_TIMEOUT,
        )
        self._check_response(response)
        return response.json()["access_token"]

    def _send_payload(self, payload):
        """Update the Google location with the given hours."""
        location = (self._get_param("location_id") or "").strip()
        if not location:
            raise UserError(self.env._("No Google location is configured."))
        if not location.startswith("locations/"):
            location = "locations/" + location
        response = requests.patch(
            LOCATION_URL % location,
            params={"updateMask": "regularHours,specialHours"},
            json=payload,
            headers={"Authorization": "Bearer " + self._get_access_token()},
            timeout=REQUEST_TIMEOUT,
        )
        self._check_response(response)
