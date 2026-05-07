import requests
import os
import logging
import time

class ServiceNowClient:
    def __init__(self):
        self.instance_url = os.environ.get("SERVICENOW_INSTANCE_URL")
        self.username = os.environ.get("SERVICENOW_USERNAME")
        self.password = os.environ.get("SERVICENOW_PASSWORD")
        self.client_id = os.environ.get("SERVICENOW_CLIENT_ID")
        self.client_secret = os.environ.get("SERVICENOW_CLIENT_SECRET")
        
        if not self.instance_url or not self.username or not self.password:
            logging.error("ServiceNow credentials not found in environment variables.")
            raise ValueError("ServiceNow credentials (URL, USERNAME, PASSWORD) are required.")

        self.base_url = self.instance_url.rstrip('/')
        self.token = None
        self.token_expires_at = 0

    def _get_oauth_token(self):
        """Retrieves an OAuth access token using Password Credentials Grant"""
        if self.token and time.time() < self.token_expires_at:
            return self.token

        if not self.client_id or not self.client_secret:
            # Fallback to Basic Auth if Client ID/Secret are not provided
            logging.info("Client ID/Secret not found, using Basic Auth.")
            return None

        token_url = f"{self.base_url}/oauth_token.do"
        payload = {
            "grant_type": "password",
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "username": self.username,
            "password": self.password
        }
        
        try:
            response = requests.post(token_url, data=payload)
            response.raise_for_status()
            data = response.json()
            self.token = data.get("access_token")
            expires_in = int(data.get("expires_in", 3600))
            self.token_expires_at = time.time() + expires_in - 60 # Buffer time
            return self.token
        except requests.exceptions.RequestException as e:
            logging.error(f"Error fetching OAuth token: {e}")
            if response.text:
                logging.error(f"Response: {response.text}")
            raise

    def _make_request(self, endpoint, params=None):
        url = f"{self.base_url}/api/now/table/{endpoint}"
        
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json"
        }

        # Try to get OAuth token
        token = self._get_oauth_token()
        
        auth = None
        if token:
            headers["Authorization"] = f"Bearer {token}"
        else:
            # Fallback to Basic Auth
            auth = (self.username, self.password)

        try:
            response = requests.get(
                url, 
                auth=auth, 
                headers=headers, 
                params=params
            )
            response.raise_for_status()
            return response.json().get('result', [])
        except requests.exceptions.RequestException as e:
            logging.error(f"Error calling ServiceNow API: {e}")
            if response.text:
                 logging.error(f"Response: {response.text}")
            raise

    def search_incidents(self, query, limit=10):
        """
        Search for incidents in ServiceNow.
        :param query: ServiceNow encoded query string (sysparm_query)
        :param limit: Max number of results
        """
        params = {
            "sysparm_query": query,
            "sysparm_limit": limit,
            "sysparm_fields": "number,short_description,state,priority,assigned_to,sys_created_on"
        }
        return self._make_request("incident", params)

    def search_change_requests(self, query, limit=10):
        """
        Search for change requests in ServiceNow.
        :param query: ServiceNow encoded query string (sysparm_query)
        :param limit: Max number of results
        """
        params = {
            "sysparm_query": query,
            "sysparm_limit": limit,
            "sysparm_fields": "number,short_description,state,priority,assigned_to,sys_created_on"
        }
        return self._make_request("change_request", params)
