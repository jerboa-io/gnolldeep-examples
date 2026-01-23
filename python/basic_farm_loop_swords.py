import time
import requests
import json
from dotenv import load_dotenv
import os


class ApplicationContext:
    def __init__(self, base_url, api_key, min_interval_seconds=1.0):
        self.base_url = base_url.rstrip("/") + "/"  # normalize
        self.api_key = api_key
        self.min_interval_seconds = float(min_interval_seconds)
        self._last_request_ts = 0.0  # monotonic time of last request

        # Optional: reuse connections (faster, less overhead)
        self.session = requests.Session()

    def _throttle(self):
        now = time.monotonic()
        elapsed = now - self._last_request_ts
        remaining = self.min_interval_seconds - elapsed
        if remaining > 0:
            time.sleep(remaining)
        # Set timestamp right before sending the request
        self._last_request_ts = time.monotonic()

    def _get(self, path, *, headers=None):
        self._throttle()
        return self.session.get(f"{self.base_url}{path.lstrip('/')}", headers=headers)
    
    def _post(self, path, *, headers=None, data=None):
        self._throttle()
        return self.session.post(f"{self.base_url}{path.lstrip('/')}", headers=headers, data=data)

    def test_api_health(self):
        response = self._get("health")
        assert response.status_code == 200, f"Health check failed: {response.status_code} {response.text}"

    def get_characters(self):
        response = self._get(
            "api/characters",
            headers={"Authorization": f"ApiKey {self.api_key}"},
        )
        assert response.status_code == 200, f"Get characters failed: {response.status_code} {response.text}"

        characters = response.json()
        assert isinstance(characters, list)
        return characters if characters else None
        
    def move_character(self, character_id, direction):
        response = self._post(
            f"api/move",
            headers={"Authorization": f"ApiKey {self.api_key}"},
            data=json.dumps({"character_id": character_id, "direction": direction}),
        )
        assert response.status_code == 200, f"Move character failed: {response.status_code} {response.text}"

        return response.json()
    
    def action(self, character_id, action, target_id=None):
        payload = {"character_id": character_id, "action": action}
        if target_id:
            payload["target_id"] = target_id

        response = self._post(
            f"api/action",
            headers={"Authorization": f"ApiKey {self.api_key}"},
            data=json.dumps(payload),
        )
        assert response.status_code == 200, f"Action failed: {response.status_code} {response.text}"
        return response.json()


def main():
    load_dotenv()
    api_key = os.getenv("API_KEY")
    base_url = os.getenv("BASE_URL")

    context = ApplicationContext(base_url, api_key)

    context.test_api_health()
    characters = context.get_characters()

    if characters:
        #get character ID by name
        name = "CHARACTER_NAME_HERE"  # Replace with an actual character name
        for char in characters:
            if char["name"] == name:
                character_id = char["id"]
                break
        #loop
        while True:

            # Move character down and east to enter first room
            _ = context.move_character(character_id, "down")
            room = context.move_character(character_id, "east")

            npcs = room["state"]["room_contents"].get("npcs", 0)
            print(f"Number of NPCs in the room : {len(npcs)}")
            
            #repeatedly slash npcs until none left
            while len(npcs) != 0:
                #slash first npc 
                first_npc_id = npcs[0]["id"]
                action_result = context.action(character_id, "Slash", target_id=first_npc_id)
                print("Action Result:")
                print(json.dumps(action_result, indent=4))
                npcs = action_result["character"]["state"]["room_contents"].get("npcs", 0)


            # Move character west
            print("Moving character west...")
            _ = context.move_character(character_id, "west")
  
            # Move character up back to town for auto heal
            print("Moving character up...")
            _ = context.move_character(character_id, "up")


if __name__ == "__main__":
    main()