import http.client
import json
import credentials

def logout_flow(clientcode, jwt_token, credentials):
    """
    Logs out the user from AngelOne using the provided client code, JWT token, and credentials module (credentials or credentials_01).
    """
    conn = http.client.HTTPSConnection("apiconnect.angelone.in")
    payload = json.dumps({
        "clientcode": clientcode
    })
    headers = {
        'Authorization': f'Bearer {jwt_token}',
        'Content-Type': 'application/json',
        'Accept': 'application/json',
        'X-UserType': 'USER',
        'X-SourceID': 'WEB',
        'X-ClientLocalIP': credentials.local_ip,
        'X-ClientPublicIP': credentials.public_ip,
        'X-MACAddress': credentials.mac_address,
        'X-PrivateKey': credentials.api_key
    }
    conn.request("POST", "/rest/secure/angelbroking/user/v1/logout", payload, headers)
    res = conn.getresponse()
    data = res.read()
    try:
        response_json = json.loads(data.decode())
    except Exception:
        response_json = data.decode()
    return res.status, response_json

