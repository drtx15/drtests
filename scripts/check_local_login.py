import sys
from pathlib import Path

from fastapi.testclient import TestClient


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import platform_api


def main() -> None:
    client = TestClient(platform_api.app)
    for username in ["Eric", "Eirc", "sam@example.local", "eric"]:
        response = client.post(
            "/auth/login",
            data={"username": username, "password": "ChangeMe123!"},
        )
        print(username, response.status_code, response.text[:120])


if __name__ == "__main__":
    main()
