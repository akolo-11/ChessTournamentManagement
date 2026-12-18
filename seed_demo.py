#!/usr/bin/env python3
"""
Populate the Chess Tournament API with test data through HTTP endpoints.
No direct SQL access is used. Includes active, registration-requested, and finished demos.
Note: the supplied API schema has no endpoint to transition a tournament to registration status.

Usage:
  pip install requests
  python seed_via_api.py

Optional:
  $env:API_BASE_URL = "http://localhost:8000"
  python seed_via_api.py

The script asks for an existing admin username/password. It does not create
or modify existing admin accounts. It skips tournaments with the same names.
"""

from datetime import date, timedelta
from getpass import getpass
import os
import sys
import requests

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000").rstrip("/")
TIMEOUT = 20

TOURNAMENTS = [
    {
        "name": "Demo Swiss Open",
        "type": "swiss",
        "lifecycle": "active",
        "days_from_today": 7,
        "end_days_after_start": 2,
        "location": "Main Hall",
        "total_rounds": 5,
        "max_players": 16,
        "use_rating": True,
        "time_control": {"base_minutes": 10, "increment_seconds": 5, "label": "10+5"},
        "players": [
            {"name": "Alex Morgan", "fide_id": 15000001, "rating": 1850, "federation": "USA"},
            {"name": "Maria Ivanova", "fide_id": 15000002, "rating": 1790, "federation": "RUS"},
            {"name": "Daniel Weber", "fide_id": 15000003, "rating": 1715, "federation": "GER"},
            {"name": "Sofia Rossi", "fide_id": 15000004, "rating": 1680, "federation": "ITA"},
            {"name": "Noah Martin", "fide_id": 15000005, "rating": 1620, "federation": "FRA"},
            {"name": "Emma Chen", "fide_id": 15000006, "rating": 1585, "federation": "CAN"},
            {"name": "Liam Smith", "fide_id": 15000007, "rating": 1510, "federation": "ENG"},
            {"name": "Olivia Brown", "fide_id": 15000008, "rating": 1450, "federation": "USA"},
        ],
    },
    {
        "name": "Demo Registration Open", 
        "type": "swiss",
        "lifecycle": "registration",
        "days_from_today": 21,
        "end_days_after_start": 2,
        "location": "Community Chess Centre",
        "total_rounds": 4,
        "max_players": 24,
        "use_rating": True,
        "time_control": {"base_minutes": 5, "increment_seconds": 3, "label": "5+3"},
        "players": [
            {"name": "Registration Player One", "fide_id": 15000021, "rating": 1600, "federation": "USA"},
            {"name": "Registration Player Two", "fide_id": 15000022, "rating": 1550, "federation": "ENG"},
        ],
    },
    {
        "name": "Demo Finished Championship",
        "type": "swiss",
        "lifecycle": "finished",
        "days_from_today": -14,
        "end_days_after_start": 2,
        "location": "Old Town Chess Club",
        "total_rounds": 3,
        "max_players": 8,
        "use_rating": True,
        "time_control": {"base_minutes": 15, "increment_seconds": 0, "label": "15+0"},
        "players": [
            {"name": "Finished Player One", "fide_id": 15000031, "rating": 1920, "federation": "GER"},
            {"name": "Finished Player Two", "fide_id": 15000032, "rating": 1880, "federation": "FRA"},
            {"name": "Finished Player Three", "fide_id": 15000033, "rating": 1810, "federation": "ITA"},
            {"name": "Finished Player Four", "fide_id": 15000034, "rating": 1760, "federation": "USA"},
        ],
    },
    {
        "name": "Demo Rapid Round Robin",
        "type": "round-robin",
        "lifecycle": "active",
        "days_from_today": 14,
        "end_days_after_start": 1,
        "location": "Club Room 2",
        "total_rounds": 4,
        "max_players": 5,
        "use_rating": True,
        "time_control": {"base_minutes": 15, "increment_seconds": 10, "label": "15+10"},
        "players": [
            {"name": "Oliver King", "fide_id": 15000011, "rating": 2010, "federation": "ENG"},
            {"name": "Amelia Fischer", "fide_id": 15000012, "rating": 1940, "federation": "GER"},
            {"name": "Lucas Dubois", "fide_id": 15000013, "rating": 1875, "federation": "FRA"},
            {"name": "Mia Bianchi", "fide_id": 15000014, "rating": 1810, "federation": "ITA"},
            {"name": "Ethan Lee", "fide_id": 15000015, "rating": 1760, "federation": "USA"},
        ],
    },
]


class ApiError(RuntimeError):
    pass


def request_json(method, path, *, token=None, body=None, expected=(200,)):
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        response = requests.request(
            method,
            f"{API_BASE_URL}{path}",
            headers=headers,
            json=body,
            timeout=TIMEOUT,
        )
    except requests.RequestException as exc:
        raise ApiError(
            f"Could not reach {API_BASE_URL}. Is the backend running and is "
            f"the API base URL correct?\nDetails: {exc}"
        ) from exc

    if response.status_code not in expected:
        try:
            detail = response.json()
        except ValueError:
            detail = response.text
        raise ApiError(
            f"{method} {path} returned HTTP {response.status_code}:\n{detail}"
        )

    if response.status_code == 204 or not response.content:
        return None
    try:
        return response.json()
    except ValueError as exc:
        raise ApiError(f"{method} {path} returned non-JSON content.") from exc


def login():
    print(f"API: {API_BASE_URL}")
    username = input("Existing admin username: ").strip()
    password = getpass("Admin password: ")
    result = request_json(
        "POST",
        "/api/auth/login",
        body={"username": username, "password": password},
        expected=(200,),
    )
    token = result.get("access_token")
    if not token:
        raise ApiError("Login response did not contain access_token.")
    print("Login successful.")
    return token


def get_judge_id(token):
    """Reuse an existing judge; otherwise create a demo judge via the API."""
    judges = request_json("GET", "/api/auth/judges", token=token, expected=(200,))
    for judge in judges:
        if judge.get("username") == "demo_judge_api":
            print("Reusing existing judge: demo_judge_api")
            return judge["id"]

    print("Creating judge account demo_judge_api via POST /api/auth/judges.")
    created = request_json(
        "POST",
        "/api/auth/judges",
        token=token,
        body={
            "username": "demo_judge_api",
            "password": "ChessTest123!",
            "full_name": "Demo Tournament Judge",
            "organization": "Demo Chess Club",
        },
        expected=(201,),
    )
    print("Created judge: demo_judge_api (password: ChessTest123!)")
    return created["id"]


def create_tournament(token, existing_by_name, config, judge_id):
    name = config["name"]
    if name in existing_by_name:
        tournament_id = existing_by_name[name]["id"]
        print(f"\nSkipping existing tournament: {name} ({tournament_id})")
        return tournament_id, False

    start = date.today() + timedelta(days=config["days_from_today"])
    end = start + timedelta(days=config["end_days_after_start"])
    payload = {
        "name": name,
        "type": config["type"],
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "start_time": "10:00:00",
        "time_control": config["time_control"],
        "location": config["location"],
        "total_rounds": config["total_rounds"],
        "max_players": config["max_players"],
        "use_rating": config["use_rating"],
        "registration_url": None,
    }

    tournament = request_json(
        "POST", "/api/tournaments", token=token, body=payload, expected=(201,)
    )
    tournament_id = tournament["id"]
    print(f"\nCreated tournament: {name} ({tournament_id})")

    # Assign a judge using the documented endpoint.
    request_json(
        "POST",
        f"/api/tournaments/{tournament_id}/assign-judge",
        token=token,
        body={"judge_id": judge_id},
        expected=(200,),
    )
    print("  Assigned judge.")

    # Add players through POST /api/tournaments/{id}/players.
    for player in config["players"]:
        request_json(
            "POST",
            f"/api/tournaments/{tournament_id}/players",
            token=token,
            body=player,
            expected=(201,),
        )
        print(f"  Added player: {player['name']}")

    return tournament_id, True


def start_and_pair(token, tournament_id, name):
    # Starting is attempted only for tournaments created during this run.
    request_json(
        "POST",
        f"/api/tournaments/{tournament_id}/start",
        token=token,
        expected=(200,),
    )
    print(f"  Started tournament: {name}")

    # Pairings are generated through the API endpoint, not inserted directly.
    request_json(
        "POST",
        f"/api/tournaments/{tournament_id}/rounds/1/pairings",
        token=token,
        expected=(200,),
    )
    print("  Generated pairings for round 1.")



def finish_tournament_via_api(token, tournament_id, config):
    """Play out each round using only documented API endpoints, then finish."""
    request_json(
        "POST", f"/api/tournaments/{tournament_id}/start",
        token=token, expected=(200,)
    )
    print("  Started tournament for completion.")

    # Generate each round, submit results for every generated match, and finish it.
    for round_number in range(1, config["total_rounds"] + 1):
        request_json(
            "POST",
            f"/api/tournaments/{tournament_id}/rounds/{round_number}/pairings",
            token=token,
            expected=(200,),
        )
        tournament = request_json(
            "GET", f"/api/tournaments/{tournament_id}", token=token,
            expected=(200,)
        )
        round_data = next(
            (r for r in tournament.get("rounds", []) if r.get("number") == round_number),
            None,
        )
        if round_data is None:
            raise ApiError(
                f"API did not return round {round_number} after generating pairings. "
                "Cannot safely mark this tournament finished."
            )

        for index, match in enumerate(round_data.get("matches", [])):
            if not match.get("black_player_id") or match.get("result") == "bye":
                continue
            # Deterministic demo results, alternating wins and draws.
            result = ("1-0", "0-1", "½-½")[
                (round_number + index) % 3
            ]
            request_json(
                "PUT",
                f"/api/tournaments/{tournament_id}/matches/{match['id']}/result",
                token=token,
                body={"result": result},
                expected=(200,),
            )

        request_json(
            "POST",
            f"/api/tournaments/{tournament_id}/rounds/{round_number}/finish",
            token=token,
            expected=(200,),
        )
        print(f"  Completed round {round_number}/{config['total_rounds']}.")

    request_json(
        "POST", f"/api/tournaments/{tournament_id}/finish",
        token=token, expected=(200,)
    )
    print("  Tournament marked finished.")


def main():
    try:
        token = login()
        existing = request_json("GET", "/api/tournaments", token=token, expected=(200,))
        existing_by_name = {item["name"]: item for item in existing}

        judge_id = get_judge_id(token)

        created_count = 0
        skipped_count = 0
        for config in TOURNAMENTS:
            tournament_id, created = create_tournament(
                token, existing_by_name, config, judge_id
            )
            if created:
                created_count += 1
                lifecycle = config.get("lifecycle", "active")
                if lifecycle == "registration":
                    print(
                        "  WARNING: created the registration demo, but the supplied "
                        "OpenAPI schema has no endpoint to change status to 'registration'. "
                        "It will remain in the API's default creation status until a "
                        "registration-status endpoint is added."
                    )
                elif lifecycle == "finished":
                    try:
                        finish_tournament_via_api(token, tournament_id, config)
                    except ApiError as exc:
                        print(
                            f"  WARNING: tournament was created, but completion failed:\n  {exc}\n"
                            "  Inspect its current status in Swagger before retrying."
                        )
                else:
                    try:
                        start_and_pair(token, tournament_id, config["name"])
                    except ApiError as exc:
                        print(
                            f"  WARNING: tournament and players were created, but "
                            f"starting/pairing failed:\n  {exc}\n"
                            "  The tournament remains in the API; inspect its status "
                            "before retrying."
                        )
            else:
                skipped_count += 1

        print("\nFinished.")
        print(f"New tournaments created: {created_count}")
        print(f"Existing tournaments skipped: {skipped_count}")
        print(f"Open Swagger UI at {API_BASE_URL}/docs to inspect the API.")
    except ApiError as exc:
        print(f"\nERROR: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
