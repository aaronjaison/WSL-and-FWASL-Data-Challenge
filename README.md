# WSL-and-FWASL-Data-Challenge

## SkillCorner match data

Use Python 3.11–3.15 and a SkillCorner account with access to the requested match and products. Install the [official SDK](https://skillcorner.gitlab.io/shared/skillcorner/getting_started/) in a virtual environment. In zsh, enter credentials at the prompts to keep them out of shell history.

```zsh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
read "SKILLCORNER_USERNAME?Username: "
read -s "SKILLCORNER_PASSWORD?Password: "
echo
export SKILLCORNER_USERNAME SKILLCORNER_PASSWORD
```

Replace 1463739 with an accessible match ID. Check the [data collection record](https://skillcorner.com/api/docs/#/match/match_data_collection_retrieve) first. Each export writes one JSON object per line.

```sh
python main.py 1463739 data_collection
python main.py 1463739 passes > passes.jsonl
python main.py 1463739 team_shape > shape.jsonl
python main.py --help
```

## Python usage

Reuse a Match to avoid repeat downloads. Tracking loads the entire match into memory, even for a single frame. Position and shape methods yield rows incrementally.

```python
from skillscorner import Match

match = Match(1463739)
home = match.metadata["home_team"]["id"]
positions = list(match.player_positions(frame=1000))
defending = match.defensive_positions(team_id=home, period=1)
shape = match.team_shape(team_id=home)
passes = match.passes()
carries = match.carries()
options = match.pass_options
pressure_actions = match.pressures()
candidates = match.dribble_candidates()
```

## Interpretation

- Tracking uses pitch-centred metres. Check `is_detected` for extrapolated positions. Use `match.metadata["players"]` for roster roles and `match.tracking` for ball coordinates.
- Defensive positions include everyone on the side without possession. Unknown possession is skipped. Team shape measures average location and x/y spans across available players, including the goalkeeper. Check player counts before comparing frames.
- [Dynamic event](https://github.com/SkillCorner/opendata) CSV values remain strings. Link options and engagements to possessions using `associated_player_possession_event_id` and `event_id` within each match. A carry can end in a pass. Filter `pass_outcome` for completions.
- Pressures include pressing, pressure, recovery press and counter press. For pressure received, inspect `overall_pressure_start` and `overall_pressure_end` in `match.possessions` where available.
- Dribble candidates are carries with at least one linked defender flagged `beaten_by_possession`. This proxy can miss attempts and include other actions that increased scoring chances. Each candidate includes the supporting engagement rows.

Run offline tests with `python3 -m unittest discover -s tests`.
