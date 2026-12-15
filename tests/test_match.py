import unittest
from unittest.mock import Mock

from skillscorner import Match


class MatchTests(unittest.TestCase):
    def setUp(self):
        self.client = Mock()
        self.match = Match(42, self.client)
        self.client.get_match.return_value = {
            "home_team": {"id": 10}, "away_team": {"id": 20},
            "players": [{"id": i, "team_id": 10 if i < 3 else 20}
                        for i in (1, 2, 3)],
        }
        players = [
            {"player_id": 1, "x": -5, "y": 2},
            {"player_id": 2, "x": 7, "y": -4},
            {"player_id": 3, "x": 8, "y": 3},
        ]
        self.client.get_match_tracking_data.return_value = [
            {"frame": i, "period": 1, "possession": p, "player_data": players}
            for i, p in enumerate([{"group": "home_team"}, None, {"player_id": 3}])
        ]
        self.client.get_dynamic_events_player_possessions.return_value = (
            b"event_id,carry,end_type,pass_outcome\n"
            b"a,TRUE,pass,unsuccessful\nb,False,pass,successful\nc,true,shot,\n"
        )
        self.client.get_dynamic_events_on_ball_engagements.return_value = (
            b"event_id,event_subtype,associated_player_possession_event_id,"
            b"beaten_by_possession\n1,pressure,a,True\n2,other,a,True\n"
            b"3,recovery_press,c,False\n4,counter_press,b,True\n5,pressing,b,False\n"
        )

    def test_events(self):
        self.assertEqual([r["event_id"] for r in self.match.passes()], ["a", "b"])
        self.assertEqual([r["event_id"] for r in self.match.carries()], ["a", "c"])
        self.assertEqual(len(self.match.pressures()), 4)
        candidate, = self.match.dribble_candidates()
        self.assertEqual(candidate["event_id"], "a")
        self.assertEqual(len(candidate["beaten_engagements"]), 2)
        self.client.get_dynamic_events_player_possessions.assert_called_once_with(
            match_id=42, params={"file_format": "csv"}
        )
        self.client.get_match_tracking_data.assert_not_called()

    def test_positions(self):
        rows = list(self.match.defensive_positions())
        self.assertEqual([(r["frame"], r["player_id"]) for r in rows],
                         [(0, 3), (2, 1), (2, 2)])
        row, = self.match.player_positions(player_id=1, frame=0)
        self.assertEqual(row["team_id"], 10)
        self.client.get_match_tracking_data.assert_called_once_with(
            match_id=42, params={"data_version": 3}
        )

    def test_shape(self):
        shape, = self.match.team_shape(team_id=10, frame=0)
        self.assertEqual((shape["length_m"], shape["width_m"]), (12, 6))
        self.assertEqual((shape["centroid_x_m"], shape["centroid_y_m"]), (1, -1))

    def test_options_and_collection(self):
        self.client.get_dynamic_events_passing_options.return_value = b"event_id\nx\n"
        self.assertEqual(self.match.pass_options, [{"event_id": "x"}])
        self.assertIs(self.match.data_collection, self.client.get_match_data_collection.return_value)
        self.client.get_match_data_collection.assert_called_once_with(match_id=42)

    def test_bad_schema(self):
        self.client.get_dynamic_events_player_possessions.return_value = b"event_id\n"
        with self.assertRaisesRegex(ValueError, "carry"):
            self.match.carries()
