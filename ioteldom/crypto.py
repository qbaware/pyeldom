import json
import base64
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad


_key = bytes(
    [
        57,
        16,
        127,
        45,
        31,
        100,
        201,
        53,
        0,
        217,
        254,
        8,
        193,
        76,
        91,
        123,
        213,
        1,
        175,
        72,
        28,
        44,
        30,
        12,
        84,
        3,
        8,
        14,
        105,
        228,
        19,
        47,
    ]
)
_init_vector = bytes([0] * 16)


def encrypt(payload_dict):
    try:
        json_str = json.dumps(payload_dict)
        cipher = AES.new(_key, AES.MODE_CBC, _init_vector)
        padded_data = pad(json_str.encode("utf-8"), AES.block_size)
        encrypted_bytes = cipher.encrypt(padded_data)

        return base64.b64encode(encrypted_bytes).decode("utf-8")
    except Exception as e:
        return f"Encryption Error: {e}"


def decrypt(base64_ciphertext):
    """
    Decrypt a base64-encoded message into a dictionary.

    :param base64_ciphertext: The encrypted message.
    :return: The decrypted JSON as a dictionary.
    :raises ValueError: If the message can't be decrypted or isn't valid JSON.
    """
    try:
        encrypted_bytes = base64.b64decode(base64_ciphertext)
        cipher = AES.new(_key, AES.MODE_CBC, _init_vector)
        decrypted_padded = cipher.decrypt(encrypted_bytes)
        try:
            decrypted_bytes = unpad(decrypted_padded, AES.block_size)
        except ValueError:
            # The server pads its replies with zeros instead of PKCS7.
            decrypted_bytes = decrypted_padded.rstrip(b"\x00")

        return json.loads(decrypted_bytes.decode("utf-8"))
    except (TypeError, ValueError) as err:
        raise ValueError(f"Failed to decrypt message: {err}") from err


def parse_reply(reply_text):
    """
    Parse a `/api/direct-req` reply, decrypting it if needed.

    The server replies either with the plain fields (which include `Res`), or with
    an encrypted envelope: `{"CID": "...", "Msg": "<base64>", "Responce": "GetStatus"}`.

    :param reply_text: The raw reply body.
    :return: The reply fields as a dictionary.
    :raises ValueError: If the reply can't be parsed or decrypted.
    """
    reply = json.loads(reply_text)
    if "Msg" in reply and "Res" not in reply:
        return decrypt(reply["Msg"])

    return reply
