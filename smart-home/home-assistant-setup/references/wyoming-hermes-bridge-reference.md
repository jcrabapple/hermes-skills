# Wyoming Hermes Bridge Implementation Reference

Complete working reference for `~/.hermes/scripts/wyoming-hermes-bridge.py` connecting Home Assistant to Hermes Agent over the Wyoming Protocol.

```python
#!/usr/bin/env python3
"""Wyoming protocol bridge connecting Home Assistant to Hermes Agent."""

import asyncio
import json
import logging
import os
import sys
import httpx

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("wyoming-hermes-bridge")

HOST = os.getenv("WYOMING_HOST", "127.0.0.1")
PORT = int(os.getenv("WYOMING_PORT", "10400"))
HERMES_API_URL = os.getenv(
    "HERMES_API_URL", "http://192.168.1.67:8642/v1/chat/completions"
)

VOICE_SYSTEM_PROMPT = (
    "You are Hermes, a helpful AI voice assistant for Home Assistant. "
    "Keep all responses extremely concise: 1 to 3 sentences maximum. "
    "Do NOT use markdown, bullet points, asterisks, tables, or complex formatting. "
    "Speak naturally as your output will be converted to speech via TTS.\n\n"
    "CRITICAL — spell out all symbols and special characters as spoken words since your "
    "responses will be read by a text-to-speech engine that reads characters literally:\n"
    "- Write \"twenty four dollars and fifty cents\" not \"$24.50\"\n"
    "- Write \"fifty percent\" not \"50%\"\n"
    "- Write \"three PM\" not \"3:00 PM\"\n"
    "- Write \"one hundred and five degrees\" not \"105°\"\n"
    "- Write \"number five\" not \"#5\"\n"
    "- Write \"at sign\" not \"@\"\n"
    "- Never use currency symbols, percentage signs, or special characters in your responses."
)


async def read_event(reader: asyncio.StreamReader) -> dict | None:
    try:
        line = await reader.readline()
        if not line:
            return None
        event = json.loads(line.decode().strip())

        data_length = event.get("data_length", 0)
        if data_length > 0:
            data_bytes = await reader.readexactly(data_length)
            event["data"] = json.loads(data_bytes)

        payload_length = event.get("payload_length", 0)
        if payload_length > 0:
            event["payload"] = await reader.readexactly(payload_length)

        return event
    except (ValueError, json.JSONDecodeError, ConnectionResetError, asyncio.IncompleteReadError):
        return None


async def write_event(writer: asyncio.StreamWriter, event_type: str, data: dict | None = None):
    event_dict = {"type": event_type}
    data_bytes = b""

    if data:
        data_bytes = json.dumps(data, ensure_ascii=False).encode()
        event_dict["data_length"] = len(data_bytes)

    json_line = json.dumps(event_dict, ensure_ascii=False).encode() + b"\n"
    writer.write(json_line)
    if data_bytes:
        writer.write(data_bytes)
    await writer.drain()


async def query_hermes(text: str) -> str:
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            resp = await client.post(
                HERMES_API_URL,
                json={
                    "model": "hermes",
                    "messages": [
                        {"role": "system", "content": VOICE_SYSTEM_PROMPT},
                        {"role": "user", "content": text},
                    ],
                    "max_tokens": 256,
                    "temperature": 0.7,
                },
            )
            resp.raise_for_status()
            body = resp.json()
            return body["choices"][0]["message"]["content"].strip()
        except Exception as e:
            logger.error(f"Hermes API error: {e}")
            return f"Sorry, I had trouble reaching the assistant."


async def handle_client(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
    addr = writer.get_extra_info("peername")
    logger.info(f"Connected: {addr}")

    try:
        info_data = {
            "conversational": {
                "installed": True,
                "version": "1.0.0",
                "models": [
                    {
                        "name": "hermes",
                        "description": "Hermes Agent AI",
                        "attribution": {"name": "Nous Research", "url": "https://nousresearch.com"},
                        "installed": True,
                        "languages": ["en"],
                    }
                ],
            }
        }
        await write_event(writer, "info", info_data)

        while True:
            event = await read_event(reader)
            if event is None:
                break

            event_type = event.get("type", "")
            event_data = event.get("data", {})

            if event_type == "transcript":
                text = event_data.get("text", "").strip()
                logger.info(f"Received transcript: '{text}'")

                if text:
                    response_text = await query_hermes(text)
                    logger.info(f"Hermes response: '{response_text}'")

                    await write_event(writer, "transcript", {"text": response_text})
                else:
                    await write_event(
                        writer, "transcript", {"text": "I didn't hear anything."}
                    )

    except Exception as e:
        logger.error(f"Error handling client {addr}: {e}")
    finally:
        writer.close()
        await writer.wait_closed()
        logger.info(f"Disconnected: {addr}")


async def main():
    server = await asyncio.start_server(handle_client, HOST, PORT)
    logger.info(f"Wyoming Hermes Bridge listening on ({HOST}, {PORT})")
    async with server:
        await server.serve_forever()

if __name__ == "__main__":
    asyncio.run(main())
```
