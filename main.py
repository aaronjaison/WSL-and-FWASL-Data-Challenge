"""Export a single SkillCorner dataset as newline-delimited JSON."""

import argparse
import json

from skillscorner import Match


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("match_id", type=int)
    records = ("metadata", "data_collection")
    datasets = records + (
        "tracking", "player_positions", "defensive_positions", "team_shape",
        "possessions", "carries", "passes", "pass_options", "engagements",
        "pressures", "dribble_candidates",
    )
    parser.add_argument("dataset", choices=datasets)
    args = parser.parse_args()
    data = getattr(Match(args.match_id), args.dataset)
    if callable(data):
        data = data()
    for row in ([data] if args.dataset in records else data):
        print(json.dumps(row, ensure_ascii=False))


if __name__ == "__main__":
    main()
