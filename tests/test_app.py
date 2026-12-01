from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from src.app import activities, app


@pytest.fixture
def client():
	original_activities = deepcopy(activities)

	try:
		with TestClient(app) as test_client:
			yield test_client
	finally:
		activities.clear()
		activities.update(original_activities)


def test_get_activities_returns_seeded_activity_details(client):
	# Arrange

	# Act
	response = client.get("/activities")

	# Assert
	assert response.status_code == 200
	assert response.json()["Chess Club"] == {
		"description": "Learn strategies and compete in chess tournaments",
		"schedule": "Fridays, 3:30 PM - 5:00 PM",
		"max_participants": 12,
		"participants": ["michael@mergington.edu", "daniel@mergington.edu"],
	}


def test_signup_adds_participant(client):
	# Arrange
	email = "new-student@mergington.edu"

	# Act
	response = client.post("/activities/Soccer Club/signup", params={"email": email})

	# Assert
	assert response.status_code == 200
	assert response.json() == {"message": f"Signed up {email} for Soccer Club"}
	assert email in activities["Soccer Club"]["participants"]


def test_signup_returns_404_for_unknown_activity(client):
	# Arrange
	email = "new-student@mergington.edu"

	# Act
	response = client.post("/activities/Unknown Club/signup", params={"email": email})

	# Assert
	assert response.status_code == 404
	assert response.json()["detail"] == "Activity not found"


def test_signup_rejects_duplicate_participant(client):
	# Arrange
	email = "michael@mergington.edu"

	# Act
	response = client.post("/activities/Chess Club/signup", params={"email": email})

	# Assert
	assert response.status_code == 400
	assert response.json()["detail"] == "Student already signed up for this activity"
	assert activities["Chess Club"]["participants"].count(email) == 1


def test_signup_rejects_full_activity(client):
	# Arrange
	activity = activities["Soccer Club"]
	activity["participants"] = [
		f"student-{number}@mergington.edu"
		for number in range(activity["max_participants"])
	]
	email = "extra-student@mergington.edu"

	# Act
	response = client.post("/activities/Soccer Club/signup", params={"email": email})

	# Assert
	assert response.status_code == 400
	assert response.json()["detail"] == "Activity is full"
	assert email not in activity["participants"]


def test_unregister_removes_participant(client):
	# Arrange
	email = "registered-student@mergington.edu"
	activities["Soccer Club"]["participants"].append(email)

	# Act
	response = client.post("/activities/Soccer Club/unregister", params={"email": email})

	# Assert
	assert response.status_code == 200
	assert response.json() == {"message": f"Unregistered {email} from Soccer Club"}
	assert email not in activities["Soccer Club"]["participants"]


def test_unregister_returns_404_for_unknown_activity(client):
	# Arrange
	email = "registered-student@mergington.edu"

	# Act
	response = client.post("/activities/Unknown Club/unregister", params={"email": email})

	# Assert
	assert response.status_code == 404
	assert response.json()["detail"] == "Activity not found"


def test_unregister_returns_404_for_unregistered_participant(client):
	# Arrange
	email = "not-registered@mergington.edu"

	# Act
	response = client.post("/activities/Soccer Club/unregister", params={"email": email})

	# Assert
	assert response.status_code == 404
	assert response.json()["detail"] == "Student not registered for this activity"
