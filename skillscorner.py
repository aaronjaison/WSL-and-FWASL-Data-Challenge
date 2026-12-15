"""Lazy, per-match access to SkillCorner soccer data."""

import csv
import io
from collections import defaultdict
from functools import cached_property


def _csv_rows(payload, required):
    if isinstance(payload, bytes):
        payload = payload.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(payload))
    missing = set(required) - set(reader.fieldnames or ())
    if missing:
        raise ValueError(f"Missing SkillCorner CSV columns: {sorted(missing)}")
    return list(reader)


def _true(value):
    return value.strip().lower() in {"true", "1", "1.0"}


class Match:
    """Each dataset downloads once on first use. Treat cached rows as read-only."""

    def __init__(self, match_id, client=None):
        self.match_id = int(match_id)
        if self.match_id <= 0:
            raise ValueError("Expected a positive match ID")
        if client is None:
            from skillcorner.client import SkillcornerClient

            client = SkillcornerClient()
        self.client = client

    @cached_property
    def data_collection(self):
        """Return the match data collection record from the linked endpoint."""
        return self.client.get_match_data_collection(match_id=self.match_id)

    @cached_property
    def metadata(self):
        """Includes teams, roster, player roles and pitch dimensions."""
        return self.client.get_match(match_id=self.match_id)

    @cached_property
    def tracking(self):
        """Full v3 frames, including ball_data, possession and player_data."""
        return self.client.get_match_tracking_data(
            match_id=self.match_id, params={"data_version": 3}
        )

    def _events(self, fetch, *columns):
        payload = fetch(match_id=self.match_id, params={"file_format": "csv"})
        return _csv_rows(payload, ("event_id", *columns))

    @cached_property
    def possessions(self):
        return self._events(
            self.client.get_dynamic_events_player_possessions, "carry", "end_type"
        )

    @cached_property
    def pass_options(self):
        return self._events(self.client.get_dynamic_events_passing_options)

    @cached_property
    def engagements(self):
        return self._events(
            self.client.get_dynamic_events_on_ball_engagements, "event_subtype"
        )

    def carries(self):
        return [row for row in self.possessions if _true(row["carry"])]

    def passes(self):
        """All attempts, including unsuccessful and offside passes."""
        return [row for row in self.possessions if row["end_type"] == "pass"]

    def pressures(self):
        """Defender actions. For pressure received see overall_pressure_* on possessions."""
        types = {"pressure", "pressing", "counter_press", "recovery_press"}
        return [row for row in self.engagements if row["event_subtype"] in types]

    def dribble_candidates(self):
        """Proxy for successful take-ons. A carry with a defender beaten on-ball."""
        beaten = defaultdict(list)
        for row in self.engagements:
            if _true(row["beaten_by_possession"]):
                beaten[row["associated_player_possession_event_id"]].append(row)
        return [
            {**carry, "beaten_engagements": beaten[carry["event_id"]]}
            for carry in self.carries()
            if carry["event_id"] in beaten
        ]

    @cached_property
    def _teams(self):
        return {self.metadata[side]["id"]: side for side in ("home_team", "away_team")}

    @cached_property
    def _roster(self):
        return {p["id"]: p["team_id"] for p in self.metadata["players"]}

    def _frames(self, period, frame):
        for item in self.tracking:
            if period is not None and item["period"] != period:
                continue
            if frame is not None and item["frame"] != frame:
                continue
            yield item

    def _in_possession(self, item):
        possession = item.get("possession") or {}
        group = (possession.get("group") or "").lower()
        for team_id, side in self._teams.items():
            if group in (side, side.split("_")[0]):
                return team_id
        return self._roster.get(possession.get("player_id"))

    def player_positions(self, *, player_id=None, team_id=None, period=None,
                         frame=None, defending=False):
        """Yield one player per frame in pitch-centred metres, including extrapolations."""
        for item in self._frames(period, frame):
            owner = self._in_possession(item)
            for player in item["player_data"] or []:
                pid = player["player_id"]
                if player_id is not None and pid != player_id:
                    continue
                team = self._roster.get(pid)
                if team_id is not None and team != team_id:
                    continue
                if defending and (owner is None or team not in self._teams or owner == team):
                    continue
                yield {
                    **player, "team_id": team, "possession_team_id": owner,
                    "period": item["period"], "frame": item["frame"],
                    "timestamp": item.get("timestamp"),
                }

    def defensive_positions(self, **filters):
        """All players on the out-of-possession side. Skip unknown possession."""
        return self.player_positions(defending=True, **filters)

    def team_shape(self, *, team_id=None, period=None, frame=None):
        """Yield team centroid and bounding dimensions including the goalkeeper."""
        for item in self._frames(period, frame):
            points = defaultdict(list)
            for player in item["player_data"] or []:
                team = self._roster.get(player["player_id"])
                if team not in self._teams or (team_id is not None and team != team_id):
                    continue
                if player["x"] is not None and player["y"] is not None:
                    points[team].append((player["x"], player["y"]))
            for team, coords in points.items():
                xs, ys = zip(*coords)
                yield {
                    "frame": item["frame"], "period": item["period"],
                    "timestamp": item.get("timestamp"), "team_id": team,
                    "possession_team_id": self._in_possession(item),
                    "player_count": len(coords),
                    "centroid_x_m": sum(xs) / len(xs),
                    "centroid_y_m": sum(ys) / len(ys),
                    "length_m": max(xs) - min(xs), "width_m": max(ys) - min(ys),
                }
