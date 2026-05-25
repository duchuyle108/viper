import requests


def get(url: str) -> int:
    try:
        response = requests.get(url, timeout=5)
        return response.status_code
    except requests.RequestException:
        return 0


def post(url: str, data: dict) -> int:
    try:
        response = requests.post(url, data=data, timeout=5)
        return response.status_code
    except requests.RequestException:
        return 0